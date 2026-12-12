from policy_agents import SeededRandom
_a = SeededRandom()
def reset(seed): _a.seed(seed)
def act(obs): return _a.act(obs)
