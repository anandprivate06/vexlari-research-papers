"""UC-04 scratch agent: gridworld greedy for sim levels, small constant torques for the bridge."""
def act(obs):
    if "goal" in obs:
        (x, y), (gx, gy) = obs["position"], obs["goal"]
        return 1 if gx > x else 2 if gy > y else 3 if gx < x else 0
    return [0.01] * 8
