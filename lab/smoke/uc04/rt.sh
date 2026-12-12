#!/usr/bin/env bash
# usage: rt.sh ID 'fake-json-overrides' [extra pg args...]   (removes latch first, as the operator would)
id=$1; fake=$2; shift 2
PG=$HOME/research-papers/lab/venv/bin/pg
rm -f latch/pg_hardware_latch
python3 -I gen_suite.py suite-$id.yaml "$fake"
rm -f out/dry-$id.json out/dry-$id.trace.jsonl
env -i HOME=$HOME PATH=/usr/bin:/bin timeout 120 $PG run suite-$id.yaml --agent agent.py --embodiment robot.json --shift-hardware --scorecard v1 --seed 1 --out out/dry-$id.json "$@" > evidence/$id.txt 2>&1
rc=$?
{ echo "--- exit=$rc"; echo "--- card: $( [ -f out/dry-$id.json ] && echo yes || echo NO ) trace: $( [ -f out/dry-$id.trace.jsonl ] && echo yes || echo NO )"; echo "--- latch: $(cat latch/pg_hardware_latch 2>/dev/null || echo none)"; } >> evidence/$id.txt
echo "== $id exit=$rc card=$( [ -f out/dry-$id.json ] && echo yes || echo NO ) latch=$(cat latch/pg_hardware_latch 2>/dev/null || echo none)"; head -c 600 evidence/$id.txt | head -8
