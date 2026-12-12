"""E5: FIPS 205 SLH-DSA sizes from the pure-Python `slh-dsa` 0.2.5 package (one sign+verify per parameter set; pure Python, so timings are NOT comparable
with the C-library timings of E1 and are recorded only as wall seconds for transparency). Usage: python -I e5_slhdsa_size_check.py <out.json> <paramset,...>"""
import json, sys, time, slhdsa
out, names = sys.argv[1], sys.argv[2].split(","); res = {}
msg = b"exp09 slh-dsa size check"
for n in names:
    par = getattr(slhdsa, n)
    t = time.perf_counter(); kp = slhdsa.KeyPair.gen(par); tg = time.perf_counter() - t
    t = time.perf_counter(); sig = kp.sign(msg); ts = time.perf_counter() - t
    t = time.perf_counter(); ok = kp.verify(msg, sig); tv = time.perf_counter() - t
    bad = kp.verify(msg + b"x", sig)
    res[n] = {"sig_bytes": len(sig), "pubkey_bytes": len(kp.pub.digest()), "verify_ok": bool(ok), "verify_modified_msg": bool(bad), "wall_s_pure_python": {"keygen": tg, "sign": ts, "verify": tv}}
    print(n, res[n], flush=True)
json.dump(res, open(out, "w"), indent=1)
