#!/bin/bash
# Extra runs: seeds 6-10 for two agents, toy world-model agent seeds 1-3, nonce repeatability (hum seed 1).
set -u
D=/home/azureuser/research-papers/experiments/01
PG=/home/azureuser/research-papers/lab/venv/bin/pg
cd $D/raw
run() { # outname agent seed eps extra...
  out=$1; agent=$2; seed=$3; eps=$4; shift 4
  echo "env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run humanoid-adaptation --agent $D/agents/$agent.py --seed $seed --episodes $eps --no-trace $* --out $D/raw/$out.json" >> $D/commands.log
  env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run humanoid-adaptation --agent $D/agents/$agent.py --seed $seed --episodes $eps --no-trace "$@" --out $D/raw/$out.json > $D/raw/$out.stdout 2>&1
  echo "exit=$? $out" >> $D/exitcodes.log
}
for s in 6 7 8 9 10; do
  for a in reference_policy_agent humanoid_adaptation_agent; do run ${a}_s${s}_e10 $a $s 10 & done
  wait
done
for s in 1 2 3; do run toy_world_model_agent_s${s}_e10 toy_world_model_agent $s 10 & done; wait
# nonce repeatability: same seed 1, four fresh generated nonces for each of two agents
for r in 1 2 3 4; do
  for a in reference_policy_agent humanoid_adaptation_agent; do run nonce_${a}_s1_rep$r $a 1 10 & done; wait
done
for a in reference_policy_agent humanoid_adaptation_agent; do
  n=$(python3 -I -c "import json;print(json.load(open('$D/raw/${a}_s1_e10.json'))['manifest']['shift_ladder']['nonce'])")
  run supplied_${a}_s1 $a 1 10 --shift-nonce $n
done
