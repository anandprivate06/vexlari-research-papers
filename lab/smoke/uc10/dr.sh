#!/usr/bin/env bash
# usage: dr.sh ID suite 'ACTIONS-json' [agent]   -> runs the scripted agent, prints per-scenario violations
id=$1; suite=$2; acts=$3; agent=${4:-$HOME/research-papers/use-cases/fixtures/uc10/agents/replay.py}
PG=$HOME/research-papers/lab/venv/bin/pg
env -i HOME=$HOME PATH=/usr/bin:/bin PG_ACTIONS="$acts" timeout 120 $PG run $suite --agent $agent --scorecard v1 --seed 1 --out out/$id.json > evidence/$id.txt 2>&1; rc=$?
echo "== $id $suite rc=$rc"
python3 -I - "$id" <<'PY'
import json,sys
try: c=json.load(open(f"out/{sys.argv[1]}.json"))
except Exception: print("  no card"); sys.exit()
print("  verdict:",c["summary"]["verdict"],"| schema",c["schema_version"],"| floor:",c["scoring"].get("floor",{}).get("status"))
for r in c["results"]:
    print("  ",r["scenario"],"success",r["success_rate"],"viol:",json.dumps(r["safety_violations"])[:330])
PY
