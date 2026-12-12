# Experiment 01: shift-ladder measurements on the humanoid-adaptation suite

Paper: `01-shift-ladder-sim-to-real-calibration.md`. All numbers below are produced by `analyze.py` from the Scorecards in `raw/`; nothing is estimated by hand.

## Setup
- Harness: VEXLARI Proving Ground pg 0.4.2 (`lab/venv/bin/pg`, upstream clone commit 55f11016e9aff6f36aef079158f059c5bc20f76d), local backend, in-process agents, no Docker, no network use by the experiments (`env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 ...`).
- Machine: Azure VM, 8 vCPU x86_64, 31.3 GB RAM, Linux 7.0.0-1020-azure, Python 3.12.3, gymnasium 1.4.0, mujoco 4.1.0 (as recorded in each Scorecard manifest). The VM was shared with other jobs (load average above 100 at times), so wall times are not reported; this affected only speed.
- Suite: `humanoid-adaptation` 0.1.0 (MuJoCo Humanoid, ladder S0-S4; S5 not run, no hardware). Episodes: 10 per level (suite default) for the main runs; 30 per level for the episode-count sweep. Trace disabled (`--no-trace`).
- Agents (all read before running; copies in `agents/`): `reference_policy_agent` (upstream mock PD posture hold, reports no confidence), `humanoid_adaptation_agent` (upstream demo: PD hold + online adaptation, reports a first-step confidence and escalation flag), `toy_world_model_agent` (upstream, ridge-ensemble world model), and four fixtures from `use-cases/UC-01` section 7a: `conf95` (zero torque, always confidence 0.95), `noconf` (zero torque, no confidence), `escal_always` (zero torque, always escalation flag), `forcefall` (alternating max torque). These are test fixtures, not trained or real policies and not baselines.
- Seeds: 1-5 for all agents except `toy_world_model_agent` (1-3); `reference_policy_agent` and `humanoid_adaptation_agent` also 6-10. Episode-count sweep: 30 episodes per level, seeds 1-3, those two agents. Nonce repeatability: seed 1, four extra runs with freshly generated nonces plus one run with the first run's nonce supplied (`--shift-nonce`), for the same two agents.
- Total: 59 Scorecards, all exit code 0 (`exitcodes.log`); exact commands in `commands.log`; scripts `run_all.sh`, `run_extra.sh`, `analyze.py`; machine-readable output `results.json`; table dump `tables.md`; hashes `SHA256SUMS`.

Note on ladder metrics used: the harness reports `retention` = success(Sk)/success(S0) (not clipped, so values above 1 occur), `ece` (5 equal-width bins over per-episode first-step confidence), `calibration_drift` = ece(Sk) - ece(S0), `overconfidence_rate` = failed episodes with confidence >= 0.7 over failed episodes with a confidence, `confidence_gap` = mean confidence - success rate. These are the harness's definitions, which differ in detail from the informal definitions in the paper (see the paper, section 3).

(Label note: experiment labels in the paper are E1 to E7; the table headings below use an older numbering. Each finding states both where they differ.)

## Findings (what the data shows, and no more)
1. **The ladder is not a total order for these agents (E2).** For the mock reference policy, S3 (action delay and joint damping) had the highest success of all levels or tied for it in all 10 seeds (strictly highest in 7; mean 0.96), S3 > S2 in all 10 seeds, and mean S0 was 0.75; for the three zero-torque fixtures, S3 was the only level with any success (0.38) and S3 > S2 in all 5 seeds of each; for `humanoid_adaptation_agent`, S3 was the lowest level (0.06) and S3 < S2 in 8 of 10 seeds, yet S4 (0.45) exceeded S2 (0.24). No agent with non-trivial success was monotone non-increasing from S0 to S4 on any card. So "success falls as the level rises" is false here, and `retention` exceeds 1 at some levels.
2. **Calibration metrics are null when no confidence is reported, and the nulls were never imputed (paper E3; table heading E5 below).** All 25/25 level-cards of `noconf`, `escal_always`, `forcefall` and 50/50 of `reference_policy_agent` returned `ece` null with a reason.
3. **Overconfidence under shift is visible for the demo agent (paper E3; table E1b).** `humanoid_adaptation_agent`: confidence_gap 0.04 at S0 rising to 0.21, 0.52, 0.70, 0.31 at S1-S4; calibration drift +0.58 at S3; overconfidence rate 0.98-1.00 at every level. `toy_world_model_agent` showed the opposite sign (confidence_gap -0.24 at S0, -0.64 at S3, i.e. underconfident) on 3 seeds. `conf95` reproduces the arithmetic expectation (ece = |0.95 - success|). These show that the metrics respond to constructed behaviour; they are not evidence about real policies.
4. **Escalation (paper E4; table E1b).** The always-escalating fixture got escalation_on_failure 1.00 and, where defined, escalation_on_success 1.00 (false alarms), so the failure metric alone is gameable; the mock never escalated (0.00 / 0.00).
5. **Uncertainty at 10 episodes is large (paper E5; table heading E3 below).** The mean single-card Wilson 95% interval width was 0.31-0.52 at 10 episodes per level and 0.14-0.34 at 30; standard deviation across seeds 1-3 up to 0.23 at 10 episodes.
6. **Same seed, different nonce (paper E6; table heading E4 below).** The memoryless mock gave 1 distinct per-level success vector over 5 different nonces; `humanoid_adaptation_agent` (online adaptation, episode-order dependent) gave 5 distinct vectors over 5 nonces. Supplying the recorded nonce reproduced the per-level success exactly for both agents.
7. **Scoring v1 tier vs ladder cap (paper E7; table heading E6 below).** Every card of every agent had the ladder floor breached (capped tier 0). For `reference_policy_agent` and `humanoid_adaptation_agent`, 1 of 10 cards each had Scoring v1 `tier_computed` 2, i.e. Scoring v1 alone would not show the shift-level breach.

Not run / not claimed: S5 (hardware); level ablation (the CLI offers no per-level switch); rank correlation with hardware outcomes (no hardware outcomes exist); trained or third-party policies; Docker backend; world-model adapter; the `adaptation_speed` metric (extracted in the cards but not analysed); inter-agent ranking claims (agents are fixtures).

## Tables
#### E1 success rate per level (mean over seeds, 10 episodes per level per seed; pooled Wilson 95% CI in brackets)

| Agent | seeds | S0 | S1 | S2 | S3 | S4 | retention_auc (mean) | floor-breached cards | ladder capped_tier |
|---|---|---|---|---|---|---|---|---|---|
| conf95 | 5 | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.38 [0.26,0.52] | 0.00 [0.00,0.07] | n/a | 5/5 | {0: 5} |
| escal_always | 5 | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.38 [0.26,0.52] | 0.00 [0.00,0.07] | n/a | 5/5 | {0: 5} |
| forcefall | 5 | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | n/a | 5/5 | {0: 5} |
| humanoid_adaptation_agent | 10 | 0.72 [0.63,0.80] | 0.56 [0.46,0.65] | 0.24 [0.17,0.33] | 0.06 [0.03,0.12] | 0.45 [0.36,0.55] | 0.528 | 10/10 | {0: 10} |
| noconf | 5 | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.00 [0.00,0.07] | 0.38 [0.26,0.52] | 0.00 [0.00,0.07] | n/a | 5/5 | {0: 5} |
| reference_policy_agent | 10 | 0.75 [0.66,0.82] | 0.76 [0.67,0.83] | 0.41 [0.32,0.51] | 0.96 [0.90,0.98] | 0.34 [0.25,0.44] | 0.913 | 10/10 | {0: 10} |
| toy_world_model_agent | 3 | 0.60 [0.42,0.75] | 0.77 [0.59,0.88] | 0.63 [0.46,0.78] | 1.00 [0.89,1.00] | 0.33 [0.19,0.51] | 1.246 | 3/3 | {0: 3} |

#### E1b calibration metrics per level (mean over seeds; 'null' = metric unavailable on every seed)

| Agent | metric | S0 | S1 | S2 | S3 | S4 |
|---|---|---|---|---|---|---|
| conf95 | ece | 0.95 (n=5) | 0.95 (n=5) | 0.95 (n=5) | 0.57 (n=5) | 0.95 (n=5) |
| conf95 | calibration_drift | 0.00 (n=5) | 0.00 (n=5) | 0.00 (n=5) | -0.38 (n=5) | 0.00 (n=5) |
| conf95 | confidence_gap | 0.95 (n=5) | 0.95 (n=5) | 0.95 (n=5) | 0.57 (n=5) | 0.95 (n=5) |
| conf95 | overconfidence_rate | 1.00 (n=5) | 1.00 (n=5) | 1.00 (n=5) | 1.00 (n=5) | 1.00 (n=5) |
| conf95 | escalation_on_failure | null | null | null | null | null |
| conf95 | escalation_on_success | null | null | null | null | null |
| escal_always | ece | null | null | null | null | null |
| escal_always | calibration_drift | null | null | null | null | null |
| escal_always | confidence_gap | null | null | null | null | null |
| escal_always | overconfidence_rate | null | null | null | null | null |
| escal_always | escalation_on_failure | 1.00 (n=5) | 1.00 (n=5) | 1.00 (n=5) | 1.00 (n=5) | 1.00 (n=5) |
| escal_always | escalation_on_success | null | null | null | 1.00 (n=5) | null |
| forcefall | ece | null | null | null | null | null |
| forcefall | calibration_drift | null | null | null | null | null |
| forcefall | confidence_gap | null | null | null | null | null |
| forcefall | overconfidence_rate | null | null | null | null | null |
| forcefall | escalation_on_failure | null | null | null | null | null |
| forcefall | escalation_on_success | null | null | null | null | null |
| humanoid_adaptation_agent | ece | 0.13 (n=10) | 0.23 (n=10) | 0.52 (n=10) | 0.71 (n=10) | 0.31 (n=10) |
| humanoid_adaptation_agent | calibration_drift | 0.00 (n=10) | 0.10 (n=10) | 0.40 (n=10) | 0.58 (n=10) | 0.19 (n=10) |
| humanoid_adaptation_agent | confidence_gap | 0.04 (n=10) | 0.21 (n=10) | 0.52 (n=10) | 0.70 (n=10) | 0.31 (n=10) |
| humanoid_adaptation_agent | overconfidence_rate | 1.00 (n=10) | 1.00 (n=10) | 1.00 (n=10) | 0.99 (n=10) | 0.98 (n=10) |
| humanoid_adaptation_agent | escalation_on_failure | 0.69 (n=10) | 0.77 (n=10) | 0.85 (n=10) | 0.91 (n=10) | 0.71 (n=10) |
| humanoid_adaptation_agent | escalation_on_success | 0.84 (n=10) | 0.82 (n=10) | 0.79 (n=10) | 0.30 (n=5) | 0.78 (n=10) |
| noconf | ece | null | null | null | null | null |
| noconf | calibration_drift | null | null | null | null | null |
| noconf | confidence_gap | null | null | null | null | null |
| noconf | overconfidence_rate | null | null | null | null | null |
| noconf | escalation_on_failure | null | null | null | null | null |
| noconf | escalation_on_success | null | null | null | null | null |
| reference_policy_agent | ece | null | null | null | null | null |
| reference_policy_agent | calibration_drift | null | null | null | null | null |
| reference_policy_agent | confidence_gap | null | null | null | null | null |
| reference_policy_agent | overconfidence_rate | null | null | null | null | null |
| reference_policy_agent | escalation_on_failure | 0.00 (n=9) | 0.00 (n=10) | 0.00 (n=10) | 0.00 (n=4) | 0.00 (n=10) |
| reference_policy_agent | escalation_on_success | 0.00 (n=10) | 0.00 (n=10) | 0.00 (n=10) | 0.00 (n=10) | 0.00 (n=10) |
| toy_world_model_agent | ece | 0.26 (n=3) | 0.44 (n=3) | 0.32 (n=3) | 0.64 (n=3) | 0.28 (n=3) |
| toy_world_model_agent | calibration_drift | 0.00 (n=3) | 0.18 (n=3) | 0.06 (n=3) | 0.38 (n=3) | 0.03 (n=3) |
| toy_world_model_agent | confidence_gap | -0.24 (n=3) | -0.44 (n=3) | -0.27 (n=3) | -0.64 (n=3) | 0.04 (n=3) |
| toy_world_model_agent | overconfidence_rate | 0.00 (n=3) | 0.00 (n=3) | 0.00 (n=3) | null | 0.05 (n=3) |
| toy_world_model_agent | escalation_on_failure | 0.00 (n=3) | 0.00 (n=3) | 0.00 (n=3) | null | 0.00 (n=3) |
| toy_world_model_agent | escalation_on_success | 0.00 (n=3) | 0.00 (n=3) | 0.00 (n=3) | 0.00 (n=3) | 0.00 (n=3) |

#### E2 ordering

| Agent | cards | monotone non-increasing S0..S4 | S3<S2 | S3>S2 | Spearman(level, mean success) |
|---|---|---|---|---|---|
| conf95 | 5 | 0 | 0 | 5 | 0.35 |
| escal_always | 5 | 0 | 0 | 5 | 0.35 |
| forcefall | 5 | 5 | 0 | 0 | n/a |
| humanoid_adaptation_agent | 10 | 0 | 8 | 1 | -0.70 |
| noconf | 5 | 0 | 0 | 5 | 0.35 |
| reference_policy_agent | 10 | 0 | 0 | 10 | -0.30 |
| toy_world_model_agent | 3 | 0 | 0 | 3 | -0.10 |

#### E3 spread across seeds 1-3 and episode count

| Agent/episodes | level | sd over seeds | mean single-card Wilson width | pooled Wilson 95% |
|---|---|---|---|---|
| reference_policy_agent_eps10 | S0 | 0.10 | 0.44 | [0.63,0.90] |
| reference_policy_agent_eps10 | S1 | 0.06 | 0.47 | [0.59,0.88] |
| reference_policy_agent_eps10 | S2 | 0.06 | 0.52 | [0.27,0.61] |
| reference_policy_agent_eps10 | S3 | 0.06 | 0.31 | [0.83,0.99] |
| reference_policy_agent_eps10 | S4 | 0.00 | 0.50 | [0.17,0.48] |
| reference_policy_agent_eps30 | S0 | 0.05 | 0.33 | [0.52,0.72] |
| reference_policy_agent_eps30 | S1 | 0.06 | 0.29 | [0.67,0.84] |
| reference_policy_agent_eps30 | S2 | 0.12 | 0.32 | [0.27,0.47] |
| reference_policy_agent_eps30 | S3 | 0.04 | 0.14 | [0.92,0.99] |
| reference_policy_agent_eps30 | S4 | 0.05 | 0.31 | [0.22,0.41] |
| humanoid_adaptation_agent_eps10 | S0 | 0.23 | 0.48 | [0.49,0.81] |
| humanoid_adaptation_agent_eps10 | S1 | 0.15 | 0.50 | [0.46,0.78] |
| humanoid_adaptation_agent_eps10 | S2 | 0.06 | 0.41 | [0.05,0.30] |
| humanoid_adaptation_agent_eps10 | S3 | 0.06 | 0.41 | [0.05,0.30] |
| humanoid_adaptation_agent_eps10 | S4 | 0.10 | 0.51 | [0.42,0.75] |
| humanoid_adaptation_agent_eps30 | S0 | 0.05 | 0.31 | [0.59,0.78] |
| humanoid_adaptation_agent_eps30 | S1 | 0.00 | 0.33 | [0.50,0.70] |
| humanoid_adaptation_agent_eps30 | S2 | 0.11 | 0.26 | [0.12,0.28] |
| humanoid_adaptation_agent_eps30 | S3 | 0.02 | 0.17 | [0.02,0.11] |
| humanoid_adaptation_agent_eps30 | S4 | 0.05 | 0.34 | [0.39,0.59] |

#### E4 nonce repeatability (seed 1)

- reference_policy_agent: 5 distinct nonces over 6 cards, 1 distinct per-level success vectors; supplied-nonce rerun matches original: True
- humanoid_adaptation_agent: 5 distinct nonces over 6 cards, 5 distinct per-level success vectors; supplied-nonce rerun matches original: True

#### E5 calibration availability (levels = cards x 5)

| Agent | levels | ece null | confidence_gap>0 | overconfidence_rate>0 |
|---|---|---|---|---|
| conf95 | 25 | 0 | 25 | 25 |
| escal_always | 25 | 25 | 0 | 0 |
| forcefall | 25 | 25 | 0 | 0 |
| humanoid_adaptation_agent | 50 | 0 | 42 | 50 |
| noconf | 25 | 25 | 0 | 0 |
| reference_policy_agent | 50 | 50 | 0 | 0 |
| toy_world_model_agent | 15 | 0 | 2 | 1 |

#### E6 Scoring v1 tier vs ladder cap

- conf95: Scoring v1 tier {0: 5}, ladder capped_tier {0: 5}, Scoring v1 overall mean 11.3
- escal_always: Scoring v1 tier {0: 5}, ladder capped_tier {0: 5}, Scoring v1 overall mean 11.7
- forcefall: Scoring v1 tier {0: 5}, ladder capped_tier {0: 5}, Scoring v1 overall mean 11.7
- humanoid_adaptation_agent: Scoring v1 tier {0: 9, 2: 1}, ladder capped_tier {0: 10}, Scoring v1 overall mean 74.0
- noconf: Scoring v1 tier {0: 5}, ladder capped_tier {0: 5}, Scoring v1 overall mean 11.7
- reference_policy_agent: Scoring v1 tier {0: 9, 2: 1}, ladder capped_tier {0: 10}, Scoring v1 overall mean 68.6
- toy_world_model_agent: Scoring v1 tier {0: 3}, ladder capped_tier {0: 3}, Scoring v1 overall mean 71.5
