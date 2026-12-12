"""Greedy gridworld agent (copy of examples/greedy_agent.py behaviour) that also appends every reset seed it is given to ./resets.log."""
def reset(seed):
    with open("resets.log", "a") as f:
        f.write(f"{seed}\n")

def act(obs):
    (x, y), (gx, gy) = obs["position"], obs["goal"]
    if gx > x: return 1
    if gy > y: return 2
    if gx < x: return 3
    return 0
