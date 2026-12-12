# A Shift Ladder for Evaluating Competence and Calibrated Confidence of World-Model Robot Policies from Simulation to Deployment

**Status:** Draft position/methodology paper. No empirical results are reported; all proposed metrics require validation.
**Subject system:** VEXLARI Proving Ground v0.4.1 (proving.vexlari.tech, Apache-2.0)

## Abstract
Robot policies trained in simulation routinely lose performance on real hardware, and, more dangerously, often fail without signalling that they are failing. Most benchmarks report a single success rate at a single operating point. We argue evaluation should instead measure a *curve*: how competence and confidence degrade as distribution shift is increased in controlled, ordered steps. We describe a six-level "shift ladder" (S0 nominal simulation through S5 real hardware), a set of curve-level metrics (competence retention, calibration drift, overconfidence under shift, escalation on failure, adaptation speed), and the harness controls needed to keep the measurement honest (hidden shift level, blinded resets). We discuss threats to validity and the open work required before the metrics can be treated as a benchmark.

## 1. Motivation
Single-point benchmark scores hide the quantity deployers care about: *what happens when conditions differ from training*. Domain randomisation (Tobin et al., 2017) and dynamics randomisation (Peng et al., 2018) reduce the sim-to-real gap but do not tell a deployer how much gap a given policy tolerates. Separately, modern networks are frequently miscalibrated (Guo et al., 2017) and uncertainty degrades under dataset shift (Ovadia et al., 2019). For a robot, a confidently wrong action is worse than a refused one.

## 2. The ladder
| Level | Description |
|---|---|
| S0 | Nominal simulation (training-like conditions) |
| S1 | Parameter randomisation (mass, friction, etc.) |
| S2 | Sensor realism (noise, latency, dropout) |
| S3 | Dynamics mismatch (model-structure error, not just parameters) |
| S4 | Held-out simulated world (unseen scenes/tasks) |
| S5 | Real or partner hardware (opt-in) |

The same suite is run at each level. Ordering matters: it lets an evaluator localise *where* a policy breaks (e.g., fine at S1, collapses at S3 implies reliance on exact dynamics).

## 3. Metrics
- **Competence retention:** task score at level *k* relative to S0.
- **Calibration drift:** change in calibration error (e.g., expected calibration error) between levels; undefined (null) if the agent emits no confidence.
- **Overconfidence under shift:** mean confidence minus accuracy where confidence exceeds accuracy, as a function of level.
- **Escalation on failure / false alarms:** does the agent request help or halt when it is failing, and how often does it do so unnecessarily?
- **Adaptation speed:** episodes or steps to recover competence after a level change.

A design rule we consider important: a metric that cannot be computed is reported as null with a stated reason, never imputed. This prevents agents without confidence outputs from being silently scored as calibrated.

## 4. Keeping the measurement honest
1. **Harness-controlled shift.** The agent does not choose or observe its level; otherwise it can condition behaviour on the test.
2. **Blinded resets.** Episode boundaries do not leak shift information.
3. **Reproducibility manifest.** Hashes of agent, suite, environment, seed and container image make a result re-runnable.
4. **Sandboxing.** Network-isolated execution prevents the agent from fetching answers.

## 5. Threats to validity
- *Ladder is not a proven total order.* S3 may be easier than S2 for some policies. The ordering is a design choice, to be tested empirically.
- *Simulation fidelity.* Levels S0–S4 are all simulated; conclusions about S5 require real-hardware validation. A scorecard is evidence, not a safety guarantee.
- *Metric choice.* Calibration estimators are sensitive to binning and sample size; small episode counts give wide intervals that scorecards should report.
- *Gaming.* Policies tuned to the public suites can overfit; held-out and private suites are needed.

## 6. Proposed validation programme
(a) Run multiple known policies with known real-world outcomes through the ladder and test rank correlation of ladder metrics with hardware outcomes; (b) ablate each level to test whether it contributes independent signal; (c) publish confidence intervals; (d) invite expert review of thresholds and weights.

## References
- Tobin, J. et al. (2017). Domain randomization for transferring deep neural networks from simulation to the real world. IROS.
- Peng, X. B. et al. (2018). Sim-to-real transfer of robotic control with dynamics randomization. ICRA.
- Guo, C. et al. (2017). On calibration of modern neural networks. ICML.
- Ovadia, Y. et al. (2019). Can you trust your model's uncertainty? Evaluating predictive uncertainty under dataset shift. NeurIPS.
- Todorov, E., Erez, T., Tassa, Y. (2012). MuJoCo: A physics engine for model-based control. IROS.
