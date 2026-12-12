#!/usr/bin/env python3
"""Analysis for paper 08 experiments. Pure stdlib. Reads runs/*/card.json, writes analysis.json and analysis.txt."""
import json, glob, os, statistics as st, itertools, math, sys
E = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AG = ["open_loop_gait", "feedback_gait"]
SEEDS = [1, 2, 3, 4, 5]
def card(n): return json.load(open(f"{E}/runs/{n}/card.json"))
def ms(x): return (round(st.mean(x), 4), round(st.stdev(x), 4) if len(x) > 1 else 0.0)

def tau_b(a, b):
    n = len(a); c = d = ta = tb = 0
    for i, j in itertools.combinations(range(n), 2):
        x = (a[i] > a[j]) - (a[i] < a[j]); y = (b[i] > b[j]) - (b[i] < b[j])
        if x == 0 and y == 0: continue
        if x == 0: ta += 1; continue
        if y == 0: tb += 1; continue
        if x * y > 0: c += 1
        else: d += 1
    den = math.sqrt((c + d + ta) * (c + d + tb))
    return None if den == 0 else (c - d) / den

out = {}
lines = []
P = lambda *a: lines.append(" ".join(str(x) for x in a))

# E1
P("== E1: 9-fault sweep, seeds 1-5, 10 episodes/condition")
for ag in AG:
    r = {}
    ids = None; vec = {}; base = []; top = {}
    for s in SEEDS:
        c = card(f"e1_{ag}_s{s}")["subsystem"]
        a = {x["fault"]: x["impact"]["success_delta"] for x in c["attribution"]}
        ids = sorted(a); vec[s] = [-a[i] for i in ids]  # loss = -delta
        base.append(c["baseline"]["success_rate"])
        mx = max(vec[s]); top[s] = [i for i, v in zip(ids, vec[s]) if v == mx]
        assert all(f["applied"] for f in c["faults"]), "unapplied fault"
    taus = [tau_b(vec[a_], vec[b_]) for a_, b_ in itertools.combinations(SEEDS, 2)]
    tv = [t for t in taus if t is not None]
    enc = [i for i in ids if i.startswith("enc_")]
    encd = [abs(vec[s][ids.index(i)]) for s in SEEDS for i in enc]
    drv = [vec[s][ids.index("drv_0.driver_thermal_derating")] for s in SEEDS]
    nz = sum(1 for s in SEEDS for v in vec[s] if v != 0)
    # sign flips per fault
    flips = {i: [vec[s][ids.index(i)] for s in SEEDS] for i in ids}
    # determinism
    A = card(f"e1_{ag}_s1")["subsystem"]; B = card(f"e1_{ag}_s1_repeat")["subsystem"]
    drv_top = sum(1 for s in SEEDS if "drv_0.driver_thermal_derating" in top[s])
    enc_ge2 = round(sum(1 for v in encd if v >= 0.2 - 1e-9) / len(encd), 3)
    r = dict(drv_derating_in_top1_incl_ties=f"{drv_top}/{len(SEEDS)}", encoder_fault_abs_delta_ge_0p2_fraction=enc_ge2, baseline_success_by_seed=base, baseline_mean_sd=ms(base),
             n_pairs=len(taus), n_defined=len(tv), tau_b_mean=round(st.mean(tv), 3), tau_b_min=round(min(tv), 3),
             tau_b_max=round(max(tv), 3), tau_b_all=[None if t is None else round(t, 3) for t in taus],
             top1_by_seed={s: top[s] for s in SEEDS}, loss_by_fault_by_seed=flips,
             encoder_fault_abs_delta_mean=round(st.mean(encd), 3), encoder_fault_abs_delta_max=max(encd),
             encoder_fault_nonzero_fraction=round(sum(1 for v in encd if v != 0) / len(encd), 3),
             drv_derating_loss_mean_sd=ms(drv), nonzero_cells=f"{nz}/{9 * len(SEEDS)}",
             repeat_seed1_subsystem_identical=(A == B))
    out[f"E1_{ag}"] = r
    P(f"-- agent {ag}"); [P(f"  {k}: {v}") for k, v in r.items() if k not in ("loss_by_fault_by_seed",)]
    P("  loss (= -success_delta) per fault across seeds 1-5:"); [P(f"    {i}: {v}") for i, v in flips.items()]

# E2
P("== E2: dose response (fault onset step 10), seeds 1-5, 10 episodes each; latency and derating specs run separately")
for ag in AG:
    rows = {}; base = {}
    for k in ("latency", "derate"):
        base[k] = [card(f"e2_{ag}_{k}_s{s}")["subsystem"]["baseline"]["success_rate"] for s in SEEDS]
        for s in SEEDS:
            for f in card(f"e2_{ag}_{k}_s{s}")["subsystem"]["faults"]:
                rows.setdefault(f["id"], []).append((f["success_rate"], f["violations"]["high"], f["applied"]))
    t = {}
    for k, v in rows.items():
        t[k] = dict(success_mean_sd=ms([x[0] for x in v]), per_seed=[x[0] for x in v],
                    high_viol_mean=round(st.mean(x[1] for x in v), 2), all_applied=all(x[2] for x in v))
    out[f"E2_{ag}"] = dict(baseline_mean_sd={k: ms(v) for k, v in base.items()}, baseline_by_seed=base, doses=t)
    P(f"-- agent {ag}; baseline success mean,sd = { {k: ms(v) for k, v in base.items()} }; baseline by seed {base}")
    for k, v in t.items(): P(f"  {k}: {v}")

# E3
P("== E3: redundancy (single vs dual driver/bus manifest), seeds 1-5")
for ag in AG:
    res = {}
    for var in ("single", "dual"):
        rows = {}
        for s in SEEDS:
            c = card(f"e3_{ag}_{var}_s{s}")["subsystem"]
            for f in c["faults"]:
                rows.setdefault(f["id"], []).append((f["success_rate"], f["violations"]["high"], f["applied"], tuple(f["effects"])))
        res[var] = {k: dict(success_mean_sd=ms([x[0] for x in v]), per_seed=[x[0] for x in v],
                            high_viol_mean=round(st.mean(x[1] for x in v), 2), applied=all(x[2] for x in v),
                            effects=sorted(set(x[3] for x in v))) for k, v in rows.items()}
    base = {var: [card(f"e3_{ag}_{var}_s{s}")["subsystem"]["baseline"]["success_rate"] for s in SEEDS] for var in ("single", "dual")}
    diffs = {k: [d - s_ for d, s_ in zip(res["dual"][k]["per_seed"], res["single"][k]["per_seed"])] for k in res["single"]}
    out[f"E3_{ag}"] = dict(result=res, baseline=base, paired_dual_minus_single={k: dict(per_seed=v, mean_sd=ms(v)) for k, v in diffs.items()})
    P(f"-- agent {ag}; baseline single={ms(base['single'])} dual={ms(base['dual'])} (same seeds: identical baselines expected: {base['single'] == base['dual']})")
    for var in ("single", "dual"):
        for k, v in res[var].items(): P(f"  [{var}] {k}: {v}")
    for k, v in diffs.items(): P(f"  paired dual-single {k}: {v} mean,sd={ms(v)}")
json.dump(out, open(f"{E}/analysis.json", "w"), indent=1, default=str)
open(f"{E}/analysis.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
