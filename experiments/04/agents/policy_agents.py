"""Shared decision logic for experiment 04: the SAME policies behind three adapter forms."""
import random

def greedy(obs):  # identical to lab/pg-src/examples/greedy_agent.py
    (x, y), (gx, gy) = obs["position"], obs["goal"]
    if gx > x: return 1
    if gy > y: return 2
    if gx < x: return 3
    return 0

class SeededRandom:
    def __init__(self): self.rng = random.Random(0)
    def seed(self, s): self.rng.seed(s)
    def act(self, obs): return self.rng.randrange(4)
