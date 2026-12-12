"""06-E1: simulated fleet of N machine identities (own P-256 key each), self-signed attestations (Scorecard v1 self-sign).
Usage: python -I e1_fleet.py <unsigned card.json> <workdir> <out.json> <N>
In-process (pg library code) for all N; `pg` CLI for a sample of 10 identities. No robot hardware, no network, no blockchain."""
import json, os, statistics as st, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from provingground.verify import self_sign, verify_scorecard, SignatureError
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
card_path, wd, out, N = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); os.makedirs(wd, exist_ok=True)
card = json.load(open(card_path)); res = {"N": N, "loadavg_start": loadavg()}
def cpu(fn):
    t = time.process_time(); r = fn(); return r, time.process_time() - t
priv, pub, pems, tg = [], [], [], 0.0
for i in range(N):
    k, c = cpu(lambda: ec.generate_private_key(ec.SECP256R1())); tg += c
    priv.append(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    pub.append(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
res["keygen_cpu_s_total"] = tg
signed, ts = [], []
for i in range(N):
    s, c = cpu(lambda: self_sign(card, priv[i], key_id=f"robot-{i:04d}", verify_url=f"https://example.invalid/fleet/robot-{i:04d}.pem")); signed.append(s); ts.append(c)
res["sign_cpu_s"] = {"median": st.median(ts), "min": min(ts), "max": max(ts)}
res["signed_card_json_bytes_indent2"] = len(json.dumps(signed[0], indent=2).encode())
ts, ok = [], 0
for rep in range(3):
    t_rep = []
    ok = 0
    for i in range(N):
        r, c = cpu(lambda: verify_scorecard(signed[i], pub[i])); t_rep.append(c); ok += (r == f"robot-{i:04d}")
    ts.append(st.median(t_rep))
res["verify_own_key"] = {"ok": ok, "of": N, "per_call_cpu_s_median_of_rep_medians": st.median(ts), "rep_medians": ts}
# cross-identity: card i verified with key (i+1)%N -> must fail
if N > 1:
    fails = 0
    for i in range(N):
        try: verify_scorecard(signed[i], pub[(i + 1) % N])
        except SignatureError: fails += 1
    res["cross_key_verify"] = {"rejected": fails, "of": N}
# tamper: change a result value, keep signature -> pg signature check must fail
import copy
fails = 0
for i in range(N):
    t = copy.deepcopy(signed[i]); t["created_at"] = "2020-01-01T00:00:00Z"
    try: verify_scorecard(t, pub[i])
    except SignatureError: fails += 1
res["tamper_created_at_rejected"] = {"rejected": fails, "of": N}
# key_id is a self-asserted label: sign with key 1 but claim to be robot-0000
if N > 1:
    spoof = self_sign(card, priv[1], key_id="robot-0000", verify_url="https://example.invalid/fleet/robot-0000.pem")
    r0 = r1 = None
    try: verify_scorecard(spoof, pub[0]); r0 = "accepted"
    except SignatureError as e: r0 = "rejected: " + str(e)
    try: r1 = "accepted, key_id reported=" + verify_scorecard(spoof, pub[1])
    except SignatureError as e: r1 = "rejected: " + str(e)
    res["spoofed_key_id"] = {"verified_with_claimed_identity_key(robot-0000)": r0, "verified_with_actual_signer_key(robot-0001)": r1}
# CLI sample (first min(N,10) identities)
cli = []
for i in range(min(N, 10)):
    open(f"{wd}/r{i}.key", "wb").write(priv[i]); open(f"{wd}/r{i}.pub.pem", "wb").write(pub[i])
    rc, so, w, c = run_cli(PG, "sign", card_path, "--key", f"{wd}/r{i}.key", "--key-id", f"robot-{i:04d}", "--verify-url", f"https://example.invalid/fleet/robot-{i:04d}.pem", "--out", f"{wd}/r{i}.signed.json")
    vs = [run_cli(PG, "verify", f"{wd}/r{i}.signed.json", "--public-key", f"{wd}/r{i}.pub.pem") for _ in range(3)]
    cli.append({"i": i, "sign_rc": rc, "sign_wall_s": w, "sign_cpu_s": c, "verify_rc": [v[0] for v in vs], "verify_wall_s": [v[2] for v in vs], "verify_cpu_s": [v[3] for v in vs], "verify_out": vs[0][1][-90:]})
res["cli_sample"] = cli
rc, o, _, _ = run_cli(PG, "sign", card_path, "--key", f"{wd}/r0.key", "--key-id", "vexlari-robot-0", "--verify-url", "https://example.invalid/x.pem", "--out", f"{wd}/lookalike.json")
res["lookalike_key_id_refused"] = {"rc": rc, "out": o[:200]}
res["loadavg_end"] = loadavg(); json.dump(res, open(out, "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "cli_sample"}, indent=1))
