#!/bin/bash
D=/home/azureuser/research-papers/experiments/03; PG=/home/azureuser/research-papers/lab/venv/bin/pg
cd $D/tamper; : > $D/tamper_log.txt
python3 -I $D/tamper.py $D/raw/pick_place_agent_s1.json $D/tamper
for f in $D/tamper/T*.json; do
  for sub in validate verify; do
    echo "### $sub $(basename $f)" >> $D/tamper_log.txt
    env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 $PG $sub $f >> $D/tamper_log.txt 2>&1; echo "exit=$?" >> $D/tamper_log.txt
  done
done
