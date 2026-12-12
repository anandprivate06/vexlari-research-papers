#!/usr/bin/env python3
"""E2/E3/E4: Merkle log proofs with pg 0.4.2 provingground.trust.log (in-process; no network).
Usage: lab/venv/bin/python -I e2_merkle.py <rep> > raw/e2_rep<rep>.json
 E2  inclusion/consistency proof length, bytes, verify time vs log size N in {10,100,1000,10000,100000}
 E3  proof tampering detection (inclusion + consistency), and honest controls
 E4  rewritten-history / equivocation: old STH root vs a new tree in which an old leaf was altered or deleted
 V   third-party vectors (transparency-dev/merkle) run through pg's verifiers
"""
import base64, hashlib, json, os, random, statistics, sys, time
from provingground.trust import log as L

rep = int(sys.argv[1]); rng = random.Random(1000 + rep)
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "lab", "pg-src")
sha = lambda b: hashlib.sha256(b).digest()

def indep_root(leafdata):
    """independent iterative RFC 6962 MTH (not using pg code): fold with the 'largest power of two' split via recursion on indices"""
    h = [sha(b"\x00" + d) for d in leafdata]
    def mth(lo, hi):
        n = hi - lo
        if n == 1: return h[lo]
        k = 1
        while k * 2 < n: k *= 2
        return sha(b"\x01" + mth(lo, lo + k) + mth(lo + k, hi))
    return mth(0, len(h)) if h else sha(b"")

def tmed(fn, reps_inner):
    ts = []
    for _ in range(3):
        t = time.perf_counter()
        for _ in range(reps_inner): fn()
        ts.append((time.perf_counter() - t) / reps_inner * 1e6)
    return statistics.median(ts)   # microseconds, median of 3 batches

def flipbit(b):
    x = bytearray(b); i = rng.randrange(len(x)); x[i] ^= 1 << rng.randrange(8); return bytes(x)

out = {"rep": rep, "sizes": {}}
for N in (10, 100, 1000, 10000, 100000):
    data = [f"entry-{i}".encode() for i in range(N)]
    lh = [L.leaf_hash(d) for d in data]
    t = time.perf_counter(); root = L.merkle_root(lh); build_s = time.perf_counter() - t
    rec = {"N": N, "build_root_s": build_s, "root_matches_independent": root == indep_root(data) if N <= 10000 else None}
    idxs = sorted(set([0, N - 1] + [rng.randrange(N) for _ in range(30)]))
    inc = []
    det = {"flip_path_bit": [0, 0], "wrong_leaf": [0, 0], "wrong_index": [0, 0], "drop_last_path_elem": [0, 0], "append_zero_elem": [0, 0], "wrong_root": [0, 0], "honest": [0, 0]}
    def trial(kind, fn):
        det[kind][1] += 1
        try: fn(); 
        except L.LogError: det[kind][0] += 1
    for i in idxs:
        p = L.inclusion_proof(lh, i)
        doc = json.dumps({"leaf_index": i, "tree_size": N, "inclusion_path": [x.hex() for x in p]})
        us = tmed(lambda: L.verify_inclusion(i, N, lh[i], p, root), 300)
        inc.append({"i": i, "len": len(p), "json_bytes": len(doc), "raw_bytes": 32 * len(p), "verify_us": us})
        # honest: must verify (counted as 'detected' if it wrongly fails)
        det["honest"][1] += 1
        try: L.verify_inclusion(i, N, lh[i], p, root); det["honest"][0] += 1   # here [0] counts ACCEPTED
        except L.LogError: pass
        if p:
            j = rng.randrange(len(p)); q = list(p); q[j] = flipbit(p[j]); trial("flip_path_bit", lambda: L.verify_inclusion(i, N, lh[i], q, root))
            trial("drop_last_path_elem", lambda: L.verify_inclusion(i, N, lh[i], p[:-1], root))
        trial("append_zero_elem", lambda: L.verify_inclusion(i, N, lh[i], list(p) + [bytes(32)], root))
        o = rng.choice([x for x in range(N) if x != i]); trial("wrong_leaf", lambda: L.verify_inclusion(i, N, lh[o], p, root))
        o2 = rng.choice([x for x in range(N) if x != i]); trial("wrong_index", lambda: L.verify_inclusion(o2, N, lh[i], p, root))
        trial("wrong_root", lambda: L.verify_inclusion(i, N, lh[i], p, flipbit(root)))
    rec["inclusion"] = {"n_proofs": len(inc), "len_min": min(x["len"] for x in inc), "len_max": max(x["len"] for x in inc),
        "json_bytes_median": statistics.median(x["json_bytes"] for x in inc), "raw_bytes_max": max(x["raw_bytes"] for x in inc),
        "verify_us_median": statistics.median(x["verify_us"] for x in inc), "verify_us_max": max(x["verify_us"] for x in inc),
        "ceil_log2_N": (N - 1).bit_length(), "tamper": det}
    # consistency
    cons = []; cdet = {"flip_path_bit": [0, 0], "altered_old_leaf": [0, 0], "deleted_old_leaf": [0, 0], "wrong_old_root": [0, 0], "honest_append": [0, 0], "shrunk_log": [0, 0]}
    def ctrial(kind, fn):
        cdet[kind][1] += 1
        try: fn()
        except L.LogError: cdet[kind][0] += 1
    for m in sorted(set([1, max(1, N // 10), N // 2, N - 1])):
        if not 1 <= m < N: continue
        p = L.consistency_proof(lh, m); r1 = L.merkle_root(lh[:m])
        doc = json.dumps({"tree_size_1": m, "tree_size_2": N, "consistency_path": [x.hex() for x in p]})
        us = tmed(lambda: L.verify_consistency(m, N, r1, root, p), 300)
        cons.append({"m": m, "len": len(p), "json_bytes": len(doc), "verify_us": us})
        cdet["honest_append"][1] += 1
        try: L.verify_consistency(m, N, r1, root, p); cdet["honest_append"][0] += 1   # [0] = ACCEPTED
        except L.LogError: pass
        if p:
            j = rng.randrange(len(p)); q = list(p); q[j] = flipbit(p[j]); ctrial("flip_path_bit", lambda: L.verify_consistency(m, N, r1, root, q))
        ctrial("wrong_old_root", lambda: L.verify_consistency(m, N, flipbit(r1), root, p))
        # rewritten history: operator changes old leaf k<m, builds a new tree of size N, and supplies the best proof it can (its own, honestly generated from the altered tree)
        for _ in range(5):
            k = rng.randrange(m); alt = list(lh); alt[k] = L.leaf_hash(b"FORGED-%d" % k); ra = L.merkle_root(alt); pa = L.consistency_proof(alt, m)
            ctrial("altered_old_leaf", lambda: L.verify_consistency(m, N, r1, ra, pa))
            k2 = rng.randrange(m); dl = lh[:k2] + lh[k2 + 1:]   # deletion of an old entry, then pad with a new entry to keep size N
            dl = dl + [L.leaf_hash(b"pad")]; rd = L.merkle_root(dl); pd = L.consistency_proof(dl, m)
            ctrial("deleted_old_leaf", lambda: L.verify_consistency(m, N, r1, rd, pd))
        # shrunk log: new tree smaller than old STH claims
        ctrial("shrunk_log", lambda: L.verify_consistency(N, m, root, r1, p))
    rec["consistency"] = {"n_proofs": len(cons), "points": cons, "tamper": cdet, "ceil_log2_N": (N - 1).bit_length()}
    out["sizes"][str(N)] = rec
    print(f"N={N} done", file=sys.stderr)

# third-party vectors
V = json.load(open(os.path.join(SRC, "tests", "fixtures", "trust", "merkle_vectors.json")))
b = lambda s: base64.b64decode(s) if s is not None else b""
res = {"inclusion": [0, 0], "consistency": [0, 0]}
for v in V["inclusion"]:
    res["inclusion"][1] += 1
    try:
        path = [b(x) for x in (v["proof"] or [])]
        L.verify_inclusion(v["leafIdx"], v["treeSize"], b(v["leafHash"]), path, b(v["root"])); err = False
    except Exception: err = True
    res["inclusion"][0] += (err == v["wantErr"])
for v in V["consistency"]:
    res["consistency"][1] += 1
    try:
        L.verify_consistency(v["size1"], v["size2"], b(v["root1"]), b(v["root2"]), [b(x) for x in (v["proof"] or [])]); err = False
    except Exception: err = True
    res["consistency"][0] += (err == v["wantErr"])
out["vectors_agree_with_expected_[agree,total]"] = res
json.dump(out, sys.stdout, indent=1)
