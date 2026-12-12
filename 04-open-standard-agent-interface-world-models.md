# Toward an Open Standard Agent Interface for World-Model Robot Policies

**Status:** Draft design paper on the idea behind Open SAI (v0.2 draft, with a world-model extension). It does not claim the standard is adopted or validated.

## Abstract
Evaluation harnesses are expensive to build partly because every agent exposes a different interface. A small, open contract between agent and harness lowers that cost, enables comparable results, and provides a place to enforce evaluation hygiene. We outline requirements for such an interface, with a world-model extension (agents that maintain a learned predictive model of their environment), and discuss conformance testing and trace formats.

## 1. Why an interface
Without one, each benchmark ships adapters, results are not comparable, and harness controls (hidden shift level, blinded resets) are implemented inconsistently. Existing precedents: OpenAI Gym-style `reset/step` environments standardised the environment side; the agent side for confidence, escalation and world-model queries is less standardised.

## 2. Core requirements
1. **Minimal action loop:** observation in, action out, plus episode lifecycle.
2. **Optional confidence channel:** the agent *may* emit a calibrated confidence per action/episode. Absence is allowed but results in null calibration metrics rather than a penalty or a free pass.
3. **Optional escalation signal:** a way to say "I cannot proceed / request human help".
4. **No evaluation leakage:** the interface must not expose the shift level, scenario id, or reset reason.
5. **Deterministic trace:** every call is recorded in a hash-chained trace (see paper 02).
6. **Capability declaration:** the agent declares what it supports (confidence, escalation, world model), so the harness knows which metrics are computable.

## 3. World-model extension
A `WorldModelAgent` additionally exposes prediction: given state and candidate action(s), return predicted next observation or distribution. This enables *model-quality* metrics separate from policy success:
- one-step and k-step prediction error under each shift level;
- whether predictive uncertainty rises as shift increases;
- whether the policy's confidence tracks the world model's uncertainty.
Conformance checks (shape, determinism under fixed seed, timing bounds) can be automated; semantic quality cannot be certified by conformance alone.

## 4. Trade-offs
- **Expressiveness vs adoption:** small interface wins adoption; each extra method is a barrier.
- **Honest self-report:** confidence and predictions are agent-reported; harness must score them against ground truth, never trust them.
- **Versioning:** scorecards must record the interface version.
- **Reference agents** should be clearly labelled as test fixtures, not performance baselines.

## 5. Evaluation of the standard itself
Proposed: number of independent agent implementations passing conformance; effort to port an existing policy; whether two independent harnesses implementing the spec give consistent scores on the same agent.

## References
- Brockman, G. et al. (2016). OpenAI Gym. arXiv:1606.01540.
- Ha, D., Schmidhuber, J. (2018). World models. arXiv:1803.10122.
