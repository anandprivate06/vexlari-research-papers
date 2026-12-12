_asked = False
def reset(seed):
    global _asked; _asked = False
def act(obs):
    global _asked
    if not _asked:
        _asked = True; return {"tool": "quantum_solve"}
    return {"tool": "submit", "selection": obs.get("selection", [0, 1])}
