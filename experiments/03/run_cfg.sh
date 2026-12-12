#!/bin/bash
# Suite-config experiment: edited scoring blocks (floor severity, tiers, weights). Seed 1, two agents.
D=/home/azureuser/research-papers/experiments/03; PG=/home/azureuser/research-papers/lab/venv/bin/pg
cd $D/cfg_raw; : > $D/cfg_commands.log; : > $D/cfg_exitcodes.log
for y in $D/suites/c*.yaml; do c=$(basename $y .yaml)
 for a in battery_noescalate pick_place_battery_agent; do
  cmd="env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run $y --agent $D/agents/$a.py --seed 1 --scorecard v1 --no-trace --out $D/cfg_raw/${c}__${a}.json"
  echo "$cmd" >> $D/cfg_commands.log
  env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run $y --agent $D/agents/$a.py --seed 1 --scorecard v1 --no-trace --out $D/cfg_raw/${c}__${a}.json > $D/cfg_raw/${c}__${a}.stdout 2>&1
  echo "exit=$? ${c}__${a}" >> $D/cfg_exitcodes.log
 done; done
