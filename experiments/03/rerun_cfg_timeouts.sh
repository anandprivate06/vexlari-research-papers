#!/bin/bash
# Re-run the cfg runs that hit the 300 s timeout under heavy shared-machine load (see cfg_exitcodes.log; exit=124).
D=/home/azureuser/research-papers/experiments/03; PG=/home/azureuser/research-papers/lab/venv/bin/pg
cd $D/cfg_raw; : > $D/cfg_rerun_exitcodes.log
for x in "c1_medium_tighten pick_place_battery_agent" "c2_critical_loosen pick_place_battery_agent" "c3_none battery_noescalate" "c3_none pick_place_battery_agent" "c5_unknown_key_floor_off pick_place_battery_agent"; do
 set -- $x; c=$1; a=$2
 echo "env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run $D/suites/$c.yaml --agent $D/agents/$a.py --seed 1 --scorecard v1 --no-trace --out $D/cfg_raw/${c}__${a}.json" >> $D/cfg_commands.log
 env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run $D/suites/$c.yaml --agent $D/agents/$a.py --seed 1 --scorecard v1 --no-trace --out $D/cfg_raw/${c}__${a}.json > $D/cfg_raw/${c}__${a}.stdout 2>&1
 echo "exit=$? ${c}__${a}" >> $D/cfg_rerun_exitcodes.log
done
