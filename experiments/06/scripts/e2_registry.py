"""06-E2: fleet identity registry as an RFC 6962/9162-style Merkle log (pg trust.log code + `pg log` CLI).
Usage: python -I e2_registry.py <workdir> <out.json> <N>
Leaves = canonical JSON registration records for N robots; operator key = own P-256 key (not VEXLARI).
Tests: inclusion for every leaf (in-process), pg CLI sample, revocation event appended, consistency N -> N+1,
tampering, stale-head replay, forked (split-view) tree. No network, no blockchain, no robot hardware."""
import hashlib, json, os, statistics as st, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from provingground.jcs import canonicalize
from provingground.trust import log as L
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
wd, out, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(wd, exist_ok=True)
res = {"N": N, "loadavg_start": loadavg()}
op = ec.generate_private_key(ec.SECP256R1()); other = ec.generate_private_key(ec.SECP256R1())
pem = lambda k: k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
open(f"{wd}/op.pub.pem", "wb").write(pem(op)); open(f"{wd}/other.pub.pem", "wb").write(pem(other))
def sth(key, leaves, ts="2026-12-12T00:00:00Z", key_id="registry-op-1"):
    d = {"format": "vexlari-sth/1", "log": "exp06-fleet-registry", "origin": "example.invalid/fleet/1", "tree_size": len(leaves), "root_hash": L.merkle_root(leaves).hex(), "timestamp": ts}
    r, s = decode_dss_signature(key.sign(canonicalize(d), ec.ECDSA(hashes.SHA256())))
    d["signature"] = {"alg": "ES256", "key_id": key_id, "value": b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))}; return d
def rec(i, event="register", extra=""):
    return canonicalize({"event": event, "robot": f"robot-{i:04d}", "pubkey_sha256": hashlib.sha256(b"pub%d" % i).hexdigest(), "seq": i, "note": extra})
def wr(name, obj): p = f"{wd}/{name}"; json.dump(obj, open(p, "w"), indent=2); return p
cpu = time.process_time
leaves = [L.leaf_hash(rec(i)) for i in range(N)]
t = cpu(); root = L.merkle_root(leaves); res["root_build_cpu_s"] = cpu() - t
S = sth(op, leaves); sp = wr("sth.json", S)
# inclusion for every leaf, in-process
sizes, tt, bad = [], [], 0
for i in range(N):
    t = cpu(); path = L.inclusion_proof(leaves, i); tg = cpu() - t
    t = cpu()
    try: L.verify_inclusion(i, N, leaves[i], path, root)
    except L.LogError: bad += 1
    tt.append(cpu() - t); sizes.append(len(path))
res["inclusion_all_leaves"] = {"verified": N - bad, "of": N, "path_len_min": min(sizes), "path_len_max": max(sizes), "verify_cpu_s_median": st.median(tt), "verify_cpu_s_max": max(tt)}
res["inclusion_proof_json_bytes_leaf_mid"] = len(json.dumps({"leaf_index": N // 2, "tree_size": N, "inclusion_path": [h.hex() for h in L.inclusion_proof(leaves, N // 2)]}, indent=2).encode())
# CLI sample: first, mid, last, 3 reps
cli = []
for idx in sorted({0, N // 2, N - 1}):
    pp = wr(f"inc-{idx}.json", {"leaf_index": idx, "tree_size": N, "inclusion_path": [h.hex() for h in L.inclusion_proof(leaves, idx)]})
    rs = [run_cli(PG, "log", "verify-inclusion", "--sth", sp, "--proof", pp, "--leaf-hash", leaves[idx].hex(), "--public-key", f"{wd}/op.pub.pem") for _ in range(3)]
    cli.append({"leaf": idx, "rc": [r[0] for r in rs], "wall_s": [r[2] for r in rs], "cpu_s": [r[3] for r in rs], "out": rs[0][1][:100]})
res["cli_inclusion"] = cli
# failure matrix (CLI)
mid = N // 2; good = json.load(open(f"{wd}/inc-{mid}.json")); F = []
def tryv(label, sth_path, proof, leaf=None, key="op"):
    pp = wr("tmp-proof.json", proof); rc, o, _, _ = run_cli(PG, "log", "verify-inclusion", "--sth", sth_path, "--proof", pp, "--leaf-hash", (leaf or leaves[mid]).hex(), "--public-key", f"{wd}/{key}.pub.pem")
    F.append({"case": label, "rc": rc, "out": o[:140]})
if N > 1:
    tryv("tampered path[0]", sp, dict(good, inclusion_path=["0" * 64] + good["inclusion_path"][1:]))
    tryv("path truncated", sp, dict(good, inclusion_path=good["inclusion_path"][:-1]))
    tryv("path extended", sp, dict(good, inclusion_path=good["inclusion_path"] + ["0" * 64]))
    tryv("wrong leaf_index", sp, dict(good, leaf_index=(mid + 1) % N))
tryv("wrong leaf hash (unregistered robot)", sp, good, leaf=L.leaf_hash(rec(N + 7)))
tryv("proof tree_size != STH tree_size", sp, dict(good, tree_size=N + 1))
tryv("STH checked with another operator key", sp, good, key="other")
bs = json.load(open(sp)); bs["root_hash"] = "00" * 32; tryv("STH root edited, signature kept", wr("sth-edit.json", bs), good)
bs = json.load(open(sp)); bs["tree_size"] = N + 1; tryv("STH tree_size edited, signature kept", wr("sth-edit2.json", bs), good)
res["failure_matrix"] = F
# revocation event appended at index N
leaves2 = leaves + [L.leaf_hash(rec(mid, "revoke", "key compromised (simulated)"))]
S2 = sth(op, leaves2, ts="2026-12-12T01:00:00Z"); sp2 = wr("sth2.json", S2)
rp = wr("inc-revoke.json", {"leaf_index": N, "tree_size": N + 1, "inclusion_path": [h.hex() for h in L.inclusion_proof(leaves2, N)]})
rc, o, _, _ = run_cli(PG, "log", "verify-inclusion", "--sth", sp2, "--proof", rp, "--leaf-hash", leaves2[N].hex(), "--public-key", f"{wd}/op.pub.pem")
cp = wr("cons.json", {"tree_size_1": N, "tree_size_2": N + 1, "consistency_path": [h.hex() for h in L.consistency_proof(leaves2, N)]})
rc2, o2, _, _ = run_cli(PG, "log", "verify-consistency", "--old-sth", sp, "--new-sth", sp2, "--proof", cp, "--public-key", f"{wd}/op.pub.pem")
res["revocation_event"] = {"inclusion_rc": rc, "inclusion_out": o[:100], "consistency_rc": rc2, "consistency_out": o2[:100], "consistency_proof_hashes": len(L.consistency_proof(leaves2, N)),
                           "consistency_proof_json_bytes": len(json.dumps(json.load(open(cp)), indent=2).encode())}
# stale-head replay: the revoked robot's registration still verifies against the OLD STH
rc3, o3, _, _ = run_cli(PG, "log", "verify-inclusion", "--sth", sp, "--proof", f"{wd}/inc-{mid}.json", "--leaf-hash", leaves[mid].hex(), "--public-key", f"{wd}/op.pub.pem")
res["stale_head_replay"] = {"old_sth_still_verifies_registration_rc": rc3, "out": o3[:100], "note": "pg checks signature and Merkle path only; it does not know a later revoke entry exists"}
# fork: same size N+1, different last leaf, same key
leaves_f = leaves + [L.leaf_hash(rec(mid, "register", "different history"))]
Sf = sth(op, leaves_f, ts="2026-12-12T01:00:00Z"); spf = wr("sth-fork.json", Sf)
rcf, of, _, _ = run_cli(PG, "log", "verify-inclusion", "--sth", spf, "--proof", wr("inc-f.json", {"leaf_index": N, "tree_size": N + 1, "inclusion_path": [h.hex() for h in L.inclusion_proof(leaves_f, N)]}), "--leaf-hash", leaves_f[N].hex(), "--public-key", f"{wd}/op.pub.pem")
rcc, oc, _, _ = run_cli(PG, "log", "verify-consistency", "--old-sth", sp2, "--new-sth", spf, "--proof", wr("cons-fork.json", {"tree_size_1": N + 1, "tree_size_2": N + 1, "consistency_path": []}), "--public-key", f"{wd}/op.pub.pem")
rcg, og, _, _ = run_cli(PG, "log", "verify-consistency", "--old-sth", sp, "--new-sth", spf, "--proof", cp, "--public-key", f"{wd}/op.pub.pem")
res["fork"] = {"fork_sth_verifies_alone_rc": rcf, "same_size_different_root_rc": rcc, "same_size_out": oc[:120], "honest_consistency_proof_against_fork_rc": rcg, "against_fork_out": og[:120]}
res["loadavg_end"] = loadavg(); json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1)[:3500])
