#!/bin/bash
# Experiment 01 runner. Usage: ./run_all.sh  (no network; local backend; trusted fixture agents read before use)
set -u
D=/home/azureuser/research-papers/experiments/01
PG=/home/azureuser/research-papers/lab/venv/bin/pg
cd $D/raw
job() { # name agent seed episodes [nonce]
  name=$1; agent=$2; seed=$3; eps=$4; nonce=${5:-}
  extra=""; [ -n "$nonce" ] && extra="--shift-nonce $nonce"
  out=${name}_s${seed}_e${eps}${nonce:+_nonce}.json
  echo "env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run humanoid-adaptation --agent $D/agents/$agent.py --seed $seed --episodes $eps --no-trace $extra --out $D/raw/$out" >> $D/commands.log
  env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG run humanoid-adaptation --agent $D/agents/$agent.py --seed $seed --episodes $eps --no-trace $extra --out $D/raw/$out > $D/raw/${out%.json}.stdout 2>&1
  echo "exit=$? $out" >> $D/exitcodes.log
}
export -f job; export D PG
: > $D/commands.log; : > $D/exitcodes.log
{
for a in reference_policy_agent humanoid_adaptation_agent conf95 noconf escal_always forcefall; do
  for s in 1 2 3 4 5; do echo "$a $a $s 10"; done
done
# episode-count sweep for CI width
for a in reference_policy_agent humanoid_adaptation_agent; do
  for s in 1 2 3; do echo "$a $a $s 30"; done
done
} | xargs -P 4 -L 1 bash -c 'job "$@"' _
