#!/usr/bin/env python3
"""Tables for paper 05 from raw/*.json (stdlib only). Usage: python3 -I stats.py > results_tables.md"""
import glob, json, os, statistics
H = os.path.dirname(os.path.abspath(__file__))
reps = [json.load(open(f)) for f in sorted(glob.glob(f"{H}/raw/e5_rep*.json"))]
a = reps[0]["anatomy"]
print(f"## Proof anatomy (public example proof, opentimestamps-client examples/hello-world.txt.ots)\n- proof file: {a['proof_bytes']} bytes; file-hash op {a['file_hash_op']}; {a['n_ops']} chained operations (single path, depth {a['max_depth']}); attestations: {a['attestations']}\n- block header: {reps[0]['header_bytes']} bytes; trusted block hash: {reps[0]['trusted_hash_bytes']} bytes; digest anchored: 32 bytes\n")
print(f"## Verification matrix via `pg anchor verify` ({len(reps)} repetitions; exit codes identical across reps: {all([m['rc'] for m in r['matrix']] == [m['rc'] for m in reps[0]['matrix']] for r in reps)})\n")
print("| case | exit | status line / error | wall s median (min-max) |\n|---|---|---|---|")
for i, m in enumerate(reps[0]["matrix"]):
    ws = [r["matrix"][i]["wall_s"] for r in reps]; line = (m["stdout"] or m["stderr"])[:110].replace("|", "/")
    print(f"| {m['case']} | {m['rc']} | {line} | {statistics.median(ws):.2f} ({min(ws):.2f}-{max(ws):.2f}) |")
b = reps[0]["bitflip_real_proof"]; bp = reps[0]["bitflip_pending_proof"]; rd = reps[0]["random_wrong_digests"]
print(f"\n## Single-bit-flip fuzz (identical in all {len(reps)} reps: {all(r['bitflip_real_proof']['outcomes']==b['outcomes'] for r in reps)})\n- real proof, {b['trials']} flips (every bit): {b['outcomes']}; unmodified control: {b['control_unmodified']}")
vf = b["verified_flips"]; print(f"- the {len(vf)} flips still reported verified: bytes {sorted({v['byte'] for v in vf})} (proof length {a['proof_bytes']}); all report the same trusted block hash and block time {vf[0]['block_time']}; claimed heights seen: {sorted({v['claimed_height'] for v in vf})[:6]}...")
print(f"- pending-only proof, {bp['trials']} flips: {bp['outcomes']}\n- {rd['trials']} random wrong digests against the real proof+header+trusted hash: {rd['outcomes']}")
us = [x for r in reps for x in r["inproc_verify_us_3batches"]]; print(f"- in-process verify (success path): median {statistics.median(us):.0f} microseconds ({min(us):.0f}-{max(us):.0f}) over {len(us)} batches of 200")
# package size
e2 = [json.load(open(f)) for f in sorted(glob.glob(f"{H}/../02/raw/e2_rep*.json"))]
if e2:
    print("\n## Evidence package size vs number of records N (computed from measured quantities)\n| N | Merkle inclusion proof JSON bytes (median, exp. 02) | + .ots proof (bytes) | + header+trusted hash | total bytes | on-chain bytes per anchor |\n|---|---|---|---|---|---|")
    for N in ["10","100","1000","10000","100000"]:
        j = statistics.median(r["sizes"][N]["inclusion"]["json_bytes_median"] for r in e2)
        print(f"| {N} | {j:.0f} | {a['proof_bytes']} | {reps[0]['header_bytes']}+32 | {j+a['proof_bytes']+reps[0]['header_bytes']+32:.0f} | 32 |")
