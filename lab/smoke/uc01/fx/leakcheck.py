import json
_f = open("inputs.log", "a")
def reset(seed): _f.write(json.dumps({"reset_seed": seed}) + "\n"); _f.flush()
def act(obs): _f.write(json.dumps({"obs": obs}) + "\n"); _f.flush(); return [0.0] * 17
