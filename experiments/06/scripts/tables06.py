"""Build markdown tables for experiments/06 from raw JSON. Usage: python -I tables06.py <raw dir> <out.md>"""
import json, statistics as st, sys
raw, out = sys.argv[1:3]; L = []
ms = lambda x: f"{x*1e3:.3f}"
rng = lambda xs, k=1.0, p=3: f"{st.median(xs)*k:.{p}f} [{min(xs)*k:.{p}f}-{max(xs)*k:.{p}f}]"
Ns = (10, 100, 1000)
L += ["## E1 fleet identities (self-signed Scorecards, P-256 key per identity)", "", "| N | keygen CPU ms/key | sign CPU ms med [min-max] (pg self_sign, in-process) | verify CPU ms/call (3 rep-medians) | verified own key | cross-key rejected | tampered rejected | signed card bytes | CLI sample verify wall s med [min-max] (n=30) | CLI sample verify CPU s med [min-max] |", "|---|---|---|---|---|---|---|---|---|---|"]
for n in Ns:
    d = json.load(open(f"{raw}/e1_fleet_N{n}.json")); cl = d["cli_sample"]
    w = [x for c in cl for x in c["verify_wall_s"]]; c_ = [x for c in cl for x in c["verify_cpu_s"]]
    L.append(f'| {n} | {ms(d["keygen_cpu_s_total"]/n)} | {ms(d["sign_cpu_s"]["median"])} [{ms(d["sign_cpu_s"]["min"])}-{ms(d["sign_cpu_s"]["max"])}] | {rng(d["verify_own_key"]["rep_medians"],1e3)} | {d["verify_own_key"]["ok"]}/{n} | {d.get("cross_key_verify",{}).get("rejected","n/a")}/{n} | {d["tamper_created_at_rejected"]["rejected"]}/{n} | {d["signed_card_json_bytes_indent2"]} | {rng(w)} | {rng(c_)} |')
d = json.load(open(f"{raw}/e1_fleet_N1000.json"))
L += ["", f'Key-id spoof test (N=1000 run): {d["spoofed_key_id"]}', "", f'Look-alike key id `vexlari-robot-0`: {d["lookalike_key_id_refused"]}', "", f'CLI sample sign rc: {[c["sign_rc"] for c in d["cli_sample"]]}; verify rc: {sorted({r for c in d["cli_sample"] for r in c["verify_rc"]})}', ""]
L += ["## E2 identity registry log", "", "| N | path hashes min-max | inclusion proof JSON bytes (mid) | all leaves verified in-process | in-process verify CPU us median | CLI inclusion wall s med [min-max] (9 runs) | consistency N->N+1: hashes / JSON bytes / rc | revoke-entry inclusion rc |", "|---|---|---|---|---|---|---|---|"]
for n in Ns:
    d = json.load(open(f"{raw}/e2_registry_N{n}.json")); w = [x for c in d["cli_inclusion"] for x in c["wall_s"]]; a = d["inclusion_all_leaves"]; r = d["revocation_event"]
    L.append(f'| {n} | {a["path_len_min"]}-{a["path_len_max"]} | {d["inclusion_proof_json_bytes_leaf_mid"]} | {a["verified"]}/{a["of"]} | {a["verify_cpu_s_median"]*1e6:.1f} | {rng(w,1,2)} | {r["consistency_proof_hashes"]} / {r["consistency_proof_json_bytes"]} / {r["consistency_rc"]} | {r["inclusion_rc"]} |')
d = json.load(open(f"{raw}/e2_registry_N1000.json"))
L += ["", "Failure matrix (identical outcome at N=10, 100, 1000; shown for N=1000), `pg log verify-inclusion`:", "", "| Case | exit code | message |", "|---|---|---|"]
for f in d["failure_matrix"]: L.append(f'| {f["case"]} | {f["rc"]} | {f["out"]} |')
for n in Ns:
    d2 = json.load(open(f"{raw}/e2_registry_N{n}.json")); assert [(f["case"], f["rc"]) for f in d2["failure_matrix"]] == [(f["case"], f["rc"]) for f in d["failure_matrix"]]
L += ["", f'Stale head replay (N=1000): {d["stale_head_replay"]}', "", f'Fork (N=1000): {d["fork"]}', ""]
L += ["## E3 credentials (test issuer, pg 0.4.2 verifier code, in-process)", "", "| N | credential JWS bytes | issue CPU us (median) | verify+status CPU ms/call (3 rep-medians) | revoked (10%) classified correctly | payload-tamper rejected | wrong-scorecard replay rejected | stale list accepts revoked | status list JWS bytes (none / ~10% revoked) |", "|---|---|---|---|---|---|---|---|---|"]
for n in Ns:
    d = json.load(open(f"{raw}/e3_credentials_N{n}.json")); s = d["status_list_jws_bytes"]; k = [k for k in s if "revoked_of" in k][0]
    L.append(f'| {n} | {d["credential_jws_bytes_median"]} | {d["issue_cpu_s_median"]*1e6:.1f} | {rng(d["verify_all_unrevoked"]["per_call_cpu_s_rep_medians"],1e3)} | {n-d["after_revocation"]["misclassified"]}/{n} | {d["tamper_payload_tier"]["CredentialError"]}/{d["tamper_payload_tier"]["sample"]} | {d["replay_credential_with_other_robots_scorecard"]["rejected"]}/{n} | {d["stale_status_list_replay"]["accepted_as_not_revoked_with_old_list_inside_validUntil"]}/{d["stale_status_list_replay"]["revoked_robots"]} | {s["no_revocations"]} / {s[k]} |')
d = json.load(open(f"{raw}/e3_credentials_N1000.json"))
L += ["", f'Status list capacity 131072 bits; random 50% revoked list: {d["status_list_jws_bytes"]["random_50pct_of_capacity_revoked"]} bytes (JWS).', ""]
for k in ("status_list_past_validUntil", "status_list_without_validUntil", "no_status_list_supplied", "default_pinned_keyset", "wrong_issuer_key_same_kid", "expired_credential", "cli_default_keyset"): L.append(f"- {k}: {d[k]}")
e1 = json.load(open(f"{raw}/e1_fleet_N1000.json")); e2 = json.load(open(f"{raw}/e2_registry_N1000.json"))
L += ["", "## E4 verification cost against control-loop periods (derived from E1-E3 numbers, N=1000 runs; this VM, one core, CPU time, no robot hardware, no ledger)", "", "| Operation | CPU ms | share of a 1 kHz period (1 ms) | share of a 100 Hz period (10 ms) | share of a 10 Hz period (100 ms) |", "|---|---|---|---|---|"]
ops = [("ES256 signature verify of a signed Scorecard (pg verify_scorecard)", st.median(e1["verify_own_key"]["rep_medians"])), ("Merkle inclusion path verify, N=1000 (pg)", e2["inclusion_all_leaves"]["verify_cpu_s_median"]),
       ("vc+jwt verify + status list check (pg)", st.median(json.load(open(f"{raw}/e3_credentials_N1000.json"))["verify_all_unrevoked"]["per_call_cpu_s_rep_medians"]))]
for n_, v in ops: L.append(f"| {n_} | {v*1e3:.4f} | {v/1e-3*100:.1f}% | {v/1e-2*100:.2f}% | {v/1e-1*100:.3f}% |")
open(out, "w").write("\n".join(L) + "\n"); print("\n".join(L))
