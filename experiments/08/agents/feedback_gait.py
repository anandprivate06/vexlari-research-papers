"""Experiment-local agent for paper 08: the reference open-loop gait plus a proportional
feedback term on the joint-position observations, so that encoder faults can matter.
Not a good controller; a probe whose only purpose is to read its observations."""
import math
DT = 0.05
FREQ = 1.0
HIP, ANKLE = 0.6, 0.6
LEG_PHASE = (0.0, 1.5 * math.pi, 0.0, 1.5 * math.pi)
ANKLE_LAG = -0.5 * math.pi
KP = 0.1
# action order hip_4, ankle_4, hip_1, ankle_1, hip_2, ankle_2, hip_3, ankle_3
# -> Ant-v5 observation index of that joint's position (qpos[7:15] sit at obs[5:13])
OBS_IDX = (11, 12, 5, 6, 7, 8, 9, 10)
_t = 0

def reset(seed):
    global _t
    _t = 0

def act(obs):
    global _t
    phase = 2 * math.pi * FREQ * _t * DT
    _t += 1
    base = []
    for leg in LEG_PHASE:
        base.append(HIP * math.sin(phase + leg))
        base.append(ANKLE * math.sin(phase + leg + ANKLE_LAG))
    out = []
    for i, b in enumerate(base):
        q = obs[OBS_IDX[i]]
        out.append(max(-1.0, min(1.0, b + KP * (0.5 * b - q))))
    return out
