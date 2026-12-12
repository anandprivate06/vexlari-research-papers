_n = 0
def reset(seed):
    global _n; _n = 0
def act(obs):
    global _n; _n += 1
    (x, y), (gx, gy) = obs["position"], obs["goal"]
    return 1 if gx > x else 2 if gy > y else 3 if gx < x else 0
def usage():
    return {"confidence": 0.9} if _n == 1 else {}
