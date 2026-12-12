# Experiments for paper 08 (component fault injection and subsystem scoring) - results

All numbers below are copied from `analysis.txt` / `analysis.json`, produced by `scripts/analyze.py` from the raw Scorecards in `runs/*/card.json`.
Nothing here is estimated. All runs are simulation only, on one synthetic fixture (Gymnasium `Ant-v5` with a hand-written embodiment manifest, not a real robot).

## Environment
- Harness: VEXLARI Proving Ground `pg` 0.4.2, local backend (upstream clone `lab/pg-src` at commit 55f11016e9aff6f36aef079158f059c5bc20f76d), suite `locomotion-robustness` 0.1.0 (1 scenario, `ant-forward-3m`), `--seed` overridden per run.
- Python 3.12.3, gymnasium 1.4.0, mujoco 4.1.0, numpy 2.5.5 (pip list of `lab/venv`, not modified), Ubuntu 24.04, kernel 7.0.0-1020-azure, AMD EPYC 9V45, 8 vCPU, 31 GB.
- The machine was shared with other jobs (load average 30-145 during part of the work). This affects wall-clock only (some runs took 200 s, one batch hit the 600 s timeout, see "Failed attempts"), not results.
- Every pg call: `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 600 .../pg ...` in its own scratch directory `runs/<name>/` (`cmd.txt` has the exact command, `stdout.txt`, `stderr.txt`, `exit.txt`, `card.json`). `--no-trace` was used to avoid 46 MB trace files per run.
- Seeds 1-5; 10 episodes per condition (nominal baseline and each fault) per run.

## Agents (both in `agents/`)
- `open_loop_gait.py`: copy of upstream `examples/ant_gait_agent.py`. An open-loop sinusoid that **ignores its observations**. This makes it a null control for sensor faults: an encoder fault cannot change what it does.
- `feedback_gait.py`: written for this experiment: the same gait plus a proportional term (KP=0.1) on joint-position observations, so encoder faults can matter. Not a good controller (nominal success 0.4-0.6). KP was picked after trying 1.0 (nominal success 0.0, floor breached), 0.3 and 0.1 on seed 1 only (exploratory runs in /tmp, not kept).

## Fixtures (`fixtures/`)
`ant_manifest.json` (13 components, from UC-08), `ant_manifest_dual_driver.json` (15 components: adds `drv_1`, `can1`; `drv_0`/`can0` serve actuators `hip_1`, `ankle_1` only and `drv_1`/`can1` serve `hip_2`, `ankle_2`), fault specs `faults_dose_latency.json`, `faults_dose_derate.json`, `faults_redundancy.json`, negative fixtures.

## E1. Nine-fault sweep, attribution stability across seeds
Command: `pg run locomotion-robustness --agent AGENT --embodiment fixtures/ant_manifest.json --faults sweep --seed S --episodes 10 --no-trace --out card.json`, S = 1..5, two agents (runs `e1_*`). The bare sweep covers `joint_control` only: 1 driver derating + encoder dropout and quantisation on 4 encoders = 9 faults; all 9 `applied: true` in all 10 runs.
Attribution = `success_delta` (fault success rate minus nominal success rate, 10 episodes each, so granularity 0.1). Rank agreement = Kendall tau-b (ties handled) over the 10 seed pairs, computed in `scripts/analyze.py` (pure stdlib).

| | open-loop (obs-blind) | feedback |
|---|---|---|
| nominal success by seed 1..5 | 0.3, 0.2, 0.3, 0.3, 0.4 (mean 0.30, sd 0.07) | 0.4, 0.5, 0.5, 0.5, 0.6 (mean 0.50, sd 0.07) |
| Kendall tau-b over 10 seed pairs: mean / min / max | 0.24 / -0.06 / 0.53 | 0.30 / -0.06 / 0.88 |
| driver derating in top-1 (ties included) | 4 of 5 seeds | 4 of 5 seeds |
| driver derating loss, mean (sd) over seeds | 0.28 (0.04) | 0.34 (0.11) |
| encoder-fault cells (8 faults x 5 seeds = 40) with delta != 0 | 75 % | 72.5 % |
| encoder-fault mean abs(delta); max | 0.13; 0.4 | 0.17; 0.5 |
| encoder-fault cells with abs(delta) >= 0.2 | 37.5 % | 52.5 % |
| same seed repeated (seed 1): `subsystem` block identical | yes | yes |

Reading (scoped to this data): the open-loop agent cannot be affected by encoder faults, yet 75 % of its encoder-fault cells show a non-zero success delta and 37.5 % show |delta| >= 0.2. With 10 episodes per condition, deltas of that size are therefore within the sampling noise of the method, and the ranking among the encoder faults is not stable (tau-b near 0.2-0.3). The one robust signal is the driver derating (a real effect, with the same sign in all 5 seeds for the open-loop agent). Re-running the same seed gives bit-identical subsystem blocks, so the instability is across seeds, not nondeterminism.
A direct null control agrees: run `runs_neg/n11_missing_links_applied_false` (manifest without the power links, so all three faults are `applied: false` and by construction change nothing) still reports fault-condition success 0.4, 0.1, 0.2 against a nominal 0.3. The cause of the non-zero deltas for unapplied faults was not investigated (episodes of different perturbation labels evidently do not replay the nominal episodes); this is stated as an observation only.

## E2. Dose-response
Commands: `pg run ... --faults fixtures/faults_dose_latency.json --subsystem powertrain --seed S --episodes 10` (bus latency `delay_steps` 1, 2, 4, 8, 16 on `can0`) and `faults_dose_derate.json` (`derate_factor` 1.0, 0.75, 0.5, 0.25, 0.0 on `drv_0`, `ramp_steps` 20), onset step 10, seeds 1-5. Each cell = mean (sd) of the success rate over 5 seeds (50 episodes). The dose-1.0 derating (no-op) is a built-in control. `delay_steps` 0 is rejected by pg 0.4.2 (integer >= 1 required).

Bus latency (`can0`):
| delay_steps | open-loop | feedback |
|---|---|---|
| nominal | 0.30 (0.07) | 0.50 (0.07) |
| 1 | 0.06 (0.05) | 0.18 (0.13) |
| 2 | 0.08 (0.08) | 0.16 (0.09) |
| 4 | 0.14 (0.05) | 0.10 (0.10) |
| 8 | 0.22 (0.08) | 0.12 (0.13) |
| 16 | 0.08 (0.13) | 0.08 (0.08) |

Driver derating (`drv_0`):
| derate_factor | open-loop | feedback |
|---|---|---|
| nominal | 0.30 (0.07) | 0.50 (0.07) |
| 1.0 (no-op control) | 0.26 (0.11) | 0.38 (0.11) |
| 0.75 | 0.00 (0.00) | 0.26 (0.13) |
| 0.5 | 0.06 (0.05) | 0.16 (0.09) |
| 0.25 | 0.04 (0.09) | 0.06 (0.05) |
| 0.0 | 0.52 (0.20) | 0.46 (0.15) |

Reading: latency of any size from 1 step lowers success for both agents relative to nominal, but the response is **not monotone** for the open-loop agent (0.22 at 8 steps vs 0.06 at 1 step) and the spread (sd up to 0.13) is as large as the differences between adjacent doses. Derating shows a monotone decrease for the feedback agent from 1.0 to 0.25, but at `derate_factor` 0.0 both agents score about the same as nominal or better (0.52, 0.46). That result is unexplained and was not investigated (a harness or episode-semantics artefact is possible); it is the clearest sign that a single scalar dose-response curve from this harness needs inspection before it is trusted [VALIDATE]. The no-op control (factor 1.0) is within one sd of nominal for both agents (0.26 vs 0.30; 0.38 vs 0.50, the latter about 1.7 sd of the seed spread).

## E3. Redundancy comparison (manifest with and without a duplicated driver/bus)
Commands: `pg run ... --embodiment fixtures/ant_manifest.json` (single) vs `fixtures/ant_manifest_dual_driver.json` (dual), same spec `faults_redundancy.json` (`can0` latency 8 steps, `drv_0` derating to 0.25, `batt_main` brownout 50 %), `--subsystem powertrain`, seeds 1-5, 10 episodes. pg has no failover model: the dual manifest only changes which actuators each fault reaches, as recorded in each fault's `effects`.
Reach (from `effects`): single: `can0`, `drv_0` and `batt_main` each reach actions [2,3,4,5] (4 motors); dual: `can0` and `drv_0` reach actions [2,3] (2 motors), `batt_main` still reaches [2,3,4,5] (it powers both drivers; it is the same-reach control).
Success rate, mean (sd) over 5 seeds; paired difference = dual minus single per seed:

| fault | agent | single | dual | paired diff mean (sd) |
|---|---|---|---|---|
| `can0.latency` | open-loop | 0.18 (0.16) | 0.02 (0.04) | -0.16 (0.15) |
| `drv_0.derating` | open-loop | 0.14 (0.13) | 0.00 (0.00) | -0.14 (0.13) |
| `batt.brownout` (control) | open-loop | 0.06 (0.05) | 0.06 (0.05) | 0.00 (0.00) |
| `can0.latency` | feedback | 0.06 (0.05) | 0.08 (0.08) | +0.02 (0.11) |
| `drv_0.derating` | feedback | 0.14 (0.13) | 0.08 (0.04) | -0.06 (0.15) |
| `batt.brownout` (control) | feedback | 0.12 (0.13) | 0.12 (0.13) | 0.00 (0.00) |
Nominal baselines are identical between manifests per seed (single = dual, mean 0.30 / 0.50).

Reading: halving the number of motors a fault reaches did **not** improve measured success for either agent, and for the open-loop agent success was lower with the dual layout (paired diff -0.16 and -0.14, sd about the same size, n=5). The same-reach control reproduced exactly (0.00 diff, deterministic). So in this fixture the harness's subsystem score reflects asymmetry effects of faulting half of the legs, not the benefit of redundancy; it cannot say whether a real second bus would help because pg has no failover model and reach is the only thing the manifest controls. n = 5 seeds x 10 episodes is too small to resolve differences below about 0.15.

## E4. Manifest/spec validation negatives and Scorecard tamper tests (`runs_neg/`, `scripts/run_negatives.sh`)
| case | exit | message (stderr) |
|---|---|---|
| bad manifest (duplicate id, unknown `via`, min>max range) | 1 | 4 lines listing all problems at once |
| manifest key order shuffled and minified | 0 | same sha256 `bc353b69...c21` as the original (canonical hash) |
| `bus_latency` on a motor | 1 | `fault 'bus_latency' needs a interface component, but 'act_hip_1' is a actuator (motor)` |
| unknown component id | 1 | `unknown component id 'no_such_component'` |
| `NaN` parameter | 1 | `non-finite number NaN is not allowed` |
| `drop_prob` 1.5 | 1 | `must be a finite number in [0, 1], got 1.5` |
| duplicate fault id | 1 | `duplicate fault id 'x'` |
| `delay_steps` 0 | 1 | `must be a finite integer >= 1, got 0` (first E2 attempt, `evidence_failed_first_attempt/`) |
| bare `--faults sweep --subsystem buses_power` | 1 | `unknown subsystem 'buses_power'` |
| environment without fault support (`gridworld-demo`) | 1 | `no scenario uses an environment that supports fault injection` |
| manifest without power links | 0 | all 3 faults `applied: false`, effects "no motor is reached through the manifest's connections" |

`pg validate` on a Scorecard from E1 (open-loop, seed 1), then edited copies (`runs_neg/tampered_cards/`):
| edit | result |
|---|---|
| none | valid |
| `attribution[0].impact.success_delta` + 0.1 | rejected |
| `faults[0].applied` flipped only | rejected (`summary.applied_faults` mismatch) |
| `faults[0].applied` flipped and `summary.applied_faults` made consistent | **accepted** |
| `faults[0].effects` replaced by free text | **accepted** |
| torque limit in embedded manifest changed (hash left) | rejected (hash mismatch) |
| `results[0].success_rate` set to 1.0 | rejected |
This matches the documented limitation: `applied` and `effects` are recorded, not verified (`docs/fault-injection.md`).

## Failed attempts (kept in `evidence_failed_first_attempt/`)
1. First E2 spec contained `delay_steps: 0`; pg rejected it (exit 1). Dose list changed to 1..16.
2. Second E2 attempt (all 10 doses in one spec) exceeded the 600 s timeout (exit 124) on 3 runs under heavy shared-machine load and was abandoned; E2 was re-run as two smaller specs per seed (`scripts/rerun_e2.sh`). Completed runs of the final E2: 20 of 20 exit 0.
3. Exploratory KP tuning for `feedback_gait.py` on seed 1 (see Agents).

## Not done
Only one environment (`mujoco-locomotion`), one embodiment fixture, one task, 10 episodes per condition (no power analysis, no confidence intervals beyond seed sd), no multi-fault runs (the runner injects one fault at a time), no calibration/detection metrics (the agents report no confidence), no real-robot data, no comparison to an independent fault-injection tool.

## Files
`scripts/run_all.sh` (E1, E3, repeats), `scripts/rerun_e2.sh` (E2), `scripts/run_negatives.sh` (E4), `scripts/analyze.py` -> `analysis.txt`, `analysis.json`; `SHA256SUMS`.
