"""Turn raw timing lists into median/min/max tables. Usage: python -I stats.py "<glob of e1 json files>" <out.md>"""
import json, sys, statistics as st
import glob
files = sorted(glob.glob(sys.argv[1]))
d = json.load(open(files[0])); d["schemes"] = {}; d["loadavgs"] = []
for f_ in files:
    x = json.load(open(f_)); d["schemes"].update(x["schemes"]); d["loadavgs"].append((x["loadavg_start"], x["loadavg_end"]))
rows = ["| Scheme | pubkey B | sig B (min-max) | keygen CPU ms med [min-max] | sign CPU ms med [min-max] | verify CPU ms med [min-max] | verify wall ms med [min-max] |", "|---|---|---|---|---|---|---|"]
f = lambda xs: f"{st.median(xs)*1e3:.3f} [{min(xs)*1e3:.3f}-{max(xs)*1e3:.3f}]"
for n, r in d["schemes"].items():
    sg = r["sig_bytes_min"] if r["sig_bytes_min"] == r["sig_bytes_max"] else f'{r["sig_bytes_min"]}-{r["sig_bytes_max"]}'
    rows.append(f'| {n} | {r["pubkey_bytes"]} | {sg} | {f(r["keygen_cpu_s"])} | {f(r["sign_cpu_s"])} | {f(r["verify_cpu_s"])} | {f(r["verify_wall_s"])} |')
open(sys.argv[2], "w").write(f'Message bytes: {d["message_bytes"]}; reps per cell: {d["reps"]} (each rep = mean over a batch); loadavg start/end per file: {d["loadavgs"]}\n\n' + "\n".join(rows) + "\n")
print("\n".join(rows))
