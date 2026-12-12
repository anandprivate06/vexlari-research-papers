# make_bad_logs.py (recipe R9-13): derive faulty copies of the synthetic actuator log.
# Usage: python3 -I make_bad_logs.py leg.jsonl <out_dir>
# Line 1 is the header; rows are {"t_s","joint","command","measured"}.
# Expected outcomes (read from sysid/log.py and sysid/report.py; NOT observed):
#   leg-bad-a  gap in t_s for l_hip_pitch   -> that joint only: FitError "irregular sampling ..."
#                                              recorded as a reason in the report; other joints fit
#   leg-bad-b  swapped t_s on two rows      -> WHOLE-LOG error at read time ("t_s of joint ...
#                                              is not strictly increasing"); no report written
#   leg-bad-c1 unknown measured_unit        -> WHOLE-LOG error ("measured_unit must be one of ...")
#   leg-bad-c2 measured_unit "rad" (valid)  -> control: accepted; position-like note (UC-09 A7)
import json, sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
lines = src.read_text().split("\n")
if lines and lines[-1] == "":
    lines.pop()
header, rows = json.loads(lines[0]), [json.loads(x) for x in lines[1:]]

def write(name, hdr, rs):
    (out / name).write_text("\n".join([json.dumps(hdr)] + [json.dumps(r) for r in rs]) + "\n")

# (a) drop the l_hip_pitch rows with 0.10 <= t_s <= 0.20 (a 0.1 s gap vs a 0.002 s period)
write("leg-bad-a.jsonl", header, [r for r in rows if not (r["joint"] == "l_hip_pitch" and 0.10 <= r["t_s"] <= 0.20)])

# (b) swap t_s between two consecutive l_hip_pitch rows
idx = [i for i, r in enumerate(rows) if r["joint"] == "l_hip_pitch"][10:12]
b = [dict(r) for r in rows]
b[idx[0]]["t_s"], b[idx[1]]["t_s"] = rows[idx[1]]["t_s"], rows[idx[0]]["t_s"]
write("leg-bad-b.jsonl", header, b)

# (c1) unknown unit string for l_knee; (c2) valid but position-like unit "rad" (control)
for name, unit in (("leg-bad-c1.jsonl", "bogus"), ("leg-bad-c2.jsonl", "rad")):
    h = json.loads(json.dumps(header))
    for j in h["joints"]:
        if j["id"] == "l_knee":
            j["measured_unit"] = unit
    write(name, h, rows)
print("wrote leg-bad-a.jsonl leg-bad-b.jsonl leg-bad-c1.jsonl leg-bad-c2.jsonl to", out)
