#!/bin/bash
# E2 (dose-response), split into two specs per seed. History: first attempt with delay_steps=0 rejected by pg
# (must be integer >= 1); second attempt with all 10 doses in one spec exceeded the 600 s timeout (exit 124) under
# heavy machine load from other jobs. Evidence of both kept in evidence_failed_first_attempt/.
R=/home/azureuser/research-papers; E=$R/experiments/08; PG=$R/lab/venv/bin/pg
for agent in open_loop_gait feedback_gait; do for s in 1 2 3 4 5; do for k in latency derate; do
 n=e2_${agent}_${k}_s$s; mkdir -p $E/runs/$n; cd $E/runs/$n
 echo "\$ pg run locomotion-robustness --agent $E/agents/$agent.py --embodiment $E/fixtures/ant_manifest.json --faults $E/fixtures/faults_dose_$k.json --subsystem powertrain --seed $s --episodes 10 --no-trace --out card.json" > cmd.txt
 start=$(date +%s)
 env -i HOME=$HOME PATH=/usr/bin:/bin timeout 600 $PG run locomotion-robustness --agent $E/agents/$agent.py --embodiment $E/fixtures/ant_manifest.json --faults $E/fixtures/faults_dose_$k.json --subsystem powertrain --seed $s --episodes 10 --no-trace --out card.json > stdout.txt 2> stderr.txt; echo $? > exit.txt
 echo $(( $(date +%s) - start )) > wall_s.txt
done; done; done
