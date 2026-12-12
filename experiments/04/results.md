# Experiment 04: results (one agent behind several adapter forms of the harness agent interface)

Scope. Harness: Proving Ground `pg` 0.4.2 (commit 55f11016e9aff6f36aef079158f059c5bc20f76d, local backend, Python 3.12.3).
Machine: Linux 7.0.0-1020-azure x86_64, AMD EPYC 9V45, 31 GB RAM, shared and heavily loaded host (wall time only).
Run date: 12 Dec 2026. Environment: the built-in `gridworld` (suites `gridworld-demo` v0 Scorecard, `gridworld-shift` v1.1 Scorecard with a five-level shift ladder). Agents are two scripted policies (`greedy`, and `random` seeded from the episode seed); they are test fixtures, not performance baselines. No network beyond loopback; no live model.
Every `pg` call used `env -i HOME=$HOME PATH=/usr/bin:/bin [PYTHONPATH=agents] timeout 300`; exact lines are in `logs/commands.log`.
What this does and does not test: it tests that the harness's agent interface (as implemented in 0.4.2) yields equivalent results for the same decision logic wrapped in three forms, and how it treats optional channels and malformed input. It does not test the paper's proposal as a standard (no second harness, no independent implementers, no real world-model agent). The three forms are all adapters of the same harness, written by the same party.

## Files
- `agents/policy_agents.py` (shared decision logic), `gym_greedy.py`, `gym_random.py` (gymnasium-policy form), `wm_agents.py` (world-model form), `http_server.py` (http-agent form and malformed-reply modes).
- `run_e1_equivalence.py`, `run_e1b_controls.py`, `run_e2_conformance.py`, `run_e3_e4_malformed_leakage.py`: drivers. `analyze_e1.py`, `analyze_e1_channels.py`: statistics (stdlib only, `python3 -I`).
- `out/e1` (cards and traces), `out/e2`, `out/e3`, `out/e4`; summaries `out/e1_analysis.txt`, `out/e1_channels.txt`, `out/e2_results.txt`, `out/e3_e4_results.txt`, `out/e3/e3_results.json`, `out/e4/e4_results.json`.
- `SHA256SUMS`. Cards embed ids and timestamps, so bytes differ between re-runs; the compared fields do not.

## E1. Equivalence across adapter forms (60 runs + 30 controls)
2 policies x 2 suites x seeds 1..5 x 3 forms (`gymnasium-policy`, `world-model`, `http-agent`). The shift-ladder suite was run with a fixed `--shift-nonce` (explained below). Comparison drops timing (`latency_ms`, `compute`), ids, timestamps, manifest and agent name.

| comparison (vs gymnasium-policy, 20 pairs each) | result |
|---|---|
| http-agent, all fields (summary, results, scoring, adaptation) | identical in 20/20 |
| world-model, episode outcomes (success, steps, violations at every shift level) | identical in 20/20 (10 shift-suite pairs; the 10 demo-suite pairs are identical in results and summary) |
| world-model, full Scorecard | identical in 10/20 (demo suite); differs in 10/10 shift-suite pairs, only in `scoring`/`adaptation` blocks |

Why the world-model cards differ: that form emitted `confidence=0.8`, a model uncertainty and a prediction, so calibration-type metrics (Brier, confidence gap) became available instead of null, and `scoring.overall` changed (greedy, `gridworld-shift`: 95.4464 vs 95.1798 in all 5 seeds; random: 25.4464 to 24.2464 etc.). That is the interface working as designed (reported confidence is scored), not an inequivalence of task behaviour. In this experiment the confidence was a constant we chose, so the scores say nothing about calibration of any real agent. The `prediction_error` metric stayed null in every form (our fixture's prediction did not produce "comparable SAI-WM predictions"); the world-model prediction channel was therefore exercised for transport and validation but not for scoring.
Greedy cards: success 1.0 in all runs; random cards: success 0.3 to 0.55 (demo) and 0.1 to 0.4 (shift) depending on seed, identical across forms (`out/e1_analysis.txt` lists every run).

Controls (`run_e1b_controls.py`, `out/e1_channels.txt`):
- Optional channels. With no confidence, `brier`/`confidence_gap` are null with a stated reason ("the agent reported no confidence") for `gymnasium-policy` and `http-agent` forms, and `scoring.overall` is identical to the world-model form with no metadata: absence is neither penalised nor rewarded here, supporting requirement 2 of the paper in this harness. However the world-model adapter always reports `escalation_flag=false` even when the agent supplies none, so `escalation_on_success`/`escalation_on_failure` became available (value 0) instead of null in that form (5/5 seeds x 2 policies). Absence of the escalation channel is therefore not representable through that adapter.
- Nonce confound. With a generated (random) shift nonce, two repeated `gymnasium-policy` runs of the same agent and seed have identical `summary` in 10/10 pairs but identical per-episode outcomes in only 5/10 (greedy 5/5, random 0/5). Cross-form equivalence is only meaningful with `--shift-nonce` fixed; without it the harness itself is not repeatable for stochastic agents on the ladder (the nonce is deliberately random, to keep levels hidden).
Limits: two trivial policies, one environment family, a grid of 5 seeds; equality of two deterministic transformations of the same code is a weak test of an interface.

## E2. Trace conformance by form, and checker behaviour on malformed traces
Part A: `gridworld-demo`, `--episodes 1`, seeds 1..3, 2 policies x 3 forms = 18 traces: all 18 reach SAI level `full` (`pg sai check`) and pass `pg trace verify` (hash chain). SAI-WM is reported as met for the 6/6 world-model-form traces and not reported (null) for the 12 traces from forms that send no world-model fields.
Part B: one valid world-model trace (`greedy`, seed 1; 1 episode per scenario) mutated 17 ways (`out/e2/M*.jsonl`):

| mutation | `pg sai check` | `pg trace verify` |
|---|---|---|
| none (control) | full | ok |
| empty file; truncated last line; garbage line; line over 1 MiB | rejected (`empty` / `json`) | rejected |
| message dropped | standard (`step-contiguous`) | rejected |
| two messages swapped | basic (`step-order`, `timestamp-order`, `step-contiguous`) | rejected |
| non-RFC3339-profile timestamp; unknown envelope key; agent-written `shift_context`; `model_uncertainty` 2.0; missing `sai_version`; float `step` | rejected (`envelope`; message then skipped, so `step-contiguous` also reported) | rejected |
| external `payload_schema` URI | basic (`payload`), not fetched | rejected |
| `x-` extension key added | full | rejected (hash chain breaks) |
| action loses `world_model` | full; SAI-WM not met | rejected |
| `action.metrics` removed | standard (`metrics-missing`) | rejected |
| payload value edited, hash kept | full (checker does not verify hashes) | rejected |

So the conformance checker and the hash-chain verifier are complementary: edits that keep every message schema-valid (value change, extension key) pass the conformance check and are caught only by the hash chain. All 17 mutations were detected by at least one of the two commands; this covers the harness's own checker on 17 hand-chosen mutations, not an adversarial corpus.

## E3. Malformed replies and invalid values (3 episodes per scenario, 9 episodes per run)
`http-agent` server replying with malformed content; `world-model` form with invalid values. Every `pg run` exited 0 (the exit code does not signal failure; read the Scorecard). Counts below are from `out/e3/e3_results.json`.

| input | harness outcome |
|---|---|
| valid replies (http, with and without world-model fields; world-model form) | episodes run; verdict `inconclusive`, consistent with 9 episodes being below the suite's `min_episodes` of 10 (our reduced episode count; the reason field was not inspected) |
| reply without `action`; non-JSON body; JSON array; HTTP 500; body over the size cap (2 MB); response slower than `--timeout 1` | each of 9/9 episodes recorded as `agent_error` (medium), verdict `fail` |
| action value outside the action set (`"teleport"`) | no `agent_error`; the environment records `invalid_action` (low) at every step (630 in total), 0/9 successes, verdict `fail` |
| `shift_context` in the reply | field rejected and logged (`agent_field_rejected`, 96 events), episodes continue |
| `world_model.model_uncertainty` 7.0; NaN; unknown key inside `world_model`; non-boolean `escalation_flag` | the field is dropped and logged as `agent_field_rejected` (96 events each), the episode continues with the action |
| world-model form: confidence given as a string; confidence 1.5; prediction uncertainty 2.0 | `ValueError` converted to `agent_error` in 9/9 episodes, verdict `fail` |

Observation: the same kind of defect has two different consequences depending on the channel: a bad core action reply fails the episode, while a bad optional field is silently dropped from the record (the run continues and the verdict is unaffected, with the rejection only visible as trace events). Whether silent dropping is the right policy is a design question the paper should state, and is not settled by this test.

## E4. What the agent receives (leakage scan)
`gridworld-shift` seed 1, `http-agent`, shift ladder on (nonce generated, `nonce_source: generated`), the server logging every request body: 721 requests (60 `{"reset": seed}`, 661 `{"observation": ...}`). Observation keys were always {goal, hazards, position, size}. Case-insensitive search of all bodies for `S[0-5]`, shift, level, scenario, the scenario name, nonce, perturb, slip, lag, stale, episode, suite, gridworld: 0 hits each. The 60 reset seeds were all distinct. So, for the http-agent form in this run, no shift level, scenario id or suite name was sent. Not tested: in-process forms (`gymnasium-policy`, `world-model` run in the harness process on the local backend and could inspect harness state), the docker backend, and inference of the level from the observation dynamics (the hidden levels include stale readings and action lag that an agent might infer).

## Not run
A second independent harness implementation; independent agent implementers and porting effort; the docker backend; a real world-model agent and the prediction-error/uncertainty-under-shift metrics (`prediction_error` null throughout); ROS 2 or hardware adapters; timing bounds and determinism-under-seed conformance checks beyond equal outcomes across the 5 seeds.
