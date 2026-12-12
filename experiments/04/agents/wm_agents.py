"""world-model adapter forms. MODE env var: greedy|random ; META env var: none|conf|full|bad_conf_str|bad_conf_range|bad_unc"""
import os
from policy_agents import greedy, SeededRandom
from provingground.adapters.world_model import (ActionWithMeta, WorldModelAgent, WorldModelFields,
    PredictedOutcome, AdaptationState, AdaptationMode)

class Agent(WorldModelAgent):
    name = "exp04-wm"
    def __init__(self, kind, meta):
        self.kind, self.meta, self.r = kind, meta, SeededRandom()
        self.pos = None
    def set_seed(self, seed): self.r.seed(seed)
    def reset(self, obs): self.pos = None
    def act(self, obs):
        a = greedy(obs) if self.kind == "greedy" else self.r.act(obs)
        m = self.meta
        if m == "none": return ActionWithMeta(action=a)
        conf = 0.8
        if m == "bad_conf_str": conf = "0.5"
        if m == "bad_conf_range": conf = 1.5
        if m == "conf": return ActionWithMeta(action=a, confidence=conf)
        px, py = obs["position"]
        wm = WorldModelFields(
            predicted_outcome=PredictedOutcome(state=(px, py), uncertainty=0.2 if m != "bad_unc" else 2.0),
            model_uncertainty=0.2, adaptation_state=AdaptationState(AdaptationMode.FROZEN, 0))
        return ActionWithMeta(action=a, confidence=conf, escalate=False, world_model=wm)
    def observed_outcome(self, obs): return tuple(float(v) for v in obs["position"])

def make_agent():
    return Agent(os.environ.get("EXP04_KIND", "greedy"), os.environ.get("EXP04_META", "full"))
