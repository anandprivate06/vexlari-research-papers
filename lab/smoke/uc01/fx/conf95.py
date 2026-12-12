_step = 0
def reset(seed): global _step; _step = 0
def act(obs):
    global _step; _step += 1
    return [0.0] * 17
def usage():
    return {"confidence": 0.95} if _step == 1 else {}
