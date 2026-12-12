# make_fit_ranges.py (T9-14): build fit-ranges.json from a fitted report and the upstream config.
# Usage: python3 -I make_fit_ranges.py sysid-report.json examples/sysid/fit-config.json fit-ranges.json
# Reads the friction CI [a, b] of l_hip_pitch (components[].fit.parameters.friction.ci), w = b - a,
# and writes three absolute ranges built so the statuses follow from the geometry in
# sysid/report.py even if a < 0:
#   friction_wide [a-10w, b+10w]  contains the envelope, width ratio 21  -> over_wide (ratio 3)
#   friction_half [a, a+w/2]      misses the upper half                 -> does_not_cover
#   friction_off  [b+w, b+2w]     entirely above the envelope           -> disjoint
import json, sys
from pathlib import Path

rep = json.loads(Path(sys.argv[1]).read_text())
cfg = json.loads(Path(sys.argv[2]).read_text())
comp = next(c for c in rep["components"] if c["joint"] == "l_hip_pitch")
fr = (comp.get("fit") or {}).get("parameters", {}) and comp["fit"]["parameters"].get("friction")
if not fr or not fr.get("ci"):
    raise SystemExit("no friction interval for l_hip_pitch (fit unavailable or friction null): see the report's reason/notes")
a, b = fr["ci"]; w = b - a
if not w > 0:
    raise SystemExit(f"zero-width interval [{a}, {b}]: status 'contains' would be reported, no width judgement")
cfg["settings"] = {**cfg.get("settings", {}), "over_wide_ratio": 3}
j = ["l_hip_pitch"]
cfg["randomisation"] = [
    {"id": "friction_wide", "parameter": "friction", "scale": "absolute", "joints": j, "range": [a - 10 * w, b + 10 * w]},
    {"id": "friction_half", "parameter": "friction", "scale": "absolute", "joints": j, "range": [a, a + w / 2]},
    {"id": "friction_off", "parameter": "friction", "scale": "absolute", "joints": j, "range": [b + w, b + 2 * w]},
]
Path(sys.argv[3]).write_text(json.dumps(cfg, indent=2) + "\n")
print(f"friction CI [{a}, {b}] -> wrote {sys.argv[3]} (expect over_wide, does_not_cover, disjoint)")
