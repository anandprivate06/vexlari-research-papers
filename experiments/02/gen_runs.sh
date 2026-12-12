#!/usr/bin/env bash
# Generates fresh Scorecards+traces with pg 0.4.2 (local backend) in work/runs, signs with a throwaway key.
set -euo pipefail
H=/home/azureuser/research-papers
PG=$H/lab/venv/bin/pg
AGENT=$H/lab/pg-src/examples/greedy_agent.py   # read before use; sha256 b2d10c87...
cd "$(dirname "$0")"; mkdir -p work/runs raw
E="env -i HOME=$HOME PATH=/usr/bin:/bin"
[ -f work/key.pem ] || openssl ecparam -name prime256v1 -genkey -noout -out work/key.pem
openssl ec -in work/key.pem -pubout -out work/pub.pem 2>/dev/null
for cfg in "1 5" "2 20" "3 60" "4 200"; do set -- $cfg
  s=$1; ep=$2
  $E timeout 300 $PG run gridworld-demo --agent $AGENT --scorecard v1 --seed $s --episodes $ep --out work/runs/r$s.json
  $E timeout 300 $PG sign work/runs/r$s.json --key work/key.pem --key-id exp02-1 --verify-url https://example.invalid/k.pem --out work/runs/r$s.signed.json
done
wc -l work/runs/*.jsonl
