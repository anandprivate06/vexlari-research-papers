#!/usr/bin/env python3
"""Tamper-detection experiments on saved Proving Ground traces and Scorecards (paper 02).

Run (writes paper02_results.json next to this file):

    ../venv/bin/python -I paper02_analysis.py            # full run (harness verifier available)
    python3 -I paper02_analysis.py                       # stdlib only: harness parts are reported as "not run"

What it does (no network, no paid APIs, originals are never modified; all mutated files live in a temp dir):
 A. Corpus check. Every *.jsonl under ../smoke is re-verified (i) with a stdlib re-implementation of the documented
    chain rule (provingground/sai/trace.py docstring: hash = sha256 of the canonical message without its "hash"
    member; first prev_hash = sha256("provingground-sai-trace-v0.1\\0" + trace_id)) working on the saved bytes, and
    (ii) with the harness's own verify_trace (if importable). Traces are linked to Scorecards by manifest.trace.sha256.
 B. Controlled tampering of COPIES of a fixed, deterministic sample of linked traces (seeded RNG). Each mutation is
    judged by four verifiers: S (stdlib chain check), H0 (harness, trace only), H1 (harness with the ORIGINAL
    Scorecard), H2 (harness with a Scorecard whose manifest.trace was rewritten by the attacker to match the mutated
    file, i.e. an unsigned/unanchored card under attacker control).
 C. Scorecard edits (pg verify code path) on copies of the T6-01/T6-04 cards: random single-digit edits on the unsigned
    and on the signed card, and a re-signing check with a throwaway attacker key (generated in the temp dir).
 D. Fixture checks for the Merkle log (T6-19..26 inputs) are NOT re-run here; they are cited from the saved evidence
    files by the paper. Network steps (hosted log, witness, Bitcoin anchoring) are not run.
"""
import glob
import hashlib
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SMOKE = os.path.normpath(os.path.join(HERE, "..", "smoke"))
VENV_PG = os.path.normpath(os.path.join(HERE, "..", "venv", "bin", "pg"))
GENESIS_PREFIX = "provingground-sai-trace-v0.1"
SEED = 20261211
MAX_LINES = 2500      # tamper sample: traces at most this long
N_TRACES = 10         # tamper sample size
TRIALS = 10           # trials per class per trace
SC_TRIALS = 200       # scorecard digit edits

try:  # harness verifier (read-only use of lab/venv)
    from provingground.sai.trace import verify_trace as H_verify
    from provingground.jcs import canonicalize as H_canon
    import provingground
    HARNESS = provingground.__version__
except Exception:  # pragma: no cover
    H_verify = H_canon = None
    HARNESS = None

sha = lambda b: hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- stdlib chain verifier (S)
def genesis(trace_id):
    return sha(f"{GENESIS_PREFIX}\0{trace_id.lower()}".encode())


def split_hash(line):
    """Return (claimed_hash, body_bytes_without_hash_member) from one saved canonical line, or None."""
    try:
        msg = json.loads(line)
    except Exception:
        return None
    h = msg.get("hash") if isinstance(msg, dict) else None
    if not isinstance(h, str):
        return None
    member = b'"hash":"' + h.encode() + b'",'
    if line.count(member) != 1:
        return None
    return msg, h, line.replace(member, b"", 1).rstrip(b"\n")


def S_verify(data):
    """Chain-only check on bytes. Returns list of error codes (empty = accepted)."""
    errs, exp, tid = [], None, None
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    else:
        errs.append("no-final-newline")
    if not lines:
        return ["empty"]
    for raw in lines:
        parts = split_hash(raw + b"\n")
        if parts is None:
            errs.append("json-or-hash-member")
            exp = None
            continue
        msg, h, body = parts
        if tid is None:
            tid = msg.get("trace_id")
            exp = genesis(tid) if isinstance(tid, str) else None
        elif msg.get("trace_id") != tid:
            errs.append("trace-id")
        if msg.get("prev_hash") != exp:
            errs.append("chain-break")
        if sha(body) != h:
            errs.append("hash-mismatch")
        exp = h
    return errs


def S_summary(data):
    """(head, count) of the file as an attacker would read them."""
    lines = [l for l in data.split(b"\n") if l]
    try:
        return json.loads(lines[-1])["hash"], len(lines)
    except Exception:
        return None, len(lines)


# ---------------------------------------------------------------- harness wrappers
def H_run(data, card=None):
    r = H_verify(io.BytesIO(data), card)
    return r


def H_codes(r):
    return sorted({e.code for e in r.errors})


def attacker_card(card, data, level, wm=None):
    """Card whose manifest.trace is rewritten to describe `data` (attacker controls an unsigned card)."""
    c = json.loads(json.dumps(card))
    head, count = S_summary(data)
    c["manifest"]["trace"].update({"head": head, "count": count, "sha256": sha(data), "sai_level": level})
    if "sai_wm" in c["manifest"]["trace"]:  # a careful attacker also fixes the optional SAI-WM claim
        if wm is None:
            del c["manifest"]["trace"]["sai_wm"]
        else:
            c["manifest"]["trace"]["sai_wm"] = wm
    return c


# ---------------------------------------------------------------- mutations (operate on list of canonical byte lines)
def mut_char(lines, rng):
    i = rng.randrange(len(lines))
    b = bytearray(lines[i])
    p = rng.randrange(len(b) - 1)  # not the trailing newline
    old = b[p]
    new = old
    while new == old:
        new = rng.choice(b"0123456789abcdefghijklmnopqrstuvwxyz")
    b[p] = new
    out = list(lines)
    out[i] = bytes(b)
    return out, {"line": i + 1}


def mut_char_validjson(lines, rng):
    for _ in range(200):
        out, info = mut_char(lines, rng)
        try:
            json.loads(out[info["line"] - 1])
            return out, info
        except Exception:
            continue
    return None, None


def mut_delete_mid(lines, rng):
    i = rng.randrange(1, len(lines) - 1)
    return lines[:i] + lines[i + 1:], {"line": i + 1}


def mut_delete_first(lines, rng):
    return lines[1:], {}


def mut_truncate_tail1(lines, rng):
    return lines[:-1], {}


def mut_truncate_tailk(lines, rng):
    k = rng.randrange(2, max(3, len(lines) // 2))
    return lines[:-k], {"dropped": k}


def mut_duplicate(lines, rng):
    i = rng.randrange(len(lines))
    return lines[:i + 1] + [lines[i]] + lines[i + 1:], {"line": i + 1}


def mut_swap_adjacent(lines, rng):
    i = rng.randrange(len(lines) - 1)
    out = list(lines)
    out[i], out[i + 1] = out[i + 1], out[i]
    return out, {"line": i + 1}


def mut_swap_random(lines, rng):
    i, j = rng.sample(range(len(lines)), 2)
    out = list(lines)
    out[i], out[j] = out[j], out[i]
    return out, {"lines": [i + 1, j + 1]}


def _rehash_line(raw, new_prev=None):
    """Recompute hash of one canonical line (optionally rewriting prev_hash in place)."""
    msg = json.loads(raw)
    old_h, old_p = msg["hash"], msg["prev_hash"]
    body = raw.replace(b'"hash":"' + old_h.encode() + b'",', b"", 1).rstrip(b"\n")
    if new_prev is not None:
        body = body.replace(b'"prev_hash":"' + old_p.encode() + b'"', b'"prev_hash":"' + new_prev.encode() + b'"', 1)
    h = sha(body)
    out = body.replace(b'"kind":', b'"hash":"' + h.encode() + b'","kind":', 1) + b"\n"
    return out, h


def _edit_digit(raw, rng):
    """Change one digit inside the payload of a canonical line; keep it valid JSON and canonical for H."""
    a = raw.find(b'"payload":')
    z = raw.find(b',"prev_hash"')
    if a < 0 or z < a:
        return None
    pos = [p for p in range(a, z) if raw[p:p + 1].isdigit()]
    rng.shuffle(pos)
    for p in pos[:20]:
        old = raw[p]
        new = rng.choice([c for c in b"0123456789" if c != old])
        cand = raw[:p] + bytes([new]) + raw[p + 1:]
        try:
            msg = json.loads(cand)
            if H_canon is not None and H_canon(msg) + b"\n" != cand:
                continue
        except Exception:
            continue
        return cand
    return None


def _forge(lines, rng, propagate):
    for _ in range(200):
        i = rng.randrange(len(lines))
        cand = _edit_digit(lines[i], rng)
        if cand is None:
            continue
        out = list(lines)
        out[i], h = _rehash_line(cand)
        if propagate:
            for j in range(i + 1, len(out)):
                out[j], h = _rehash_line(out[j], new_prev=h)
        return out, {"line": i + 1}
    return None, None


def mut_edit_rehash_own(lines, rng):
    return _forge(lines, rng, False)


def mut_forgery(lines, rng):
    return _forge(lines, rng, True)


CLASSES = [
    ("C1 single-character substitution (any byte of a line)", mut_char),
    ("C2 single-character substitution, result still valid JSON", mut_char_validjson),
    ("C3 delete one middle line", mut_delete_mid),
    ("C4 delete the first line", mut_delete_first),
    ("C5 truncate the last line", mut_truncate_tail1),
    ("C6 truncate the last k lines (2 <= k < n/2)", mut_truncate_tailk),
    ("C7 duplicate a line", mut_duplicate),
    ("C8 swap two adjacent lines", mut_swap_adjacent),
    ("C9 swap two random lines", mut_swap_random),
    ("C10 edit one payload digit and recompute only that line's hash", mut_edit_rehash_own),
    ("C11 edit one payload digit and recompute the whole chain from that line (forgery)", mut_forgery),
]


# ---------------------------------------------------------------- A. corpus
def load_cards():
    by_sha = defaultdict(list)
    for f in sorted(glob.glob(SMOKE + "/**/*.json", recursive=True)):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        t = d.get("manifest", {}).get("trace") if isinstance(d, dict) and isinstance(d.get("manifest"), dict) else None
        if isinstance(t, dict) and t.get("sha256"):
            by_sha[t["sha256"]].append(f)
    return by_sha


def corpus(cards):
    res = {"files": 0, "lines": 0, "S_ok": 0, "S_fail": [], "H_ok": 0, "H_fail": [], "S_H_disagree": [],
           "linked_to_card": 0, "linked_H_with_card_ok": 0, "linked_H_with_card_fail": [], "unlinked": [], "per_file": []}
    for f in sorted(glob.glob(SMOKE + "/**/*.jsonl", recursive=True)):
        data = open(f, "rb").read()
        rel = os.path.relpath(f, SMOKE)
        n = data.count(b"\n")
        res["files"] += 1
        res["lines"] += n
        s = S_verify(data)
        row = {"file": rel, "lines": n, "S_ok": not s}
        if s:
            res["S_fail"].append(rel)
        else:
            res["S_ok"] += 1
        if H_verify:
            r = H_run(data)
            row["H_ok"] = r.ok
            if r.ok:
                res["H_ok"] += 1
            else:
                res["H_fail"].append({"file": rel, "codes": H_codes(r)})
            if r.ok != (not s):
                res["S_H_disagree"].append(rel)
        h = sha(data)
        if h in cards:
            res["linked_to_card"] += 1
            row["card"] = os.path.relpath(cards[h][0], SMOKE)
            if H_verify:
                card = json.load(open(cards[h][0]))
                r2 = H_run(data, card)
                if r2.ok:
                    res["linked_H_with_card_ok"] += 1
                else:
                    res["linked_H_with_card_fail"].append({"file": rel, "codes": H_codes(r2)})
        else:
            res["unlinked"].append(rel)
        res["per_file"].append(row)
    return res


# ---------------------------------------------------------------- B. tamper experiments
def pick_sample(cards):
    cand = []
    seen = set()
    for f in sorted(glob.glob(SMOKE + "/**/*.jsonl", recursive=True)):
        data = open(f, "rb").read()
        h = sha(data)
        n = data.count(b"\n")
        if h in cards and 40 <= n <= MAX_LINES and h not in seen and not S_verify(data):
            seen.add(h)
            cand.append((os.path.relpath(f, SMOKE), f, cards[h][0], n))
    # spread over use cases: at most 2 per top-level directory
    per = Counter()
    out = []
    for c in cand:
        top = c[0].split(os.sep)[0]
        if per[top] < 2:
            per[top] += 1
            out.append(c)
    return out[:N_TRACES], len(cand)


def tamper(cards, scratch):
    rng = random.Random(SEED)
    sample, ncand = pick_sample(cards)
    stats = {name: Counter() for name, _ in CLASSES}
    codes = {name: Counter() for name, _ in CLASSES}
    extra = {"C12 substitute another run's trace (valid chain, different run)": Counter()}
    sub_name = next(iter(extra))
    t0 = time.time()
    datas = {rel: open(f, "rb").read() for rel, f, _, _ in sample}
    for k, (rel, f, cardf, n) in enumerate(sample):
        data = datas[rel]
        lines = data.splitlines(keepends=True)
        card = json.load(open(cardf))
        assert H_verify(io.BytesIO(data), card).ok, rel
        for name, fn in CLASSES:
            for t in range(TRIALS):
                out, info = fn(lines, rng)
                if out is None:
                    stats[name]["skipped"] += 1
                    continue
                mdata = b"".join(out)
                assert mdata != data
                # work on a scratch COPY on disk too (the on-disk file is what a third party would receive)
                p = os.path.join(scratch, f"m{k}.jsonl")
                open(p, "wb").write(mdata)
                mdata = open(p, "rb").read()
                st = stats[name]
                st["trials"] += 1
                S = S_verify(mdata)
                r0 = H_run(mdata)
                r1 = H_run(mdata, card)
                r2 = H_run(mdata, attacker_card(card, mdata, r0.sai_level, r0.sai_wm))
                st["S_detected"] += bool(S)
                st["H0_detected"] += (not r0.ok)
                st["H1_detected"] += (not r1.ok)
                st["H2_detected"] += (not r2.ok)
                for c in H_codes(r1):
                    codes[name][c] += 1
        # whole-trace substitution (T6-10 analogue): this card, a different run's trace
        other_rel, other_f = next((r, ff) for r, ff, _, _ in sample if r != rel)
        od = datas[other_rel]
        st = extra[sub_name]
        st["trials"] += 1
        r0 = H_run(od)
        r1 = H_run(od, card)
        r2 = H_run(od, attacker_card(card, od, r0.sai_level, r0.sai_wm))
        st["S_detected"] += bool(S_verify(od))
        st["H0_detected"] += (not r0.ok)
        st["H1_detected"] += (not r1.ok)
        st["H2_detected"] += (not r2.ok)
    return {"sample": [{"file": r, "lines": n, "card": os.path.relpath(c, SMOKE)} for r, _, c, n in sample],
            "n_candidates": ncand, "trials_per_class_per_trace": TRIALS,
            "classes": {k: {**dict(v), "H1_codes": dict(codes.get(k, {}))} for k, v in {**stats, **extra}.items()},
            "seconds": round(time.time() - t0, 1)}


# ---------------------------------------------------------------- C. scorecard edits + signing
def pg(*args):
    p = subprocess.run([VENV_PG, *args], capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def scorecard_tests(scratch):
    rng = random.Random(SEED + 1)
    res = {}
    uc = os.path.join(SMOKE, "uc06b")
    unsigned, signed, pub = (os.path.join(uc, x) for x in ("sc.json", "sc.json.signed.json", "my-public-key.pem"))
    if not (H_verify and os.path.exists(VENV_PG)):
        return {"not_run": "harness venv not available"}
    # in-process path for speed: same functions pg verify uses
    from provingground import cli
    import contextlib

    def verify(path, key=None):
        argv = ["verify", path] + (["--public-key", key] if key else [])
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                code = cli.main(argv)
            except SystemExit as e:
                code = e.code
            except Exception as e:  # SignatureError etc. are normally caught by main
                code = 1
                err.write(type(e).__name__)
        return code, err.getvalue()

    for label, src, key in (("unsigned card (sc.json)", unsigned, None), ("signed card (sc.json.signed.json)", signed, pub)):
        raw = open(src, "rb").read()
        base, _ = verify(src, key)
        pos = [i for i, c in enumerate(raw) if 48 <= c <= 57]
        det = Counter()
        msgs = Counter()
        for t in range(SC_TRIALS):
            p = rng.choice(pos)
            new = rng.choice([c for c in b"0123456789" if c != raw[p]])
            cand = raw[:p] + bytes([new]) + raw[p + 1:]
            try:
                json.loads(cand)
            except Exception:
                det["not_valid_json"] += 1
                continue
            path = os.path.join(scratch, "sc_mut.json")
            open(path, "wb").write(cand)
            code, err = verify(path, key)
            det["trials"] += 1
            det["rejected" if code != 0 else "accepted"] += 1
            if code != 0:
                msgs[err.split(":")[1].strip()[:60] if ":" in err else err[:60]] += 1
        res[label] = {"original_exit": base, "counts": dict(det), "rejection_messages": dict(msgs.most_common(6))}
    # attacker re-signing of the signed card with an edited verdict and a different key
    try:
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization
        k = ec.generate_private_key(ec.SECP256R1())
        kp = os.path.join(scratch, "attacker.pem")
        open(kp, "wb").write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        apub = os.path.join(scratch, "attacker-pub.pem")
        open(apub, "wb").write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        forged = os.path.join(scratch, "forged.json")
        shutil.copy(unsigned, forged)
        c = json.load(open(forged))
        c["manifest"]["trace"]["head"] = "0" * 64  # an arbitrary edit to signed-over content
        json.dump(c, open(forged, "w"))
        code_s, out_s = pg("sign", forged, "--key", kp, "--key-id", "attacker-1", "--verify-url", "https://example.org/k.pem", "--out", forged + ".signed.json")
        a = verify(forged + ".signed.json", apub)
        b = verify(forged + ".signed.json", pub)
        res["resign_with_attacker_key"] = {"sign_exit": code_s, "verify_with_attacker_pub": {"exit": a[0], "stderr": a[1][:160]},
                                          "verify_with_original_pub": {"exit": b[0], "stderr": b[1][:160]}}
    except ImportError as e:
        res["resign_with_attacker_key"] = {"not_run": str(e)}
    return res


def trace_unseen_by_card_verify(cards, scratch):
    """pg verify on a card does not open the trace: edit the trace, card still verifies."""
    uc = os.path.join(SMOKE, "uc06b")
    from provingground import cli
    import contextlib
    t = open(os.path.join(uc, "sc.trace.jsonl"), "rb").read()
    lines = t.splitlines(keepends=True)
    lines[100] = lines[100].replace(b'"step":100', b'"step":101', 1) if b'"step":100' in lines[100] else lines[100][:5] + b"x" + lines[100][6:]
    d = os.path.join(scratch, "unseen")
    os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(uc, "sc.json.signed.json"), d)
    shutil.copy(os.path.join(uc, "my-public-key.pem"), d)
    open(os.path.join(d, "sc.trace.jsonl"), "wb").write(b"".join(lines))
    with contextlib.redirect_stdout(io.StringIO()):
        c1 = cli.main(["verify", os.path.join(d, "sc.json.signed.json"), "--public-key", os.path.join(d, "my-public-key.pem")])
    r = H_run(open(os.path.join(d, "sc.trace.jsonl"), "rb").read(), json.load(open(os.path.join(d, "sc.json.signed.json"))))
    return {"pg_verify_card_exit_with_edited_trace_beside_it": c1, "trace_verify_ok": r.ok, "trace_verify_codes": H_codes(r)}


def main():
    cards = load_cards()
    out = {"harness_version": HARNESS, "seed": SEED, "python": sys.version.split()[0],
           "network_steps_run": False,
           "not_run": ["hosted transparency log", "witness against a live log", "Bitcoin/OpenTimestamps upgrade over the network",
                       "docker-backed runs"]}
    t0 = time.time()
    out["corpus"] = corpus(cards)
    if H_verify:
        scratch = tempfile.mkdtemp(prefix="paper02_")
        try:
            out["tamper"] = tamper(cards, scratch)
            out["scorecard"] = scorecard_tests(scratch)
            out["trace_unseen_by_card_verify"] = trace_unseen_by_card_verify(cards, scratch)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    else:
        out["tamper"] = out["scorecard"] = "not run: harness not importable (use ../venv/bin/python)"
    out["total_seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(HERE, "paper02_results.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    c = out["corpus"]
    print("corpus:", c["files"], "files", c["lines"], "lines; S ok", c["S_ok"], "H ok", c["H_ok"], "linked", c["linked_to_card"])
    if isinstance(out["tamper"], dict):
        for k, v in out["tamper"]["classes"].items():
            print(k, {a: b for a, b in v.items() if a != "H1_codes"})


if __name__ == "__main__":
    main()
