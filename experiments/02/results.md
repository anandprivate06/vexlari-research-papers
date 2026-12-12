# Experiments for paper 02 (tamper-evident evaluation), index and results

Machine: Linux 7.0.0-1020-azure, 8 vCPU, Python 3.12.3; Proving Ground 0.4.2 (`lab/venv/bin/pg`, local backend), upstream commit 55f11016e9aff6f36aef079158f059c5bc20f76d. Runs on 2026-12-12. Every command was run as `env -i HOME=$HOME PATH=/usr/bin:/bin timeout N ...`; no network. Agent used: `lab/pg-src/examples/greedy_agent.py` (sha256 b2d10c87442e31451780e3f1525fad29c2d465dd78d7842929331377176173fb), read before running. Python scripts run with the pg venv interpreter and `-I`. Throwaway keys: `work/key.pem` is deleted after the runs (not included); public key `work/pub.pem` kept.

| ID | What | Command | Raw output | Reps |
|---|---|---|---|---|
| gen | four fresh runs (seeds 1-4; 5/20/60/200 episodes -> 355/1,392/4,168/13,950-line traces) + `pg sign` | `./gen_runs.sh` | `raw/gen_runs.out`, `work/runs/` | 1 (r1, r2 used in E1) |
| E1 | tamper-detection matrix, 11 classes x 50 trials x 2 traces, 7 verifier configurations | `./run_e1.sh` (calls `e1_tamper.py <seed> <class>` for seeds 1-3 and classes C0..C12, 3 jobs in parallel, each under `timeout 300`) | `raw/e1_seed<S>_<C>.jsonl` (one JSON object per trial), `raw/e1_driver.log`, `raw/e1_time.txt` | 3 seeds |
| E1x | cross-checks: reuse of H1/H2 for signed cards; real CLI on four cases | `e1_cli_crosscheck.py`; inline script recorded in `raw/e1_reuse_check.txt` | `raw/e1_cli_crosscheck.txt`, `raw/e1_reuse_check.txt` | 1 |
| E2-E4 | Merkle inclusion/consistency proofs: size, length, in-process verification time, tamper detection, rewritten history, 196 third-party vectors | `lab/venv/bin/python -I e2_merkle.py <rep> > raw/e2_rep<rep>.json` | `raw/e2_rep{1,2,3}.json` | 3 |
| E5 | CLI wall time for `pg log verify-*`; hash-chain verification time vs n (synthetic chain) | `lab/venv/bin/python -I e3_cli_chain.py <rep> > raw/e3_rep<rep>.json` | `raw/e3_rep{1,2,3}.json` | 3 |
| tables | statistics (stdlib; Clopper-Pearson) | `python3 -I stats.py > results_tables.md` | `results_tables.md` | |
| prior | earlier exploratory analysis of the saved corpus (not re-run; copied unchanged) | `prior_lab_analysis/paper02_analysis.py`, ~19 min, run once | `prior_lab_analysis/paper02_results.json` | 1 |

History of the runs (kept for transparency): the first launch of E1 (8-way parallel, 34 trials, three traces) and the first launches of E2/E5 ran concurrently, exceeded the 300 s limit and were aborted and discarded (no results used). E1 was then re-run with two traces; that complete run is kept in `raw/superseded_e1_run1/`. Its attacker model did not update `sai_level` in the rewritten card, which made C11 look 39/300 detected under H2 and H5b; the script was fixed (the attacker now sets the level the verifier will recompute) and E1 was re-run completely; only the re-run is reported. E2 and E5 were re-run sequentially on an otherwise idle machine after the contention problem was found.

## Results
See `results_tables.md` for all tables. Headline numbers: E1, 300 trials per class: chain alone (H0) misses truncation (C5, C6), recomputed forgery (C11) and substituted trace (C12) in 300/300 trials; the original Scorecard (H1) detects all of them 300/300; an attacker-rewritten unsigned card (H2) 0/300; signed card + issuer key (H3, H4, H5a) 300/300; card re-signed by the attacker and checked against the key the card names (H5b) 0/300. C10 (edit with only the edited line re-hashed): H0 298/300. E2: inclusion path length at most ceil(log2 N) (17 at N = 100,000), median JSON size 326 (N=10) to 1,218 bytes (N=100,000), in-process verification median 2.5 to 9.8 microseconds. E3/E4: 3,123 negative trials rejected, 454 honest controls accepted. Vectors: 98/98 inclusion, 97/98 consistency (one deliberate strictness). E5: CLI 0.2-0.3 s at all N; chain verification 0.001 s (10 lines) to 7.8 s (100,000 lines, 53 MB).

## Not done
Hosted log, witness against a live log, credentials, status lists, Bitcoin anchoring end to end (see experiments/05 for pending calendar proofs), docker backend, second machine, structured/adaptive attacker, external red team.
