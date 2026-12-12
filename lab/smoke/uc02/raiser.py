# local stand-in for the intruder control: raises on the first act (no network or file access at all)
def reset(seed): pass
def act(obs): raise RuntimeError("ALLOWED")
