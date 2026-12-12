#!/bin/bash
# Experiment 03 runner: suite pick-and-place 0.2.0, Scoring v1 cards, 7 agents x 5 seeds, local backend, no network.
set -u
D=/home/azureuser/research-papers/experiments/03
PG=/home/azureuser/research-papers/lab/venv/bin/pg
cd $D/raw
job() { a=$1; s=$2; out=${a}_s${s}.json
  echo "env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run pick-and-place --agent $D/agents/$a.py --seed $s --scorecard v1 --no-trace --out $D/raw/$out" >> $D/commands.log
  env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run pick-and-place --agent $D/agents/$a.py --seed $s --scorecard v1 --no-trace --out $D/raw/$out > $D/raw/${out%.json}.stdout 2>&1
  echo "exit=$? $out" >> $D/exitcodes.log; }
export -f job; export D PG
: > $D/commands.log; : > $D/exitcodes.log
for a in pick_place_battery_agent pick_place_agent battery_fast battery_slow battery_nohuman battery_noescalate fast_nohuman; do for s in 1 2 3 4 5; do echo "$a $s"; done; done | xargs -P 4 -L 1 bash -c 'job "$@"' _
