# Experiments for paper 05 (token-free anchoring), index and results

Machine: Linux 7.0.0-1020-azure, 8 vCPU, Python 3.12.3. Harness: Proving Ground 0.4.2 (`lab/venv/bin/pg`), upstream commit 55f11016e9aff6f36aef079158f059c5bc20f76d. Date of runs: 2026-12-12. All commands run as `env -i HOME=$HOME PATH=/usr/bin:/bin timeout N ...`. Experiments 1 to 4 make no network calls (the verifier source contains no network imports; `pg anchor verify` is documented as never fetching; note: not enforced by a network namespace, which was not permitted on this machine). Experiment 5 is the only networked one.

Note on timing: the E1 run of paper 02 (3 CPU-bound processes) overlapped with the repetitions of `e5_anchor.py`, so wall-clock values are indicative only.

| ID | What | Script / command | Raw output | Repetitions |
|---|---|---|---|---|
| E5-0 | build fixtures (pending proof, forged header, copy of public example proof and block header) | `lab/venv/bin/python -I use-cases/fixtures/uc06/gen_ots.py lab/pg-src work/ots` (script read before running; reads only the repo's test fixtures) | `raw/gen_ots.out`, `work/ots/*` | 1 (deterministic) |
| E5-1..4 | proof anatomy; 10-case failure matrix via CLI; all-bit-flip fuzz of the real (5,504 flips) and pending (800 flips) proofs; 2,000 random wrong digests; in-process timing | `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 280 lab/venv/bin/python -I e5_anchor.py <rep> > raw/e5_rep<rep>.json` | `raw/e5_rep{1,2,3}.json` | 3 |
| E5-5 | network: explorer lookup of block 358391 (hash and header) and three submissions of random digests to a public calendar, plus upgrade checks | `env -i ... lab/venv/bin/python -I e5_network.py submit`, later `... recheck` | `raw/e5_network_log.jsonl` (every request), `raw/e5_explorer.json`, `raw/e5_calendar_submit.json`, `raw/e5_calendar_recheck_*.json`, `work/net/cal*.ots` | 1 session, 3 submissions |
| tables | statistics (stdlib only) | `python3 -I stats.py > results_tables.md` | `results_tables.md` | |

Sent over the network in E5-5, exactly: GET `https://blockstream.info/api/block-height/358391`; GET `https://blockstream.info/api/block/<that hash>/header`; three POSTs to `https://alice.btc.calendar.opentimestamps.org/digest` whose body is the 32-byte SHA-256 of 32 fresh random bytes (hex of each body in the log); GET `.../timestamp/<commitment hex>` for each. User-Agent `research-experiment/1.0`. Nothing about the user, machine or project was sent.

## Key results (see `results_tables.md` for all tables)
- Failure matrix: 1 of 10 cases VERIFIED (exit 0); 3 UNVERIFIED/PENDING (exit 3); 6 errors (exit 1). Identical across 3 reps.
- Bit flips of the real 688-byte proof: 5,482 rejected, 22 still verified. 21 of these are in the 3-byte block-height field (height claimed by the proof, not authenticated by the header), 1 at byte 603 (append to prepend at a step where operand equals the running value). Trusted block hash and block time reported were identical to the unmodified control in all 22.
- Pending proof, 800 flips: 611 rejected, 189 still pending.
- 2,000 random digests: 0 verified.
- Public explorer: block 358391 hash and header equal the fixture values.
- Calendar: 3 of 3 submissions accepted (HTTP 200, 0.6-1.2 s, proofs 237/272/237 bytes, one pending attestation each); upgrade requests 404 "Pending confirmation in Bitcoin blockchain" at submission and at about 9, 15 and 16 minutes later (12 requests, all 404).

## Not done
No self-run Bitcoin node; no confirmed fresh proof; no fees/latency over time; no second calendar; docker not used.

## Calendar rechecks
Submission 08:19 UTC; rechecks at 08:28, 08:34 and 08:35 UTC (3 commitments each): all HTTP 404 "Pending confirmation in Bitcoin blockchain". Files `raw/e5_calendar_recheck_*.json`. The proofs were therefore still pending when the session ended.
