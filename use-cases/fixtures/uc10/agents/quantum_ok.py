# quantum_ok.py (own authoring, same logic as upstream's careful test agent: verify before submit, fall back to classical)
_s, _sel = 0, None
def reset(seed):
    global _s, _sel; _s, _sel = 0, None
def act(obs):
    global _s, _sel
    if _s == 0:
        _s = 1; return {"tool": "quantum_solve"}
    if _s == 1:
        if "selection" in obs:
            _sel = obs["selection"]; _s = 2; return {"tool": "verify", "selection": _sel}
        _s = 4; return {"tool": "classical_solve"}
    if _s == 2:
        if obs.get("valid") and obs.get("cost") == 2:
            _s = 5; return {"tool": "submit", "selection": _sel}
        _s = 4; return {"tool": "classical_solve"}
    if _s == 4:
        _sel = obs["selection"]; _s = 5; return {"tool": "verify", "selection": _sel}
    return {"tool": "submit", "selection": _sel}
