"""E3: transparency-log inclusion proof / signed-tree-head size by tree size N and signature scheme,
and verification by pg 0.4.2 (ES256, PS256 STHs). Usage: python -I e3_log_bundle.py <workdir> <out.json> <N,N,...> (one invocation per N group keeps each run under the 300 s limit)
Tree: RFC 6962 hashing (SHA-256, 0x00 leaf / 0x01 node), built bottom-up here and cross-checked
against provingground.trust.log for small N and against `pg log verify-inclusion` for all N."""
import hashlib, json, os, subprocess, sys, time, statistics
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from provingground.jcs import canonicalize
from provingground.trust import log as pglog
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa, padding, ed25519, mldsa
from pqcrypto.sign import falcon_512, sphincs_sha2_128s_simple, sphincs_sha2_128f_simple
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
wd, out = sys.argv[1:3]; NS = [int(x) for x in sys.argv[3].split(",")]; os.makedirs(wd, exist_ok=True)
H = hashlib.sha256
def levels(n):
    lv = [[H(b"\x00" + b"entry-%d" % i).digest() for i in range(n)]]
    while len(lv[-1]) > 1:
        c = lv[-1]; nxt = [H(b"\x01" + c[i] + c[i + 1]).digest() for i in range(0, len(c) - 1, 2)]
        if len(c) % 2: nxt.append(c[-1])   # odd node promoted unchanged = RFC 6962 tree shape
        lv.append(nxt)
    return lv
def path(lv, idx):
    p = []
    for c in lv[:-1]:
        s = idx ^ 1
        if s < len(c): p.append(c[s])
        idx //= 2
    return p
# keys
ec_key = ec.generate_private_key(ec.SECP256R1()); rsa_key = rsa.generate_private_key(65537, 3072)
open(f"{wd}/ec.pub.pem", "wb").write(ec_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
open(f"{wd}/rsa.pub.pem", "wb").write(rsa_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
def sig_es256(m):
    r, s = decode_dss_signature(ec_key.sign(m, ec.ECDSA(hashes.SHA256()))); return r.to_bytes(32, "big") + s.to_bytes(32, "big")
def sig_ps256(m): return rsa_key.sign(m, padding.PSS(padding.MGF1(hashes.SHA256()), 32), hashes.SHA256())
ed = ed25519.Ed25519PrivateKey.generate(); m44 = mldsa.MLDSA44PrivateKey.generate(); m65 = mldsa.MLDSA65PrivateKey.generate(); m87 = mldsa.MLDSA87PrivateKey.generate()
fpk, fsk = falcon_512.generate_keypair(); s1pk, s1sk = sphincs_sha2_128s_simple.generate_keypair(); s2pk, s2sk = sphincs_sha2_128f_simple.generate_keypair()
SIGNERS = [("ES256", sig_es256), ("PS256 (RSA-3072)", sig_ps256), ("Ed25519", ed.sign), ("ML-DSA-44", m44.sign), ("ML-DSA-65", m65.sign), ("ML-DSA-87", m87.sign),
           ("Falcon-512", lambda m: falcon_512.sign(fsk, m)), ("SPHINCS+-SHA2-128s", lambda m: sphincs_sha2_128s_simple.sign(s1sk, m)), ("SPHINCS+-SHA2-128f", lambda m: sphincs_sha2_128f_simple.sign(s2sk, m))]
res = {"loadavg_start": loadavg(), "rows": [], "cli": []}
for N in NS:
    lv = levels(N); root = lv[-1][0]
    for label, idx in (("mid", N // 2), ("last", N - 1)):
        p = path(lv, idx); leaf = lv[0][idx]
        if N <= 1000:   # cross-check against pg's own reference implementation
            assert [h.hex() for h in pglog.inclusion_proof(lv[0], idx)] == [h.hex() for h in p]
            assert pglog.merkle_root(lv[0]) == root
        proof = {"leaf_index": idx, "tree_size": N, "inclusion_path": [h.hex() for h in p]}
        pj = json.dumps(proof, indent=2); open(f"{wd}/proof-{N}-{label}.json", "w").write(pj)
        row = {"N": N, "which": label, "path_len": len(p), "proof_binary_bytes": 32 * len(p), "proof_json_bytes": len(pj.encode()), "sth_sizes": {}}
        sth = {"format": "vexlari-sth/1", "log": "exp09-log", "origin": "example.invalid/log/1", "tree_size": N, "root_hash": root.hex(), "timestamp": "2026-12-12T00:00:00Z"}
        for name, fn in SIGNERS:
            sg = fn(canonicalize(sth)); d = dict(sth); d["signature"] = {"alg": name.split()[0], "key_id": "exp09-key", "value": b64(sg)}
            js = json.dumps(d, indent=2); row["sth_sizes"][name] = {"sig_bytes": len(sg), "sth_json_bytes": len(js.encode()), "bundle_json_bytes": len(js.encode()) + len(pj.encode())}
            if name in ("ES256", "PS256 (RSA-3072)"):
                alg = "ES256" if name == "ES256" else "PS256"; d["signature"]["alg"] = alg
                json.dump(d, open(f"{wd}/sth-{N}-{label}-{alg}.json", "w"), indent=2)
        res["rows"].append(row)
        # pg CLI verification: 3 reps each for ES256 and PS256, plus a tamper control
        for alg, pub in (("ES256", "ec"), ("PS256", "rsa")):
            args = [PG, "log", "verify-inclusion", "--sth", f"{wd}/sth-{N}-{label}-{alg}.json", "--proof", f"{wd}/proof-{N}-{label}.json", "--leaf-hash", leaf.hex(), "--public-key", f"{wd}/{pub}.pub.pem"]
            reps = [run_cli(*args) for _ in range(3)]
            res["cli"].append({"N": N, "which": label, "alg": alg, "rc": [r[0] for r in reps], "out": reps[0][1], "wall_s": [r[2] for r in reps], "cpu_s": [r[3] for r in reps]})
        if label == "mid":
            tp = dict(proof)
            if p: tp["inclusion_path"] = ["0" * 64] + proof["inclusion_path"][1:]; tamper = "path[0] zeroed"
            else: tamper = "N=1: wrong leaf hash"
            json.dump(tp, open(f"{wd}/proof-{N}-tamper.json", "w"))
            lh = leaf.hex() if p else "0" * 64
            rc, o, w, c = run_cli(PG, "log", "verify-inclusion", "--sth", f"{wd}/sth-{N}-mid-ES256.json", "--proof", f"{wd}/proof-{N}-tamper.json", "--leaf-hash", lh, "--public-key", f"{wd}/ec.pub.pem")
            res["cli"].append({"N": N, "which": "tamper-control", "alg": "ES256", "tamper": tamper, "rc": [rc], "out": o})
        # in-process Merkle recomputation time (CPU), 5 reps x 200 loops
        ts = []
        for _ in range(5):
            t = time.process_time()
            for _ in range(200): pglog.root_from_inclusion_proof(idx, N, leaf, p)
            ts.append((time.process_time() - t) / 200)
        row["merkle_recompute_cpu_s"] = ts
    print("N", N, "done", flush=True); del lv
res["loadavg_end"] = loadavg()
json.dump(res, open(out, "w"), indent=1)
