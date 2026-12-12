#!/usr/bin/env bash
# E1 driver: 3 seeds x (baseline + 11 mutation classes), 4 parallel jobs, each under `timeout 300`.
cd "$(dirname "$0")"; H=/home/azureuser/research-papers
for s in 1 2 3; do for c in C0 C1 C3 C4 C5 C6 C7 C8 C9 C10 C11 C12; do echo "$s $c"; done; done | \
 xargs -P 3 -L1 bash -c 'env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 '$H'/lab/venv/bin/python -I e1_tamper.py $0 $1 > raw/e1_seed$0_$1.jsonl 2> raw/e1_seed$0_$1.err; echo "seed=$0 class=$1 rc=$?"' | tee raw/e1_driver.log
