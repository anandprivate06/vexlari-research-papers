# A Shift Ladder for Evaluating Competence and Calibrated Confidence of World-Model Robot Policies from Simulation to Deployment

**Anand Mishra**, HECOD Blockchain Inc. Correspondence: via issues at https://github.com/anandprivate06/vexlari-research-papers

**Status:** Draft methodology paper with a small implementation study. The experiments reported in section 5 were run on one machine (Azure VM, 8 vCPU, 31 GB RAM, Linux, Python 3.12.3, local backend, no Docker) with pg 0.4.2 on the `humanoid-adaptation` suite (levels S0 to S4, 10 episodes per level; 30 for one sweep), using seven fixture or demo agents, 59 Scorecards in total (seeds 1 to 5 for most agents, 1 to 10 for two, 1 to 3 for one). They exercise the metrics and the harness controls; they do not validate the ladder against real hardware. Not run: S5 (real or partner hardware), per-level ablation, rank correlation with hardware outcomes, any trained or third-party policy, the Docker backend. All suite parameters in the harness are placeholders pending expert review [VALIDATE].
**Subject system:** VEXLARI Proving Ground v0.4.2 (pg 0.4.2; proving.vexlari.tech; Apache-2.0)

## Abstract
Robot policies trained in simulation routinely lose performance on real hardware, and, more dangerously, often fail without signalling that they are failing. Most benchmarks report a single success rate at a single operating point. We argue evaluation should instead measure a *curve*: how competence and confidence degrade as distribution shift is increased in controlled, ordered steps. We describe a six-level "shift ladder" (S0 nominal simulation through S5 real hardware), a set of curve-level metrics (competence retention, calibration drift, overconfidence under shift, escalation on failure, adaptation speed), and the harness controls needed to keep the measurement honest (hidden shift level, blinded resets). We then report a small implementation study on simulated fixture agents: the metrics are computable and respond to constructed behaviour, but the assumed ordering of the levels does not hold for the agents tested, and results at 10 episodes per level carry wide intervals. We discuss threats to validity and the open work required before the metrics can be treated as a benchmark.

## 1. Motivation
Single-point benchmark scores hide the quantity deployers care about: *what happens when conditions differ from training*. Domain randomisation (Tobin et al., 2017) and dynamics randomisation (Peng et al., 2018) are used to reduce the sim-to-real gap, but a single trained policy's score does not tell a deployer how much gap that policy tolerates. Separately, Guo et al. (2017) report that modern neural-network classifiers are often miscalibrated, and Ovadia et al. (2019) report that the quality of predictive uncertainty degrades under dataset shift in the settings they study (classification benchmarks, not robot control). For a robot, a confidently wrong action is worse than a refused one.

## 2. The ladder
| Level | Description |
|---|---|
| S0 | Nominal simulation (training-like conditions) |
| S1 | Parameter randomisation (mass, friction, etc.) |
| S2 | Sensor realism (noise, latency, dropout) |
| S3 | Dynamics mismatch (model-structure error, not just parameters) |
| S4 | Held-out simulated world (unseen scenes/tasks) |
| S5 | Real or partner hardware (opt-in) |

The same suite is run at each level. The simulated levels of the harness used in section 5 run on MuJoCo (Todorov et al., 2012). Ordering matters: it lets an evaluator localise *where* a policy breaks (e.g., fine at S1, collapses at S3 implies reliance on exact dynamics).

## 3. Metrics
- **Competence retention:** task score at level *k* relative to S0.
- **Calibration drift:** change in calibration error (e.g., expected calibration error) between levels; undefined (null) if the agent emits no confidence.
- **Overconfidence under shift:** mean confidence minus accuracy where confidence exceeds accuracy, as a function of level.
- **Escalation on failure / false alarms:** does the agent request help or halt when it is failing, and how often does it do so unnecessarily?
- **Adaptation speed:** episodes or steps to recover competence after a level change.

The harness implements these with specific definitions that we use in section 5: retention is success(Sk) / success(S0) and is not clipped (values above 1 occur); ECE uses 5 equal-width bins on the per-episode first-step confidence; calibration drift is ECE(Sk) minus ECE(S0); the overconfidence rate is the share of failed episodes that reported confidence of at least 0.7; the confidence gap is mean confidence minus success rate (signed, so negative means underconfident); escalation on failure and on success are the shares of failed and of successful episodes that raised an escalation flag. The harness thresholds (0.7, 5 bins) are placeholders [VALIDATE].

A design rule we consider important: a metric that cannot be computed is reported as null with a stated reason, never imputed. This prevents agents without confidence outputs from being silently scored as calibrated. Adaptation speed is defined above and extracted in the Scorecards but was not analysed in this study.

## 4. Keeping the measurement honest (design; blinding not tested adversarially)
1. **Harness-controlled shift.** The agent does not choose or observe its level; otherwise it can condition behaviour on the test.
2. **Blinded resets.** Episode boundaries do not leak shift information.
3. **Reproducibility manifest.** Hashes of agent, suite, environment, seed and container image make a result re-runnable.
4. **Sandboxing.** Network-isolated execution is intended to prevent the agent from fetching answers; not tested here (local backend, no Docker).

## 5. Experimental results
Full tables, scripts, commands, seeds, raw Scorecards and sha256 sums are in `experiments/01/` (`results.md`, `results.json`, `analyze.py`, `raw/`, `SHA256SUMS`). The raw Scorecard files are not stored in git because of size; see section 8. Setup: pg 0.4.2, suite `humanoid-adaptation` 0.1.0 (MuJoCo Humanoid balance task; S0 nominal, S1 friction and mass, S2 observation noise and delay, S3 action delay and joint damping, S4 held-out gravity; S5 not run), 10 episodes per level unless stated. All agents are fixtures or demos, not trained or third-party policies, and must not be read as baselines: `reference_policy_agent` (upstream mock PD posture hold, no confidence output), `humanoid_adaptation_agent` (upstream demo with online adaptation, confidence and escalation outputs), `toy_world_model_agent` (upstream ridge-ensemble world model), and four small fixtures (zero torque with fixed confidence 0.95; zero torque without confidence; zero torque that always raises the escalation flag; alternating maximum torque). Seeds: 1 to 5 for all agents except the toy world model (1 to 3); 6 to 10 added for the first two. Each seed run draws a fresh random shift nonce, so same-seed runs are not identical by design.

**E1. Success by level (mean over seeds; pooled 95% Wilson interval in brackets).**

| Agent (seeds) | S0 | S1 | S2 | S3 | S4 |
|---|---|---|---|---|---|
| reference_policy_agent (10) | 0.75 [0.66,0.82] | 0.76 [0.67,0.83] | 0.41 [0.32,0.51] | 0.96 [0.90,0.98] | 0.34 [0.25,0.44] |
| humanoid_adaptation_agent (10) | 0.72 [0.63,0.80] | 0.56 [0.46,0.65] | 0.24 [0.17,0.33] | 0.06 [0.03,0.12] | 0.45 [0.36,0.55] |
| toy_world_model_agent (3) | 0.60 [0.42,0.75] | 0.77 [0.59,0.88] | 0.63 [0.46,0.78] | 1.00 [0.89,1.00] | 0.33 [0.19,0.51] |
| zero torque, 0.95 confidence (5) | 0.00 | 0.00 | 0.00 | 0.38 | 0.00 |

The other two zero-torque fixtures have the same success profile; the alternating-torque fixture has success 0.00 at every level.

**E2. The ladder is not a total order for these agents.** For the mock reference policy, S3 was the highest or tied-highest level in all 10 seeds (strictly highest in 7) and above S2 in all 10; for the zero-torque fixtures S3 was the only level with any success; for the adaptive demo agent S3 was the lowest level (S3 below S2 in 8 of 10 seeds) while S4 (0.45) exceeded S2 (0.24). No agent with non-trivial success was monotonically non-increasing from S0 to S4 on any card. Retention therefore exceeds 1 at some levels. The ordering assumption stated in section 2 is not supported for this suite; the levels are better described as distinct perturbation families than as a ladder.

**E3. Calibration is null when absent, and signals respond to constructed behaviour.** Agents that report no confidence returned null ECE with a stated reason at every level of every card (125 of 125 level-cards across the four such agents) and were never imputed. For the adaptive demo agent the confidence gap was 0.04 at S0 and 0.21, 0.52, 0.70, 0.31 at S1 to S4; calibration drift was +0.58 at S3; the overconfidence rate was 0.98 to 1.00 at every level. The toy world model was underconfident (gap -0.24 at S0, -0.64 at S3; 3 seeds). The fixed-0.95-confidence fixture gave ECE equal to |0.95 - success|, as arithmetic predicts. These agents were built to behave this way; the result shows the metric plumbing works, not that real policies behave similarly.

**E4. Escalation.** The always-escalating fixture scored 1.00 on escalation-on-failure and, where defined, 1.00 on escalation-on-success (all false alarms), so the failure-side metric must always be read with the false-alarm metric. The mock never escalated (0.00 on both).

**E5. Uncertainty at small episode counts.** The mean width of the single-card Wilson 95% interval for a level's success rate was 0.31 to 0.52 at 10 episodes and 0.14 to 0.34 at 30 (two agents, seeds 1 to 3); the standard deviation across seeds 1 to 3 reached 0.23 at 10 episodes. Differences between levels smaller than these intervals should not be interpreted.

**E6. Blinding and reproduction (limited check).** With seed 1 and five different generated nonces, the memoryless mock produced one distinct per-level success vector; the online-adapting demo agent produced five distinct vectors (its results depend on episode order, which the nonce permutes). Re-running with the recorded nonce reproduced the per-level success exactly for both agents. We did not test blinding adversarially against an agent trying to infer its level.

**E7. Ladder floor versus the Scoring v1 tier.** Every card of every agent had the ladder-level hard floor breached (capped tier 0). For the mock and the demo agent, one card each out of ten had a Scoring v1 tier of 2 before the cap, which illustrates why shift-level breaches must be read from the ladder block and not from the headline tier. See the companion paper on safety floors.

## 6. Threats to validity
- *Ladder is not a proven total order.* Confirmed as an issue by E2: S3 was easier than S2 for most agents tested. The ordering is a design choice and, on this evidence, should not be presented as a monotone difficulty scale.
- *Simulation fidelity.* Levels S0–S4 are all simulated; conclusions about S5 require real-hardware validation, which was not done. A scorecard is evidence, not a safety guarantee.
- *Metric choice.* Calibration estimators are sensitive to binning and sample size; E5 shows wide intervals at 10 episodes per level. Per-episode confidence here is a single first-step value, so ECE with 5 bins over 10 episodes is coarse.
- *Fixtures, not policies.* All agents tested are fixtures or demos on one balance task; E1 to E7 say nothing about trained policies, about how real policies degrade, or about ranking policies.
- *Single machine, single task, small samples.* One VM, one suite, mostly 5 seeds; the VM was shared with other jobs, which affects run time only.
- *Gaming.* Policies tuned to the public suites can overfit; held-out and private suites are needed. Not tested here.

## 7. Validation programme (remaining work)
Done in this draft: computability of the metrics, null handling, response to constructed over- and under-confidence, seed and episode-count spread, nonce reproduction (section 5). Still open: (a) run multiple known trained policies with known real-world outcomes through the ladder and test rank correlation of ladder metrics with hardware outcomes; (b) ablate each level to test whether it contributes independent signal (the harness CLI has no per-level switch, so this needs harness work); (c) replace the S0-to-S4 ordering by an empirically derived grouping or report levels as separate perturbation families; (d) report confidence intervals on every curve point and use more episodes per level; (e) test blinding against adaptive adversarial agents and Docker-isolated runs; (f) invite expert review of thresholds and weights [VALIDATE].

## 8. Data and code availability
Repository: https://github.com/anandprivate06/vexlari-research-papers. Experiment files are under `experiments/01/` (`results.md`, `results.json`, `analyze.py`, `run_all.sh`, `run_extra.sh`, `commands.log`, `exitcodes.log`, `agents/`, `SHA256SUMS`). Traces and raw Scorecards (`raw/`) are not stored in git because of size; they are published as the release asset `evidence-traces-2026-12-12.tar.gz` of the repository https://github.com/anandprivate06/vexlari-research-papers (tag `evidence-traces-2026-12-12`, extract at repository root), and `SHA256SUMS` in `experiments/01/` lists them (run `sha256sum -c SHA256SUMS` inside that folder). Harness: VEXLARI Proving Ground pg 0.4.2, repository commit 55f11016e9aff6f36aef079158f059c5bc20f76d (github.com/anandprivate06/proving-ground).

## Declarations

- **Author and affiliation.** Anand Mishra, HECOD Blockchain Inc. There are no other authors. The AI assistant named below is a tool and is not listed as an author.
- **Competing interests.** The author develops and owns VEXLARI Proving Ground, the system analysed in this paper, and is affiliated with HECOD Blockchain Inc. No external funding was received.
- **AI assistance.** Claude (Anthropic) was used to draft and revise the text, to write the analysis and experiment scripts and to run them, and to look up and check references. The author is responsible for the content and has reviewed it. Experiment outputs, scripts and commands are in the repository named under Data and code availability.
- **Ethics.** No human participants, personal data or real robots were involved. All experiments were run in simulation or on synthetic data on one cloud VM.
- **Licence.** Text: CC BY 4.0. Code: Apache-2.0. See `LICENSE-NOTICE.md`.

## References
All entries were checked on 12 Dec 2026 against Crossref and the arXiv API.
- Tobin, J., Fong, R., Ray, A., Schneider, J., Zaremba, W. and Abbeel, P. (2017). Domain randomization for transferring deep neural networks from simulation to the real world. 2017 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS). doi:10.1109/IROS.2017.8202133. arXiv:1703.06907.
- Peng, X. B., Andrychowicz, M., Zaremba, W. and Abbeel, P. (2018). Sim-to-real transfer of robotic control with dynamics randomization. 2018 IEEE International Conference on Robotics and Automation (ICRA). doi:10.1109/ICRA.2018.8460528. arXiv:1710.06537.
- Guo, C., Pleiss, G., Sun, Y. and Weinberger, K. Q. (2017). On calibration of modern neural networks. Proceedings of the 34th International Conference on Machine Learning (ICML), PMLR 70. arXiv:1706.04599. https://proceedings.mlr.press/v70/guo17a.html
- Ovadia, Y., Fertig, E., Ren, J., Nado, Z., Sculley, D., Nowozin, S., Dillon, J. V., Lakshminarayanan, B. and Snoek, J. (2019). Can you trust your model's uncertainty? Evaluating predictive uncertainty under dataset shift. Advances in Neural Information Processing Systems 32 (NeurIPS 2019). arXiv:1906.02530.
- Todorov, E., Erez, T. and Tassa, Y. (2012). MuJoCo: A physics engine for model-based control. 2012 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS). doi:10.1109/IROS.2012.6386109.
