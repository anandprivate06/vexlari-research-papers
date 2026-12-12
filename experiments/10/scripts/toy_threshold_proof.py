#!/usr/bin/env python3
"""Toy zero-knowledge proofs (paper 10, experiment B). Group arithmetic: ecpy 1.2.5 (secp256k1) from PyPI, in this experiment's own venv.
The protocol code (Pedersen commitments, Schnorr/CDS sigma protocols made non-interactive with Fiat-Shamir, bit-decomposition range proof)
is WRITTEN BY THE EXPERIMENT AUTHOR, is NOT audited, is NOT constant-time, and is a toy to measure proof size and time. It is not a SNARK.

Statements proved
  S1  "I know (v, r) opening commitment C"                       (Schnorr PoK of opening, 2 secrets)
  S2  "committed score v satisfies v >= T"                          (range proof on C - T*G, k bits)
  S3  "committed per-episode outcomes b_1..b_N are bits and their sum is >= T"   (N bit proofs + homomorphic sum + range proof)
Aggregation rule proved in S3 is only 'number of passing episodes >= T'. It does NOT include weights, tiers or the safety floor of Scoring v1.
Output: results_zk_toy.json
"""
import hashlib, json, os, secrets, statistics as st, sys, time
from ecpy.curves import Curve, Point
CV = Curve.get_curve("secp256k1"); G = CV.generator; Q = CV.order
def enc(P): return bytes(CV.encode_point(P, compressed=True))
def dec(b): return CV.decode_point(b)
def hs(*parts):
    h = hashlib.sha256()
    for p in parts: h.update(len(p).to_bytes(4, "big")); h.update(p)
    return int.from_bytes(h.digest(), "big") % Q
def nz(): return secrets.randbelow(Q - 1) + 1
def hash_to_point(tag: bytes):
    ctr = 0
    while True:
        x = int.from_bytes(hashlib.sha256(tag + ctr.to_bytes(4, "big")).digest(), "big")
        for prefix in (2, 3):
            try:
                P = dec(bytes([prefix]) + (x % CV.field).to_bytes(32, "big"))
                if P is not None and CV.is_on_curve(P): return P
            except Exception: pass
        ctr += 1
H = hash_to_point(b"vexlari-paper10-pedersen-H")  # nothing-up-my-sleeve second generator
def commit(v, r): return (v % Q) * G + r * H
def sub_T(C, T): return C + (-((T % Q) * G))
def neg(P): return -P

# --- S1: PoK of opening
def pok_prove(C, v, r):
    a, b = nz(), nz(); A = a * G + b * H
    c = hs(b"pok", enc(C), enc(A)); return {"A": enc(A), "zv": (a + c * v) % Q, "zr": (b + c * r) % Q}
def pok_verify(C, p):
    A = dec(p["A"]); c = hs(b"pok", enc(C), enc(A))
    return p["zv"] * G + p["zr"] * H == A + c * C
def pok_size(p): return 33 + 32 + 32

# --- bit proof (CDS OR): C commits to 0 or 1 with base G,H ; Y0=C, Y1=C-G, both w.r.t. base H
def bit_prove(C, b, r):
    Y = [C, C + neg(G)]; k = nz(); fake_c, fake_z = nz(), nz(); A = [None, None]
    fb = 1 - b
    A[b] = k * H; A[fb] = fake_z * H + neg(fake_c * Y[fb])
    c = hs(b"bit", enc(C), enc(A[0]), enc(A[1]))
    cs = [0, 0]; cs[fb] = fake_c; cs[b] = (c - fake_c) % Q
    zs = [0, 0]; zs[fb] = fake_z; zs[b] = (k + cs[b] * r) % Q
    return {"A0": enc(A[0]), "A1": enc(A[1]), "c0": cs[0], "z0": zs[0], "z1": zs[1]}
def bit_verify(C, p):
    Y = [C, C + neg(G)]; A = [dec(p["A0"]), dec(p["A1"])]
    c = hs(b"bit", enc(C), enc(A[0]), enc(A[1])); c0 = p["c0"]; c1 = (c - c0) % Q
    return p["z0"] * H == A[0] + c0 * Y[0] and p["z1"] * H == A[1] + c1 * Y[1]
def bit_size(p): return 33 * 2 + 32 * 3

# --- range proof: C' commits to x in [0, 2^k)
def range_prove(x, r, k, Cp=None):
    bits = [(x >> i) & 1 for i in range(k)]
    rs = [nz() for _ in range(k - 1)]
    last = (r - sum(rs[i] * (1 << i) for i in range(k - 1))) * pow(1 << (k - 1), -1, Q) % Q
    rs.append(last)
    Cs = [commit(b, ri) for b, ri in zip(bits, rs)]
    return {"Cs": [enc(c) for c in Cs], "bit": [bit_prove(c, b, ri) for c, b, ri in zip(Cs, bits, rs)]}
def range_verify(Cp, p, k):
    if len(p["Cs"]) != k: return False
    Cs = [dec(b) for b in p["Cs"]]
    acc = None
    for i, c in enumerate(Cs):
        t = (1 << i) * c; acc = t if acc is None else acc + t
    if acc != Cp: return False
    return all(bit_verify(c, bp) for c, bp in zip(Cs, p["bit"]))
def range_size(p): return len(p["Cs"]) * 33 + sum(bit_size(b) for b in p["bit"])

def timed(f, reps):
    ts = []; out = None
    for _ in range(reps):
        t0 = time.perf_counter(); out = f(); ts.append(time.perf_counter() - t0)
    return out, ts
def stats(ts): return {"mean_s": round(st.mean(ts), 4), "sd_s": round(st.stdev(ts), 4) if len(ts) > 1 else 0.0, "min_s": round(min(ts), 4), "max_s": round(max(ts), 4), "reps": len(ts)}

OUT = {"library": "ecpy 1.2.5 (pure Python), secp256k1", "python": sys.version.split()[0], "host_note": "wall-clock on a shared, heavily loaded 8-core VM; treat times as upper-bound indications", "tests": {}, "timing": {}}
REPS = 5
# ---- correctness and soundness tests
K = 10; T = 700; v = 842  # score in per-mille
r = nz(); C = commit(v, r)
OUT["tests"]["S1_pok_honest_accepts"] = pok_verify(C, pok_prove(C, v, r))
OUT["tests"]["S1_pok_wrong_value_rejects"] = not pok_verify(C, pok_prove(C, v + 1, r))
Cp = sub_T(C, T); pf = range_prove(v - T, r, K)
OUT["tests"]["S2_v_ge_T_honest_accepts"] = range_verify(Cp, pf, K)
OUT["tests"]["S2_wrong_threshold_rejects(T+200 > v)"] = not range_verify(sub_T(C, T + 200), pf, K)
# cheating prover: v < T, tries bits of (v-T) mod 2^K
v_low = 500; r2 = nz(); C2 = commit(v_low, r2)
try:
    pf_cheat = range_prove((v_low - T) % (1 << K), r2, K); cheat_ok = range_verify(sub_T(C2, T), pf_cheat, K)
except Exception as e: cheat_ok = False
OUT["tests"]["S2_v_lt_T_cheating_wraparound_accepted"] = cheat_ok
# mutation test on proof fields
n_mut = 0; n_rej = 0
for t in range(60):
    p2 = json.loads(json.dumps({"Cs": [x.hex() for x in pf["Cs"]], "bit": [{k_: (x.hex() if isinstance(x, (bytes, bytearray)) else x) for k_, x in b.items()} for b in pf["bit"]]}))
    i = secrets.randbelow(K); field = ["z0", "z1", "c0"][t % 3]
    bp = p2["bit"][i]; bp[field] = (bp[field] + 1) % Q
    q = {"Cs": [bytes.fromhex(x) for x in p2["Cs"]], "bit": [{k_: (bytes.fromhex(x) if k_ in ("A0", "A1") else x) for k_, x in b.items()} for b in p2["bit"]]}
    n_mut += 1
    try: n_rej += (not range_verify(Cp, q, K))
    except Exception: n_rej += 1
OUT["tests"]["S2_proof_field_mutations"] = {"mutations": n_mut, "rejected": n_rej}
# S3 tests
def s3_prove(bits, rs, T3, k):
    Cs = [commit(b, ri) for b, ri in zip(bits, rs)]
    bps = [bit_prove(c, b, ri) for c, b, ri in zip(Cs, bits, rs)]
    rsum = sum(rs) % Q; ksum = sum(bits)
    return {"Cs": Cs, "bits": bps, "range": range_prove(ksum - T3, rsum, k)}
def s3_verify(pf3, T3, k):
    acc = None
    for c, bp in zip(pf3["Cs"], pf3["bits"]):
        if not bit_verify(c, bp): return False
        acc = c if acc is None else acc + c
    return range_verify(sub_T(acc, T3), pf3["range"], k)
def s3_size(pf3): return 33 * len(pf3["Cs"]) + sum(bit_size(b) for b in pf3["bits"]) + range_size(pf3["range"])
import math
for N in (10, 25, 50, 100):
    bits = [1 if i < int(0.8 * N) else 0 for i in range(N)]; secrets.SystemRandom().shuffle(bits)
    rs = [nz() for _ in range(N)]; T3 = math.ceil(0.7 * N); k = max(1, (N - T3).bit_length() + 1)  # range for sum-T in [0, 2^k)
    pf3, tp = timed(lambda: s3_prove(bits, rs, T3, k), REPS)
    ok, tv = timed(lambda: s3_verify(pf3, T3, k), REPS)
    # threshold above the true count must reject
    rej = not s3_verify(pf3, math.ceil(0.9 * N), k)
    OUT["timing"][f"S3_N{N}"] = {"episodes": N, "passing": sum(bits), "threshold_T": T3, "range_bits": k, "proof_bytes": s3_size(pf3), "verify_accepts": ok,
                                  "verify_rejects_higher_threshold": rej, "prove": stats(tp), "verify": stats(tv)}
    print("S3", N, OUT["timing"][f"S3_N{N}"], flush=True)
# S3 cheating: claim >=T with count below T via non-bit commitments
N = 10; T3 = 8; k = 3
rs = [nz() for _ in range(N)]; vals = [1] * 6 + [0] * 4  # only 6 pass; claim >= 8
Cs = [commit(b, ri) for b, ri in zip(vals, rs)]
bps = [bit_prove(c, b, ri) for c, b, ri in zip(Cs, vals, rs)]
try: cheat = s3_verify({"Cs": Cs, "bits": bps, "range": range_prove((sum(vals) - T3) % (1 << k), sum(rs) % Q, k)}, T3, k)
except Exception: cheat = False
OUT["tests"]["S3_6_of_10_claimed_ge_8_wraparound_accepted"] = cheat
# non-bit value 2 in a commitment: bit proof for b=1 branch with value 2 must fail
r_ = nz(); Cb = commit(2, r_)
try: bad = bit_verify(Cb, bit_prove(Cb, 1, r_))
except Exception: bad = False
OUT["tests"]["S3_commitment_to_value_2_passes_bit_proof"] = bad
# S1 / S2 timing & size
_, tp = timed(lambda: pok_prove(C, v, r), REPS); pk = pok_prove(C, v, r); _, tv = timed(lambda: pok_verify(C, pk), REPS)
OUT["timing"]["S1_pok_opening"] = {"proof_bytes": pok_size(pk), "prove": stats(tp), "verify": stats(tv)}
for K2 in (10,):
    pf2, tp = timed(lambda: range_prove(v - T, r, K2), REPS); _, tv = timed(lambda: range_verify(Cp, pf2, K2), REPS)
    OUT["timing"][f"S2_score_ge_T_k{K2}"] = {"score_range_bits": K2, "proof_bytes": range_size(pf2), "prove": stats(tp), "verify": stats(tv)}
# curve point mult microbenchmark
_, tm = timed(lambda: nz() * G, 50); OUT["timing"]["scalar_mult_secp256k1_ecpy"] = stats(tm)
json.dump(OUT, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results_zk_toy.json"), "w"), indent=1)
print(json.dumps(OUT["tests"], indent=1))
