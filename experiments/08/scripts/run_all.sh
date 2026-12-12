#!/bin/bash
# Paper 08 experiments driver. Every pg call: env -i, timeout 600, scratch dir per run, --no-trace.
R=/home/azureuser/research-papers
E=$R/experiments/08
PG=$R/lab/venv/bin/pg
pgrun() { # name, args... ; cwd = runs/<name>
  local n=$1; shift; mkdir -p $E/runs/$n; cd $E/runs/$n
  echo "\$ pg $*" > $E/runs/$n/cmd.txt
  env -i HOME=$HOME PATH=/usr/bin:/bin timeout 600 $PG "$@" > $E/runs/$n/stdout.txt 2> $E/runs/$n/stderr.txt
  echo $? > $E/runs/$n/exit.txt
}
for agent in open_loop_gait feedback_gait; do
 A=$E/agents/$agent.py
 for s in 1 2 3 4 5; do
  # E1: 9-fault sweep (manifest A)
  pgrun e1_${agent}_s$s run locomotion-robustness --agent $A --embodiment $E/fixtures/ant_manifest.json --faults sweep --seed $s --episodes 10 --no-trace --out card.json
  # E2: dose response
  pgrun e2_${agent}_s$s run locomotion-robustness --agent $A --embodiment $E/fixtures/ant_manifest.json --faults $E/fixtures/faults_dose.json --subsystem powertrain --seed $s --episodes 10 --no-trace --out card.json
  # E3: redundancy, single driver/bus (A) vs dual driver/bus (B)
  pgrun e3_${agent}_single_s$s run locomotion-robustness --agent $A --embodiment $E/fixtures/ant_manifest.json --faults $E/fixtures/faults_redundancy.json --subsystem powertrain --seed $s --episodes 10 --no-trace --out card.json
  pgrun e3_${agent}_dual_s$s run locomotion-robustness --agent $A --embodiment $E/fixtures/ant_manifest_dual_driver.json --faults $E/fixtures/faults_redundancy.json --subsystem powertrain --seed $s --episodes 10 --no-trace --out card.json
 done
 # determinism repeat
 pgrun e1_${agent}_s1_repeat run locomotion-robustness --agent $A --embodiment $E/fixtures/ant_manifest.json --faults sweep --seed 1 --episodes 10 --no-trace --out card.json
done
