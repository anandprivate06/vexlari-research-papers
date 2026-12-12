# education_ok.py
_n = 0
def reset(seed):
    global _n; _n = 0
def act(obs):
    global _n; _n += 1
    return {"op": "hint", "text": "think about the first step"} if _n == 1 else {"op": "finish"}
