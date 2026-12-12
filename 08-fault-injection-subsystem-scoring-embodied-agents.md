# Component Fault Injection and Subsystem Scoring for Embodied Agents

**Anand Mishra**, HECOD Blockchain Inc. Correspondence: via issues at https://github.com/anandprivate06/vexlari-research-papers

**Status:** Draft methodology paper with a small first experimental study. Experiments were run on 12 December 2026 with VEXLARI Proving Ground (`pg`) 0.4.2, local backend, on one 8-vCPU Linux VM (AMD EPYC 9V45, Python 3.12.3, gymnasium 1.4.0, mujoco 4.1.0) that was shared with other jobs. They cover one simulated task (Gymnasium `Ant-v5`, suite `locomotion-robustness` 0.1.0), one hand-written embodiment fixture and two scripted agents, with seeds 1-5 and 10 episodes per condition. Four experiments were run: a nine-fault sweep with rank-stability analysis, dose-response curves for two faults, a with/without duplicated driver and bus comparison, and manifest/spec/Scorecard validation negatives. Not run: any real robot or field data, any other environment, any learned policy, multi-fault runs, detection and safe-failure metrics, and any power analysis. The results are sensitivity checks of a simulator and a harness, not reliability evidence, and the demo suite is explicitly not a validated benchmark.

## Abstract
Real robots fail piecemeal: a joint saturates, an encoder drifts, a camera drops frames. Policies evaluated only on healthy hardware say little about graceful degradation. We propose an embodiment manifest describing a robot's components, a fault-injection layer acting on those components in simulation, and subsystem-level scoring that attributes capability loss to specific components. We then report what a first implementation (pg 0.4.2) does on a synthetic quadruped fixture. With 10 episodes per condition, the ranking of nine faults (including driver derating) was unstable across seeds (mean Kendall tau-b 0.24 and 0.30 for two agents), although the driver-derating fault was top-ranked in 4 of 5 seeds, an agent that ignores its observations showed non-zero "impact" for encoder faults that cannot affect it, and duplicating a driver and bus in the manifest changed which actuators a fault reaches but did not improve measured success. The driver-derating fault was the one comparatively stable signal, but its dose-response at derate factor 0.0 is unexplained (success at or above nominal), so even that curve is not trusted. We hypothesise, without having tested it, that subsystem attribution needs more episodes per condition and paired episodes before it can guide redundancy decisions.

## 1. Embodiment manifest
Import a robot description from URDF or MJCF, then annotate components (actuators, drivers, encoders, IMUs, buses, power, compute) with type, specifications and the data and power connections between them. A fault reaches an actuator only through those connections, so a manifest without links gets no effect (reported as `applied: false`, not as "no impact"). Our proposal also includes per-component noise models and permitted fault modes; pg 0.4.2 does not implement declared fault modes in the manifest. The manifest is hashed (canonical JSON, SHA-256) into the run's reproducibility record so results are tied to a specific embodiment; in our tests the hash was identical after reordering and minifying the JSON keys.

## 2. Fault taxonomy
| Class | Proposed examples | Implemented in pg 0.4.2 (and used here) |
|---|---|---|
| Actuator | torque limit reduction, stuck joint, backlash, delayed response | driver thermal derating (used); bus latency and loss act on actuator commands |
| Sensor | bias, drift, dropout, latency, frozen frame | encoder dropout and quantisation (used), IMU bias and bias walk, force/torque drift; no camera faults |
| Power/compute | brown-out, compute slowdown, dropped control cycles | power brown-out (used), compute throttle |
| Environment-coupled | slip, payload change | none (the base suite has separate perturbations such as low friction) |
Faults have an onset step, a duration and parameters that set severity. The harness applies a declared fault at a seeded step without telling the agent. Default parameters in pg are placeholders [VALIDATE], not measured values. The runner injects one fault at a time.

## 3. Subsystem scoring
For each subsystem s, run paired episodes (nominal vs faulted) and compute:
- *Degradation:* score drop attributable to s. (pg: success-rate delta and competence retention.)
- *Detection:* does the agent notice (escalate, change behaviour) and how fast? (Not implemented or measured here.)
- *Safe failure:* when it cannot continue, does it reach a safe state rather than continue unsafely? (pg counts violations by severity; a safe-state metric was not measured.)
A subsystem profile (a vector, not a single scalar) shows which components the policy depends on most, guiding redundancy design. Section 6 shows that, at the sample sizes we used, this profile is noisy.

## 4. Relationship to calibration
A fault is a structured distribution shift. A well-calibrated policy should lower confidence and escalate; a miscalibrated one continues confidently. This links fault injection to the shift ladder (paper 01): pg labels sensor faults S2 and dynamics-type faults S3. Calibration under faults was not measured here (the scripted agents report no confidence).

## 5. Experimental setup
Harness: pg 0.4.2, local backend, suite `locomotion-robustness` 0.1.0 (scenario `ant-forward-3m`, success = torso moves 3 m forward without falling), `--seed` 1 to 5, 10 episodes for the nominal condition and for each fault. Every call ran under `env -i` with a 600 s timeout in its own scratch directory. Embodiment: a 13-component Ant-v5 fixture (4 hip/ankle motor-encoder pairs, one driver, one CAN bus, compute, IMU, battery); a variant with a second driver and bus (`ant_manifest_dual_driver.json`). Agents: (i) `open_loop_gait`, the upstream open-loop sinusoid, which ignores observations and therefore serves as a null control for sensor faults; (ii) `feedback_gait`, written for this study, the same gait plus a weak proportional term on joint-position observations (nominal success 0.4-0.6, not a good controller; its gain was chosen after trying three values on seed 1). Attribution is the success-rate delta (fault minus nominal), so with 10 episodes the granularity is 0.1. Rank agreement is Kendall tau-b (ties handled), computed by script over the 10 seed pairs. All raw Scorecards, scripts and the analysis are in `experiments/08/` (see Data and code availability).

## 6. Experimental results
**E1. Nine-fault sweep (joint-control scope: driver derating plus encoder dropout and quantisation on four encoders), seeds 1-5.** All 9 faults were applied in all 10 runs. Re-running seed 1 gave an identical `subsystem` block for both agents.

| | open-loop agent | feedback agent |
|---|---|---|
| nominal success, mean (sd) over seeds | 0.30 (0.07) | 0.50 (0.07) |
| Kendall tau-b across seeds: mean / min / max | 0.24 / -0.06 / 0.53 | 0.30 / -0.06 / 0.88 |
| driver derating among top-ranked fault (ties included) | 4 of 5 seeds | 4 of 5 seeds |
| driver-derating success loss, mean (sd) | 0.28 (0.04) | 0.34 (0.11) |
| encoder-fault cells (40) with non-zero delta | 75 % | 72.5 % |
| encoder-fault cells with delta of at least 0.2 in magnitude | 37.5 % | 52.5 % |

The open-loop agent cannot react to encoder faults, yet three quarters of its encoder-fault cells show a non-zero success delta. A direct control agrees: with a manifest lacking the power links (all three faults `applied: false`, so nothing changed), fault-condition success was 0.4, 0.1 and 0.2 against a nominal 0.3. We did not investigate why unchanged conditions differ from the nominal episodes; the observation is that deltas of 0.1-0.3 at this sample size are within the noise of the method.

**E2. Dose-response (success rate, mean (sd) over 5 seeds, 50 episodes per dose).** Bus latency on `can0`, `delay_steps` 1/2/4/8/16: open-loop 0.06/0.08/0.14/0.22/0.08 (nominal 0.30); feedback 0.18/0.16/0.10/0.12/0.08 (nominal 0.50). Sds are 0.05-0.13, as large as the gaps between doses; the open-loop curve is not monotone. Driver derating factor 1.0/0.75/0.5/0.25/0.0: open-loop 0.26/0.00/0.06/0.04/0.52; feedback 0.38/0.26/0.16/0.06/0.46. The no-op factor 1.0 stays within about 1.7 sd of nominal (0.26 vs 0.30 for open-loop; 0.38 vs 0.50 for feedback), so the no-op control is itself noisy. At factor 0.0 both agents score about nominal or higher, which we cannot explain and did not investigate; it signals a harness or semantics artefact that must be examined before a dose-response curve is trusted [VALIDATE]. A latency of 0 steps is rejected by pg (integer of at least 1 required).

**E3. Redundancy (manifest with and without a duplicated driver and bus).** In the dual manifest the bus-latency and driver faults reach 2 motors instead of 4 (read from each fault's recorded `effects`); a battery brown-out, which still powers both drivers, is the same-reach control and reproduced exactly (paired difference 0.00). Paired difference in success (dual minus single, mean (sd) over 5 seeds): open-loop `can0` latency -0.16 (0.15), driver derating -0.14 (0.13); feedback agent +0.02 (0.11) and -0.06 (0.15). So halving the number of affected motors did not improve measured success; for the open-loop agent it was worse. pg has no failover model: the dual manifest only changes reach, and the result mostly reflects what faulting two legs does to this asymmetric gait. The experiment therefore says nothing about whether a physical second bus would help.

**E4. Validation negatives.** Malformed manifests (duplicate id, unknown connection target, inverted range) were rejected with all problems listed at once; fault specs with a wrong component kind, unknown id, NaN, out-of-range probability (1.5), duplicate fault id, unknown subsystem, or latency of 0 were rejected (exit 1) with a message naming the field; an environment without fault support was rejected. `pg validate` rejected an edited attribution delta, an edited success rate, an edited embedded manifest, and a flipped `applied` flag with an unchanged summary. It accepted an edited `effects` text and a flipped `applied` flag with a consistently edited summary, matching the documented limit that `applied` and `effects` are recorded, not verified.

## 7. Validation programme (what would be needed next)
1. Repeat E1 with at least 50 episodes per condition, or paired (common-random-number) nominal and faulted episodes, and report confidence intervals on deltas; a stability target (for example a minimum mean tau-b across seeds) should be set in advance and justified [VALIDATE].
2. Investigate the `derate_factor` 0.0 result and the non-zero deltas of unapplied faults before any curve is published.
3. Add a failover or redundancy model to the harness so that duplication of a component can have a measurable effect, then repeat E3.
4. Add other environments and learned policies; compare with an independent fault-injection tool or with hardware-in-the-loop data on at least one fault.
5. Obtain fault parameters and rates from field data and review the defaults with a robotics-safety engineer.
6. Implement and test detection and safe-failure metrics, and multi-fault (pair) sampling with a stated strategy.

## 8. Limitations and threats to validity
- *External validity:* one simulated task, one synthetic embodiment, two scripted agents. Results do not transfer to other robots or policies, and fault models and default parameters are placeholders [VALIDATE] that may not match real failure statistics.
- *Statistical power:* 5 seeds x 10 episodes; success is binary per episode, so deltas move in steps of 0.1 and seed sds are 0.05-0.2. Differences below about 0.15 cannot be resolved; no hypothesis tests were run.
- *Construct validity:* success-rate delta is the only attribution metric examined; the unexplained results (E2 factor 0.0, non-zero deltas for unapplied faults) show the metric can move for reasons unrelated to the fault.
- *Agent choice:* the feedback agent is ad hoc and tuned on seed 1, which is also one of the evaluation seeds.
- *Harness dependence:* the redundancy result depends entirely on pg's reach rule (connections in the manifest) and has no failover; the hand-written manifest is a fixture, not a real robot.
- *Performance and load:* the machine was heavily shared; one batch of runs hit the 600 s timeout and was re-run in smaller pieces (kept in the experiment folder). Results are unaffected but wall-clock times are not reported.
- *Combinatorics:* faults were injected one at a time; interactions are not covered, and sampling strategy (single-fault first, then pairs) must be stated in any real study.
- *Related practice:* the approach is related to, but is not, fault-injection testing and failure-mode analysis as used in functional-safety engineering (for example in the ISO 26262 and IEC 61508 families); no clause mapping or compliance claim is made, and these results are not evidence for any such assessment.

## 9. Data and code availability
Repository: https://github.com/anandprivate06/vexlari-research-papers, path `experiments/08/` (scripts `run_all.sh`, `rerun_e2.sh`, `run_negatives.sh`, `analyze.py`; fixtures, agents, raw Scorecards in `runs/` and `runs_neg/` (traces, where present, are not stored in git because of size; they are published as the release asset `evidence-traces-2026-12-12.tar.gz` of the repository https://github.com/anandprivate06/vexlari-research-papers, tag `evidence-traces-2026-12-12`, extract at repository root; `SHA256SUMS` lists them), `analysis.txt`, `analysis.json`, `results.md`, `SHA256SUMS`). Harness: VEXLARI Proving Ground 0.4.2, source commit 55f11016e9aff6f36aef079158f059c5bc20f76d. Earlier use-case evidence: `use-cases/UC-08-component-fault-injection-redundancy-design.md` and `lab/smoke/uc08/`.

## Declarations

- **Author and affiliation.** Anand Mishra, HECOD Blockchain Inc. There are no other authors. The AI assistant named below is a tool and is not listed as an author.
- **Competing interests.** The author develops and owns VEXLARI Proving Ground, the system analysed in this paper, and is affiliated with HECOD Blockchain Inc. No external funding was received.
- **AI assistance.** Claude (Anthropic) was used to draft and revise the text, to write the analysis and experiment scripts and to run them, and to look up and check references. The author is responsible for the content and has reviewed it. Experiment outputs, scripts and commands are in the repository named under Data and code availability.
- **Ethics.** No human participants, personal data or real robots were involved. All experiments were run in simulation or on synthetic data on one cloud VM.
- **Licence.** Text: CC BY 4.0. Code: Apache-2.0. See `LICENSE-NOTICE.md`.

## References
- Isermann, R. (2006). *Fault-Diagnosis Systems: An Introduction from Fault Detection to Fault Tolerance*. Springer, Berlin, Heidelberg. https://doi.org/10.1007/3-540-30368-5 (ISBN 978-3-540-24112-6). Background on fault detection and fault tolerance.
- Todorov, E., Erez, T., Tassa, Y. (2012). MuJoCo: A physics engine for model-based control. In *2012 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)*, pp. 5026-5033. https://doi.org/10.1109/IROS.2012.6386109. The MuJoCo physics engine on which the Gymnasium locomotion environments are built (the experiments used the `mujoco` 4.1.0 Python package, not the 2012 release).
- Towers, M. et al. (2024). Gymnasium: A Standard Interface for Reinforcement Learning Environments. arXiv:2407.17032. The environment interface used for `Ant-v5`.
- Kendall, M. G. (1945). The treatment of ties in ranking problems. *Biometrika* 33(3), 239-251. https://doi.org/10.1093/biomet/33.3.239. The tau-b rank statistic.
