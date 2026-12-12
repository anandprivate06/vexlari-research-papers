# fix_tol.py (recipe R9-5): change every `tolerance` value in <scene-dir>/scene.json to 0.05,
# so the built scene no longer matches its hashed task (T9-05 expects a refusal / hash mismatch).
# Usage: python3 -I fix_tol.py run/scene        (the scene directory written by `pg realtosim run`)
import json, sys
from pathlib import Path

path = Path(sys.argv[1]) / "scene.json"
doc = json.loads(path.read_text())
hits = 0

def walk(o):
    global hits
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "tolerance":
                o[k] = 0.05; hits += 1
            else:
                walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)

walk(doc)
if not hits:
    raise SystemExit(f"no 'tolerance' key found in {path}: list the file and edit the task by hand [VERIFY]")
path.write_text(json.dumps(doc, indent=2) + "\n")
print(f"edited {hits} tolerance value(s) in {path}")
