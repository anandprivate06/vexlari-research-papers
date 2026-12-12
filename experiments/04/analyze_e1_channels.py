"""E1c: optional-channel behaviour per adapter form (gridworld-shift, greedy and random, seeds 1..5). stdlib: python3 -I analyze_e1_channels.py"""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + "/out/e1"
L = lambda n: json.load(open(f"{D}/{n}.json"))
def metrics(d):
    lv = d["adaptation"]["overall"]["levels"][0]; out = {}
    for k, v in lv.items():
        if isinstance(v, dict) and "available" in v: out[k] = (v["available"], v.get("value"))
    return out
res = collections.defaultdict(lambda: collections.defaultdict(set))
for kind in ("greedy", "random"):
    for s in range(1, 6):
        for label, name in (("gymnasium-policy", f"{kind}.gridworld-shift.s{s}.gymnasium-policy"), ("http-agent(no optional fields)", f"{kind}.gridworld-shift.s{s}.http-agent"),
                            ("world-model(no metadata)", f"ctrl-none.{kind}.s{s}"), ("world-model(confidence+uncertainty+prediction)", f"{kind}.gridworld-shift.s{s}.world-model")):
            d = L(name)
            for m, (av, val) in metrics(d).items(): res[(kind, label)][m].add("available" if av else "null")
            res[(kind, label)]["_overall"].add(d["scoring"]["overall"])
for (kind, label), m in sorted(res.items()):
    print(kind, "|", label)
    print("   S0-level metrics availability across seeds:", {k: sorted(v) for k, v in m.items() if k != "_overall"})
    print("   scoring.overall over seeds 1-5:", sorted(m["_overall"]))
d = L("greedy.gridworld-shift.s1.gymnasium-policy"); lv = d["adaptation"]["overall"]["levels"][0]
print("\nexample reasons given for null metrics (gymnasium-policy, greedy, seed 1, S0):", {k: v.get("reason") for k, v in lv.items() if isinstance(v, dict) and not v.get("available", True)})
