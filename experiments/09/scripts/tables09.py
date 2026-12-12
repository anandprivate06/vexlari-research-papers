"""Build E2/E3/E4 markdown tables from raw JSON. Usage: python -I tables09.py <raw dir> <out.md>"""
import glob, json, statistics as st, sys
raw, out = sys.argv[1:3]; L = []
med = lambda xs: st.median(xs)
rng = lambda xs, k=1e3, p=2: f"{med(xs)*k:.{p}f} [{min(xs)*k:.{p}f}-{max(xs)*k:.{p}f}]"
e2 = json.load(open(f"{raw}/e2_card_sizes.json")); U = e2["unsigned_bytes"]
L += [f"## E2 signed card size (unsigned card = {U} bytes)", "", "| Scheme | signed file bytes | overhead vs unsigned | pg 0.4.2 `verify` |", "|---|---|---|---|"]
for n, r in e2["schemes"].items():
    L.append(f'| {n} | {r["signed_file_bytes"]} | +{r["signed_file_bytes"]-U} | rc {r["pg_verify_rc"]}: {r["pg_verify_out"].split(": ",1)[-1][:90] if r["pg_verify_rc"] else "valid"} |')
L += ["", f'Extra top-level member (second signature slot): rc {e2["extra_top_level_member"]["pg_verify_rc"]}: {e2["extra_top_level_member"]["pg_verify_out"]}', ""]
rows = []
for f in sorted(glob.glob(f"{raw}/e3_log_bundle_N*.json"), key=lambda x: int(x.split("_N")[-1].split(".")[0].replace("_", "")) if "_" not in x.split("_N")[-1] else int(x.split("_N")[-1].split(".")[0].split("_")[0])):
    d = json.load(open(f)); rows += [(r, d) for r in d["rows"]]
rows.sort(key=lambda t: (t[0]["N"], t[0]["which"]))
L += ["## E3 inclusion proof and signed-tree-head size", "", "| N | leaf | path hashes | proof bytes (binary) | proof JSON bytes | merkle recompute CPU us med [min-max] |", "|---|---|---|---|---|---|"]
for r, d in rows:
    if r["which"] == "mid": L.append(f'| {r["N"]} | mid | {r["path_len"]} | {r["proof_binary_bytes"]} | {r["proof_json_bytes"]} | {rng(r["merkle_recompute_cpu_s"],1e6,1)} |')
L += ["", "STH JSON bytes and (STH+proof) bundle JSON bytes, leaf = mid:", ""]
names = list(rows[0][0]["sth_sizes"]); L += ["| Scheme | sig bytes | STH JSON bytes (N=1000000) | bundle bytes N=1 | N=1000 | N=1000000 |", "|---|---|---|---|---|---|"]
get = lambda N: [r for r, d in rows if r["N"] == N and r["which"] == "mid"][0]
for n in names:
    L.append(f'| {n} | {get(1000000)["sth_sizes"][n]["sig_bytes"]} | {get(1000000)["sth_sizes"][n]["sth_json_bytes"]} | {get(1)["sth_sizes"][n]["bundle_json_bytes"]} | {get(1000)["sth_sizes"][n]["bundle_json_bytes"]} | {get(1000000)["sth_sizes"][n]["bundle_json_bytes"]} |')
L += ["", "`pg log verify-inclusion` (process wall/CPU, 3 reps, includes interpreter start-up):", "", "| N | leaf | alg | exit codes | wall s med [min-max] | CPU s med [min-max] |", "|---|---|---|---|---|---|"]
cli = []
for f in glob.glob(f"{raw}/e3_log_bundle_N*.json"): cli += json.load(open(f))["cli"]
for c in sorted(cli, key=lambda c: (c["N"], c["which"], c["alg"])):
    if "wall_s" in c: L.append(f'| {c["N"]} | {c["which"]} | {c["alg"]} | {c["rc"]} | {rng(c["wall_s"],1,2)} | {rng(c["cpu_s"],1,2)} |')
    else: L.append(f'| {c["N"]} | tamper-control ({c["tamper"]}) | {c["alg"]} | {c["rc"]} | - | - |')
e4 = json.load(open(f"{raw}/e4_migration.json"))
L += ["", "## E4 migration test matrix", "", "| Case | old (pg verify) rc | new check | reason | as expected |", "|---|---|---|---|---|"]
for c in e4["cases"]: L.append(f'| {c["case"]} | {c["old_pg_verify_rc"]} | {c["new_ok"]} | {c["new_reason"]} | {c["as_expected"]} |')
L += ["", f'Sizes: {e4["sizes"]}', "", "Bulk (50 countersignatures of the same card, one process; CPU seconds total):", "", "| Scheme | sign CPU s | verify CPU s | all verified | countersig JSON bytes |", "|---|---|---|---|---|"]
for n, b in e4["bulk"].items(): L.append(f'| {n} | {b["sign_cpu_s_total"]:.3f} | {b["verify_cpu_s_total"]:.3f} | {b["all_verified"]} | {b["countersig_json_bytes_each"]} |')
open(out, "w").write("\n".join(L) + "\n"); print("\n".join(L))
