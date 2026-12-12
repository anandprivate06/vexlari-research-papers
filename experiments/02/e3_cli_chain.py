#!/usr/bin/env python3
"""E5: wall-clock cost of the `pg` CLI for log proofs (N=10..100000) vs the hash-chain verifier on n lines.
Usage: lab/venv/bin/python -I e3_cli_chain.py <rep> > raw/e3_rep<rep>.json   (CLI invoked with env -i, no network; 3 reps = 3 invocations)
Chain baseline uses a SYNTHETIC trace (messages copied from a real r1 trace, re-chained under the documented rule) so that sizes up to 100000 lines are possible.
"""
import base64, hashlib, io, json, os, subprocess, sys, time, copy, statistics
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from provingground.jcs import canonicalize
from provingground.trust import log as L
from provingground.sai.trace import verify_trace
rep = int(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "work", "e3"); os.makedirs(W, exist_ok=True)
PG = os.path.join(HERE, "..", "..", "lab", "venv", "bin", "pg")
ENV = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin"}
key = serialization.load_pem_private_key(open(os.path.join(HERE, "work", "key.pem"), "rb").read(), password=None)
sha = lambda b: hashlib.sha256(b).hexdigest()
def sth(size, root):
    d = {"format": "vexlari-sth/1", "log": "test-log", "origin": "example.test/log/1", "tree_size": size, "root_hash": root.hex(), "timestamp": "2026-12-12T00:00:00Z"}
    r, s = decode_dss_signature(key.sign(canonicalize(d), ec.ECDSA(hashes.SHA256())))
    d["signature"] = {"alg": "ES256", "key_id": "test-log-1", "value": base64.urlsafe_b64encode(r.to_bytes(32, "big") + s.to_bytes(32, "big")).rstrip(b"=").decode()}
    return d
def cli(*a):
    t = time.perf_counter(); p = subprocess.run([PG, *a], env=ENV, capture_output=True, text=True, timeout=250)
    return time.perf_counter() - t, p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1:] 
PUB = os.path.join(HERE, "work", "pub.pem")
out = {"rep": rep, "log_cli": {}, "chain": {}}
for N in (10, 100, 1000, 10000, 100000):
    lh = [L.leaf_hash(f"entry-{i}".encode()) for i in range(N)]; root = L.merkle_root(lh); i = N // 3
    json.dump(sth(N, root), open(f"{W}/sth{N}.json", "w"))
    json.dump({"leaf_index": i, "tree_size": N, "inclusion_path": [x.hex() for x in L.inclusion_proof(lh, i)]}, open(f"{W}/inc{N}.json", "w"))
    m = N // 2; json.dump(sth(m, L.merkle_root(lh[:m])), open(f"{W}/old{N}.json", "w"))
    json.dump({"tree_size_1": m, "tree_size_2": N, "consistency_path": [x.hex() for x in L.consistency_proof(lh, m)]}, open(f"{W}/cons{N}.json", "w"))
    a = cli("log", "verify-inclusion", "--sth", f"{W}/sth{N}.json", "--proof", f"{W}/inc{N}.json", "--leaf-hash", lh[i].hex(), "--public-key", PUB)
    b = cli("log", "verify-consistency", "--old-sth", f"{W}/old{N}.json", "--new-sth", f"{W}/sth{N}.json", "--proof", f"{W}/cons{N}.json", "--public-key", PUB)
    out["log_cli"][N] = {"inclusion": {"s": a[0], "rc": a[1], "last": a[2]}, "consistency": {"s": b[0], "rc": b[1], "last": b[2]}}
    print("log", N, a[1], b[1], file=sys.stderr)
# no-op CLI baseline (process start cost)
out["cli_baseline_version_s"] = cli("--version")[0]
tmpl = [json.loads(x) for x in open(os.path.join(HERE, "work", "runs", "r1.trace.jsonl"), "rb")]
GEN = "provingground-sai-trace-v0.1\0"
for n in (10, 100, 1000, 10000, 100000):
    msgs = [copy.deepcopy(tmpl[i % len(tmpl)]) for i in range(n)]
    for i, m in enumerate(msgs):
        m["trace_id"] = tmpl[0]["trace_id"]; m["prev_hash"] = sha((GEN + m["trace_id"].lower()).encode()) if i == 0 else msgs[i - 1]["hash"]
        m["hash"] = sha(canonicalize({k: v for k, v in m.items() if k != "hash"}))
    data = b"".join(canonicalize(m) + b"\n" for m in msgs); path = f"{W}/chain{n}.jsonl"; open(path, "wb").write(data)
    ts = []
    for _ in range(3):
        t = time.perf_counter(); r = verify_trace(io.BytesIO(data)); ts.append(time.perf_counter() - t)
    c = cli("trace", "verify", path)
    out["chain"][n] = {"bytes": len(data), "inproc_s": ts, "ok": r.ok, "sha256": sha(data), "cli_s": c[0], "cli_rc": c[1]}
    os.remove(path); print("chain", n, r.ok, file=sys.stderr)
json.dump(out, sys.stdout, indent=1)
