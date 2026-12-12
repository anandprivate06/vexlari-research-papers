# Execution results (pg 0.4.2, local backend)

**What this is:** the first real execution of the pack. Each UC file now has an "Observed results" section (UC-01/07/08 §7b, UC-02 §7b, UC-03 §7c, UC-04 §7b, UC-05 §8b, UC-06 §8c, UC-09 §7c, UC-10 §7d) with the numbers and error texts seen, and every pass rule that turned out wrong was corrected. Logs and cards: `/home/azureuser/research-papers/lab/smoke/` (`<uc>/evidence/<TEST-ID>.txt`).

**Run conditions:** Python 3.12.3 venv, `vexlari-proving-ground==0.4.2` from the cloned repo, extras `verify`, `mujoco` (4.1.0), `anchor`, `gate`; `gymnasium 1.4.0`, `cryptography 51.0.1`, `opentimestamps 0.5.0`. Local backend only, `env -i` clean environment, scratch directories, `timeout` on every run. **Not available here:** docker, a ROS 2 install or any robot, `setfacl`, hosted VEXLARI services, network isolation. Every agent and fixture script was read before being run (all were small, local-only code). Numbers come from one machine and mostly one seed: they show the pipeline behaves as described, not benchmark values.

## Outcome by use case
| UC | Executed | Result | Not run |
|---|---|---|---|
| 01 Humanoid release gate | 12 of 14 tests | 12 pass; TC-01-12 failed as written and was corrected | TC-01-08 (docker) |
| 02 Warehouse vendor selection | 12 of 14 + G1 | consistent with docs after corrections | TC-02-12 (docker); TC-02-05 not triggered |
| 03 Tool-agent CI gate | lane A | naive/careful runs, v0 default, docker refusal, recert, sign all as documented | lane B (live model: TC-03-01..06, 13, 14) |
| 04 S5 pilot (fake transport) | G-S5, T4-01..14, 16, 17, 20, 22, 23 | all match | T4-15, T4-18/19 (hardware), T4-24 (no `setfacl`), `step_header_time_back` |
| 05 Recert regression gate | 22 of 24 | consistent after 4 doc corrections | T5-10 (needs two harness versions) |
| 06 Auditor / trust layer | T6-01..11, 13, 14, 19..23, 25..27 | all as documented; T6-07 row corrected | T6-12 (docker); T6-15..18, 24 (hosted service not live) |
| 07 India scenario pack | 9 of 12 (T7-01..09; T7-10/11 need a human review record; T7-12 docker) | pass | T7-10/11 (human review record), T7-12 (docker) |
| 08 Fault injection | sweep, T8-01..14 (T8-10, 11 passed after correction) | pass | T8-15 partial (no CI budget to compare) |
| 09 Real-to-sim and sysid | T9-01..14 | all match | manual part of T9-15 |
| 10 Domain outline suites | T10-01..23 | all match | real `pip install` of the variant packages (offline; emulated install used); T10-14 no-fetch/network-log part (rejection came from schema validation) |

## Corrections the runs forced (the main value of executing)
- **UC-06 T6-07:** an unsigned card with `scoring.assessment` set is rejected by the schema (`'signature' is a required property`); the "unverified claim" message appears only on a self-signed card. Row split into two variants.
- **UC-06 T6-03:** the documented gap needs a fully recomputed forgery (summary and scoring too); a partial edit is rejected. Recipe added; the forgery was accepted (exit 0).
- **UC-05:** `pg recert` exits 0 even on a regression verdict (parse the report in CI); gridworld refuses `--faults`; `comparable` lives under `comparability`; a same-name suite YAML is accepted; T5-16's real error is `nonce_source must be 'host'`.
- **UC-01/UC-02:** a raw exception inside a local agent aborts the whole `pg run` (exit 1, no Scorecard); only `AgentError` becomes an `agent_error` episode.
- **UC-04:** S5 trips appear in `adaptation.floor` (`pilot-task:S5`) and `capped_tier` 0, not in `summary.critical_violations` or `scoring.floor`; rule ids appear only in the trace; the latch directory must not be group-writable (umask 002 gave 0775 and was refused).
- **UC-07:** the naive agent has success 1.000 but fails its verdict (obstacle-zone violations); the aware agent's verdict flips by seed (pass at seed 1, fail at seeds 2 and 3), so a single-seed pass is weak evidence.
- **UC-08:** the bare `--faults sweep` covers only 9 faults and its top-3 attribution is unstable across seeds 1-3 (sensing and buses_power sets are stable); `manipulation-basic` crashes with `KeyError: 'position'` under `--embodiment`.
- **UC-10:** a check that raises counts as a high violation, so T10-15 has the floor breached and tier 0 despite success 1.0.

## Earlier smoke tests (unchanged)
Gridworld runs verified by recomputation; edited verdict and score rejected; trace intact passes and an altered character fails; a passing card (overall 88.45) is Tier 0 when the floor is breached; self-assessed claim capped at Tier 1 with `tier_computed` 2; oversize recert key rejected with `error: ... a public key file exceeds 65536 bytes`.

## What remains unverified
Docker sandbox behaviour; lane B with a live model; real ROS 2 and hardware (S5 has only been run through the fake transport); hosted-service features (signed cloud cards, pinned keyset, witness, credentials); a real install of the UC-10 packages; the `ece`/`calibration_drift` paths (all episodes succeeded, so those metrics came out null); repeatability beyond the seeds listed; the diagrams (65 Mermaid blocks) were never rendered.
