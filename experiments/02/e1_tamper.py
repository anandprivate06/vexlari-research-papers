#!/usr/bin/env python3
"""E1: tamper-detection matrix on fresh pg 0.4.2 traces/cards (work/runs). No network.
Run with the pg venv interpreter:  lab/venv/bin/python -I e1_tamper.py <seed> <class|C0> > raw/e1_seed<seed>_<class>.jsonl
One JSON line per trial: class, trace, trial, and detected(bool)+codes for verifiers
 H0  harness verify_trace, trace only
 H1  verify_trace with ORIGINAL unsigned card (head/count/sha256/level compared)
 H2  verify_trace with unsigned card whose manifest.trace the attacker rewrote to match the mutated file
 H3  original SIGNED card + issuer public key (signature checked, then trace compared)
 H4  attacker rewrote manifest.trace in the signed card but kept the stale signature; checked against issuer key
 H5a attacker rewrote card and re-signed with attacker's own key; checked against ISSUER public key
 H5b same card, checked against the ATTACKER's public key (a verifier that trusts whatever key the card names)
"""
import copy, hashlib, io, json, os, random, sys
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
import base64
from provingground.sai.trace import verify_trace
from provingground.verify import verify_scorecard, SignatureError
from provingground.jcs import canonicalize

HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "work", "runs")
seed = int(sys.argv[1]); ONLY = sys.argv[2]; rng = random.Random(f"{seed}-{ONLY}")
sha = lambda b: hashlib.sha256(b).hexdigest()
ISSUER_PUB = open(os.path.join(HERE, "work", "pub.pem"), "rb").read()
att_key = ec.generate_private_key(ec.SECP256R1(), )
ATT_PUB = att_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)

def sign(card, key, kid):
    c = copy.deepcopy(card); c.pop("signature", None)
    r, s = decode_dss_signature(key.sign(canonicalize(c), ec.ECDSA(hashes.SHA256())))
    c["signature"] = {"alg": "ES256", "key_id": kid, "value": base64.urlsafe_b64encode(r.to_bytes(32,"big")+s.to_bytes(32,"big")).rstrip(b"=").decode()}
    return c

GEN = "provingground-sai-trace-v0.1\0"
def rechain(msgs, start=0, prev=None):
    """recompute hash chain for msgs[start:] (msgs are dicts); returns bytes lines for all"""
    out = []
    for i, m in enumerate(msgs):
        if i >= start:
            if i == 0: m["prev_hash"] = sha((GEN + m["trace_id"].lower()).encode())
            else: m["prev_hash"] = msgs[i-1]["hash"]
            m.pop("hash", None); m["hash"] = sha(canonicalize(m))  # hash covers message without 'hash'
            # NOTE: sha over canonical form WITHOUT hash member: computed before inserting 'hash'
    return msgs
def hash_msg(m):
    mm = {k: v for k, v in m.items() if k != "hash"}
    return sha(canonicalize(mm))
def rechain(msgs, start):
    for i in range(start, len(msgs)):
        m = msgs[i]
        m["prev_hash"] = sha((GEN + m["trace_id"].lower()).encode()) if i == 0 else msgs[i-1]["hash"]
        m["hash"] = hash_msg(m)
    return msgs
def to_bytes(msgs): return b"".join(canonicalize(m) + b"\n" for m in msgs)

def numeric_leaves(o, path=()):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("hash", "prev_hash", "trace_id"): continue
            yield from numeric_leaves(v, path + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from numeric_leaves(v, path + (i,))
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield path
def edit_number(m):
    paths = list(numeric_leaves(m))
    p = rng.choice(paths); o = m
    for k in p[:-1]: o = o[k]
    v = o[p[-1]]; s = list(repr(v)); idx = [i for i, ch in enumerate(s) if ch.isdigit()]
    i = rng.choice(idx); old = s[i]; s[i] = rng.choice([d for d in "0123456789" if d != old])
    new = type(v)(float("".join(s)) if isinstance(v, float) else int("".join(s)))
    if new == v: return edit_number(m)
    o[p[-1]] = new

# ---- mutations on list of raw lines (bytes ending \n); return bytes
def mutate(cls, lines, other_lines):
    n = len(lines); L = list(lines)
    if cls == "C1":   # single-char substitution anywhere in one line
        i = rng.randrange(n); b = bytearray(L[i]); j = rng.randrange(len(b) - 1)
        old = b[j]; b[j] = rng.choice([c for c in b"0123456789abcdefghijklmnopqrstuvwxyz" if c != old]); L[i] = bytes(b)
    elif cls == "C3": del L[rng.randrange(1, n - 1)]
    elif cls == "C4": del L[0]
    elif cls == "C5": del L[-1]
    elif cls == "C6": k = rng.randrange(2, max(3, n // 2)); L = L[:-k]
    elif cls == "C7": i = rng.randrange(n); L.insert(i, L[i])
    elif cls == "C8": i = rng.randrange(n - 1); L[i], L[i+1] = L[i+1], L[i]
    elif cls == "C9":
        i, j = rng.sample(range(n), 2); L[i], L[j] = L[j], L[i]
    elif cls in ("C10", "C11"):
        msgs = [json.loads(x) for x in L]; i = rng.randrange(n); edit_number(msgs[i])
        if cls == "C10":
            msgs[i]["hash"] = hash_msg(msgs[i])           # only that line's own hash recomputed
        else:
            rechain(msgs, i)                               # whole chain from the edit onward recomputed (forgery)
        L = [canonicalize(m) + b"\n" for m in msgs]
    elif cls == "C12": L = other_lines
    return b"".join(L)

CLASSES = [c for c in ["C1","C3","C4","C5","C6","C7","C8","C9","C10","C11","C12"] if c == ONLY]
TRIALS = 50

def summary(data):
    ls = [l for l in data.split(b"\n") if l]
    try: head = json.loads(ls[-1])["hash"]
    except Exception: head = None
    return head, len(ls)

def run(data, card=None):
    r = verify_trace(io.BytesIO(data), card)
    return [] if r.ok else sorted({e.code for e in r.errors})

def rewritten(card, data):
    c = copy.deepcopy(card); head, cnt = summary(data)
    lvl = verify_trace(io.BytesIO(data)).sai_level      # a careful attacker also sets the level the verifier will recompute
    c["manifest"]["trace"].update({"head": head, "count": cnt, "sha256": sha(data), "sai_level": lvl})
    c["manifest"]["trace"].pop("sai_wm", None); return c

def signed_check(card, pub):
    try: verify_scorecard(card, pub); return True
    except SignatureError: return False

traces = {}
for r in (1, 2):
    data = open(f"{RUNS}/r{r}.trace.jsonl", "rb").read()
    traces[r] = dict(data=data, lines=data.splitlines(keepends=True), unsigned=json.load(open(f"{RUNS}/r{r}.json")), signed=json.load(open(f"{RUNS}/r{r}.signed.json")))
    assert run(data, traces[r]["unsigned"]) == [] and signed_check(traces[r]["signed"], ISSUER_PUB)
    # sanity: my re-chain reproduces the genuine bytes exactly
    ms = [json.loads(x) for x in traces[r]["lines"]]; assert to_bytes(rechain(copy.deepcopy(ms), 0)) == data
# baseline (no mutation) must be accepted by every verifier
for r, t in (traces.items() if ONLY == "C0" else []):
    base = {"cls": "C0", "trace": r, "trial": 0, "H0": run(t["data"]), "H1": run(t["data"], t["unsigned"]), "seed": seed}
    base["signed_equals_unsigned_content"] = {k: v for k, v in t["signed"].items() if k != "signature"} == t["unsigned"]
    base["H3"] = (run(t["data"], t["signed"]) if signed_check(t["signed"], ISSUER_PUB) else ["sig"])
    print(json.dumps(base))
for cls in CLASSES:
    for r, t in traces.items():
        for trial in range(TRIALS):
            other = traces[(r % 2) + 1]["lines"] if cls == "C12" else None
            data = mutate(cls, t["lines"], other)
            rec = {"cls": cls, "trace": r, "trial": trial, "seed": seed, "nlines": len(t["lines"]), "changed": data != t["data"]}
            rec["H0"] = run(data)
            rec["H1"] = run(data, t["unsigned"])
            rw = rewritten(t["unsigned"], data); rec["H2"] = run(data, rw)
            rec["H3"] = rec["H1"] if signed_check(t["signed"], ISSUER_PUB) else ["sig"]   # card content identical to H1 card
            rws = copy.deepcopy(t["signed"]); rws["manifest"] = rw["manifest"]       # stale signature
            rec["H4"] = (rec["H2"] if signed_check(rws, ISSUER_PUB) else ["signature"])
            re = sign(rw, att_key, "exp02-1")                                         # attacker re-signs, same key_id string
            rec["H5a"] = (rec["H2"] if signed_check(re, ISSUER_PUB) else ["signature"])
            rec["H5b"] = (rec["H2"] if signed_check(re, ATT_PUB) else ["signature"])
            print(json.dumps(rec))
