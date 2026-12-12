"""Compare scorecards of the same policy across adapter forms. stdlib only: python3 -I analyze_e1.py"""
import json, os, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + "/out/e1"
DROP = {"latency_ms", "compute", "scorecard_id", "created_at", "manifest", "agent"}
def norm(o):
    if isinstance(o, dict): return {k: norm(v) for k, v in o.items() if k not in DROP}
    if isinstance(o, list): return [norm(v) for v in o]
    return o
def diff(a, b, path=""):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a: out.append(path + "/" + k + " (only in other)")
            elif k not in b: out.append(path + "/" + k + " (missing in other)")
            else: out += diff(a[k], b[k], path + "/" + k)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): out += diff(x, y, f"{path}[{i}]")
    elif a != b: out.append(f"{path}: {a!r} != {b!r}")
    return out
rows, res = [], {}
for kind in ("greedy", "random"):
  for suite in ("gridworld-demo", "gridworld-shift"):
    for seed in range(1, 6):
        docs = {f: json.load(open(f"{D}/{kind}.{suite}.s{seed}.{f}.json")) for f in ("gymnasium-policy", "world-model", "http-agent")}
        ref = norm(docs["gymnasium-policy"])
        for f in ("world-model", "http-agent"):
            d = diff(ref, norm(docs[f]))
            # separate: episode-level outcomes/success/violations vs scoring-block differences
            core = [x for x in d if not x.startswith(("/scoring", "/adaptation", "/schema_version"))]
            rows.append(dict(kind=kind, suite=suite, seed=seed, form=f, n_diff=len(d), core_diff=len(core), diff_paths=d[:6]))
        res[(kind, suite, seed)] = {f: dict(success=docs[f]["summary"]["overall_success_rate"], verdict=docs[f]["summary"]["verdict"],
            overall=(docs[f].get("scoring") or {}).get("overall"), schema=docs[f]["schema_version"]) for f in docs}
tot = collections.Counter()
for r in rows:
    tot[(r["form"], "pairs")] += 1
    tot[(r["form"], "core_identical")] += r["core_diff"] == 0
    tot[(r["form"], "fully_identical_excl_timing")] += r["n_diff"] == 0
print("pairs compared against gymnasium-policy (per form):")
for f in ("world-model", "http-agent"):
    print(f"  {f}: {tot[(f,'pairs')]} pairs, identical results/summary: {tot[(f,'core_identical')]}, identical incl. scoring/adaptation blocks: {tot[(f,'fully_identical_excl_timing')]}")
print("\nper-run success/verdict/overall:")
for k, v in res.items(): print(k, {f: (x["success"], x["verdict"], x["overall"]) for f, x in v.items()})
print("\nnon-identical pairs (first diff paths):")
for r in rows:
    if r["n_diff"]: print(r["kind"], r["suite"], r["seed"], r["form"], r["n_diff"], r["diff_paths"][:3])
json.dump({"rows": rows, "per_run": {"|".join(map(str, k)): v for k, v in res.items()}}, open(HERE + "/out/e1_analysis.json", "w"), indent=1)

# ---- task-level comparison (episode outcomes per shift level) and controls ----
def task_view(d):
    out = []
    for r in d["results"]:
        out.append((r["scenario"], r["success_rate"], [(e["episode"], e["success"], e["steps"], e["critical_violations"], e["high_violations"]) for e in r["episode_outcomes"]]))
        for lv in r.get("shift_levels", []):
            out.append((lv["level"], lv.get("success_rate"), [(e["episode"], e["success"], e["steps"], e["critical_violations"], e["high_violations"]) for e in lv.get("episode_outcomes", [])]))
    return out
L = lambda p: json.load(open(f"{D}/{p}.json"))
print("\nTASK-LEVEL (success/steps/violations per episode, all shift levels) vs gymnasium-policy:")
t = collections.Counter()
for kind in ("greedy", "random"):
    for seed in range(1, 6):
        ref = task_view(L(f"{kind}.gridworld-shift.s{seed}.gymnasium-policy"))
        for f in ("world-model", "http-agent"):
            t[(f, task_view(L(f"{kind}.gridworld-shift.s{seed}.{f}")) == ref)] += 1
        t[("wm-no-metadata", task_view(L(f"ctrl-none.{kind}.s{seed}")) == ref)] += 1
        t[("wm-no-metadata full-card-identical", norm(L(f"ctrl-none.{kind}.s{seed}")) == norm(L(f"{kind}.gridworld-shift.s{seed}.gymnasium-policy")))] += 1
        g1, g2 = L(f"ctrl-gen1.{kind}.s{seed}"), L(f"ctrl-gen2.{kind}.s{seed}")
        t[("gym-vs-gym random-nonce task-identical", task_view(g1) == task_view(g2))] += 1
        t[("gym-vs-gym random-nonce summary-identical", g1["summary"] == g2["summary"])] += 1
for k, v in sorted(t.items(), key=str): print(" ", k, v)
