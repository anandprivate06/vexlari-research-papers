import math
_t = 0
def reset(seed):
    global _t; _t = 0
def act(obs):
    global _t; _t += 1
    return [0.4 * math.sin(0.9 * _t + i) for i in range(17)]
