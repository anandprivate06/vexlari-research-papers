#!/usr/bin/env python3
"""Probe of the PyPI package noknow 0.2.0 ('Non-Interactive Zero-Knowledge Proof Implementation in Pure Python', Schnorr-style).
It proves knowledge of a secret (hash of a string) relative to a public signature; it has no range/threshold statements, so it cannot
prove 'score >= T'. We measure it and test whether its proof leaks the derived key (response m = r + c*key computed over the integers
with r of field size, not reduced modulo the group order). Output: results_noknow.json"""
import json, os, statistics as st, time
from noknow.core import ZK
res = {"package": "noknow 0.2.0 (ecpy 1.2.5)"}
zk = ZK.new(curve_name="secp256k1", hash_alg="sha256")
secret = "score=842/1000"
t = []; sizes = []; ok = 0; vt = []; leaked = 0; N = 40
for _ in range(N):
    zk = ZK.new(curve_name="secp256k1", hash_alg="sha256")
    sig = zk.create_signature(secret)
    t0 = time.perf_counter(); pf = zk.create_proof(secret, "claim:score>=700"); t.append(time.perf_counter() - t0)
    t0 = time.perf_counter(); good = zk.verify(pf, sig, "claim:score>=700"); vt.append(time.perf_counter() - t0); ok += bool(good)
    bad = zk.verify(pf, sig, "claim:score>=900")
    assert not bad
    sizes.append(len(pf.dump()) + len(sig.dump()))
    # key-recovery attempt from public values only (c, m, signature point)
    P = zk._to_point(sig); found = False
    base = pf.m // pf.c
    for d in range(0, 64):
        cand = base - d
        if cand > 0 and cand * zk.curve.generator == P: found = True; break
    leaked += found
res.update({"runs": N, "honest_verify_accepts": ok, "wrong_claim_text_rejected": True, "prove_mean_s": round(st.mean(t), 4), "prove_sd_s": round(st.stdev(t), 4),
            "verify_mean_s": round(st.mean(vt), 4), "verify_sd_s": round(st.stdev(vt), 4), "proof_plus_signature_serialised_bytes_mean": round(st.mean(sizes), 1),
            "derived_key_recovered_from_public_proof": f"{leaked}/{N}",
            "note": "key recovered = the sha256-derived private scalar, from (c, m, public point) only"})
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results_noknow.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
