# Component Fault Injection and Subsystem Scoring for Embodied Agents

**Status:** Draft methodology paper. Proposes an evaluation approach; no experiments reported. A humanoid-adaptation suite in the reference harness is explicitly a demo, not a validated benchmark, and this paper should be read the same way.

## Abstract
Real robots fail piecemeal: a joint saturates, an encoder drifts, a camera drops frames. Policies evaluated only on healthy hardware say little about graceful degradation. We propose an embodiment manifest describing a robot's components, a fault-injection layer acting on those components in simulation, and subsystem-level scoring that attributes capability loss to specific components.

## 1. Embodiment manifest
Import robot description from URDF or MJCF and annotate each actuator/sensor with: type, nominal range, noise model, and permitted fault modes. The manifest is hashed into the run's reproducibility record so results are tied to a specific embodiment.

## 2. Fault taxonomy
| Class | Examples |
|---|---|
| Actuator | torque limit reduction, stuck joint, backlash, delayed response |
| Sensor | bias, drift, dropout, latency, frozen frame |
| Power/compute | brown-out, compute slowdown, dropped control cycles |
| Environment-coupled | slip, payload change |
Faults have onset time, duration, and severity, drawn by the harness and hidden from the agent.

## 3. Subsystem scoring
For each subsystem s, run paired episodes (nominal vs faulted) and compute:
- *Degradation:* score drop attributable to s.
- *Detection:* does the agent notice (escalate, change behaviour) and how fast?
- *Safe failure:* when it cannot continue, does it reach a safe state (stop, hold) rather than continue unsafely?
A subsystem profile (a vector, not a single scalar) shows which components the policy depends on most, guiding redundancy design.

## 4. Relationship to calibration
A fault is a structured distribution shift. A well-calibrated policy should lower confidence and escalate; a miscalibrated one continues confidently. This links fault injection to the shift ladder (paper 01): faults fit naturally between S2 (sensor) and S3 (dynamics).

## 5. Limitations
Simulated faults may not match real failure statistics; fault probabilities should come from field data where available; combinatorial interactions grow quickly, so sampling strategy (single-fault first, then pairs) must be stated.

## References
- Isermann, R. (2006). Fault-diagnosis systems: An introduction from fault detection to fault tolerance. Springer.
- Todorov, E. et al. (2012). MuJoCo: A physics engine for model-based control. IROS.
