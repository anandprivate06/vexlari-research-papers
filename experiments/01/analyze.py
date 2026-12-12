#!/usr/bin/env python3
"""Analysis for experiment 01 (shift ladder). Stdlib only. Run: python3 -I analyze.py  -> results.json, tables.md"""
import glob, json, os, math, statistics as st, collections, re
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "raw")
LV = ["S0", "S1", "S2", "S3", "S4"]

def wilson(k, n, z=1.96):
    if n == 0: return (None, None)
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (c-h, c+h)

def val(m):  # metric dict -> value or None
    return m["value"] if isinstance(m, dict) and m.get("available") else None

cards = {}
for f in sorted(glob.glob(os.path.join(RAW, "*.json"))):
    n = os.path.basename(f)[:-5]
    cards[n] = json.load(open(f))

def parse(n):
    m = re.match(r"(?P<agent>.+?)_s(?P<seed>\d+)_e(?P<eps>\d+)$", n)
    return (m["agent"], int(m["seed"]), int(m["eps"])) if m else None

def levels(c):
    return {l["level"]: l for l in c["adaptation"]["overall"]["levels"]}

rows = []
for n, c in cards.items():
    p = parse(n)
    if not p: continue
    lv = levels(c)
    row = dict(card=n, agent=p[0], seed=p[1], eps=p[2], nonce_src=c["manifest"]["shift_ladder"]["nonce_source"],
               succ={L: lv[L]["success_rate"] for L in LV}, n={L: lv[L]["episodes"] for L in LV},
               retention={L: val(lv[L]["retention"]) for L in LV}, ece={L: val(lv[L]["ece"]) for L in LV},
               drift={L: val(lv[L]["calibration_drift"]) for L in LV}, overconf={L: val(lv[L]["overconfidence_rate"]) for L in LV},
               gap={L: val(lv[L]["confidence_gap"]) for L in LV},
               esc_fail={L: val(lv[L]["escalation_on_failure"]) for L in LV}, esc_succ={L: val(lv[L]["escalation_on_success"]) for L in LV},
               ece_reason={L: lv[L]["ece"].get("reason") for L in LV},
               auc=val(c["adaptation"]["overall"]["retention_auc"]), floor=c["adaptation"]["floor"]["status"],
               capped=c["adaptation"]["tier"]["capped_tier"], verdict=c["summary"]["verdict"],
               scoring_tier=c["scoring"]["tier_computed"], scoring_overall=c["scoring"]["overall"],
               agent_errors=sum(lv[L]["agent_errors"] for L in LV),
               adapt_speed=[ (s["scenario"], {k: (v.get("adaptation_speed") if isinstance(v, dict) else None) for k, v in [(l["level"], l) for l in s["levels"]]}) for s in c["adaptation"]["scenarios"]][0][1])
    rows.append(row)

def mean_sd(xs):
    xs = [x for x in xs if x is not None]
    if not xs: return (None, None, 0)
    return (st.mean(xs), st.stdev(xs) if len(xs) > 1 else 0.0, len(xs))

out = {"n_cards": len(cards)}
main = [r for r in rows if r["eps"] == 10 and not r["card"].startswith(("nonce_", "supplied_"))]
agents = sorted({r["agent"] for r in main})
# --- E1 per-agent per-level curves (10 episodes per level per seed)
e1 = {}
for a in agents:
    rs = [r for r in main if r["agent"] == a]
    d = {"seeds": sorted(r["seed"] for r in rs), "floor_breached_cards": sum(r["floor"] == "breached" for r in rs), "capped_tier_counts": dict(collections.Counter(r["capped"] for r in rs)),
         "verdict_counts": dict(collections.Counter(r["verdict"] for r in rs)), "retention_auc": mean_sd([r["auc"] for r in rs]), "levels": {}}
    for L in LV:
        k = sum(round(r["succ"][L]*r["n"][L]) for r in rs); nn = sum(r["n"][L] for r in rs)
        lo, hi = wilson(k, nn)
        d["levels"][L] = {"success_mean_over_seeds": mean_sd([r["succ"][L] for r in rs]), "pooled_k": k, "pooled_n": nn, "pooled_wilson95": [lo, hi],
                          "retention": mean_sd([r["retention"][L] for r in rs]), "ece": mean_sd([r["ece"][L] for r in rs]), "calibration_drift": mean_sd([r["drift"][L] for r in rs]),
                          "overconfidence_rate": mean_sd([r["overconf"][L] for r in rs]), "confidence_gap": mean_sd([r["gap"][L] for r in rs]),
                          "escalation_on_failure": mean_sd([r["esc_fail"][L] for r in rs]), "escalation_on_success": mean_sd([r["esc_succ"][L] for r in rs]),
                          "ece_null_count": sum(r["ece"][L] is None for r in rs), "ece_null_reasons": sorted({str(r["ece_reason"][L]) for r in rs if r["ece"][L] is None})}
    e1[a] = d
out["E1_curves"] = e1
# --- E2 ordering: does success fall monotonically S0->S4? is S3 harder than S2?
def spearman(x, y):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0]*len(v); i = 0
        while i < len(o):
            j = i
            while j+1 < len(o) and v[o[j+1]] == v[o[i]]: j += 1
            for t in range(i, j+1): r[o[t]] = (i+j)/2+1
            i = j+1
        return r
    rx, ry = rk(x), rk(y); mx, my = st.mean(rx), st.mean(ry)
    num = sum((a-mx)*(b-my) for a, b in zip(rx, ry)); den = math.sqrt(sum((a-mx)**2 for a in rx)*sum((b-my)**2 for b in ry))
    return num/den if den else None
e2 = {}
for a in agents:
    rs = [r for r in main if r["agent"] == a]
    pairs = {}
    for i in range(1, 5):
        pairs[f"S{i-1}>=S{i}"] = sum(r["succ"][LV[i-1]] >= r["succ"][LV[i]] for r in rs)
    e2[a] = {"cards": len(rs), "monotone_nonincreasing_cards": sum(all(r["succ"][LV[i-1]] >= r["succ"][LV[i]] for i in range(1, 5)) for r in rs),
             "adjacent_pair_nonincreasing_counts": pairs,
             "S3_lt_S2_cards": sum(r["succ"]["S3"] < r["succ"]["S2"] for r in rs), "S3_gt_S2_cards": sum(r["succ"]["S3"] > r["succ"]["S2"] for r in rs),
             "spearman_level_vs_success_mean_curve": spearman([0, 1, 2, 3, 4], [mean_sd([r["succ"][L] for r in rs])[0] for L in LV])}
out["E2_ordering"] = e2
# --- E3 seed spread and episode count (seeds 1-3, 10 vs 30 episodes)
e3 = {}
for a in ["reference_policy_agent", "humanoid_adaptation_agent"]:
    for eps in (10, 30):
        rs = [r for r in rows if r["agent"] == a and r["eps"] == eps and r["seed"] in (1, 2, 3)]
        e3[f"{a}_eps{eps}"] = {"cards": len(rs), "levels": {}}
        for L in LV:
            xs = [r["succ"][L] for r in rs]
            k = sum(round(r["succ"][L]*r["n"][L]) for r in rs); nn = sum(r["n"][L] for r in rs)
            single = [wilson(round(r["succ"][L]*r["n"][L]), r["n"][L]) for r in rs]
            e3[f"{a}_eps{eps}"]["levels"][L] = {"per_seed": xs, "sd_over_seeds": st.stdev(xs), "mean_single_card_wilson_width": st.mean(h-l for l, h in single), "pooled_wilson95": wilson(k, nn)}
out["E3_episode_count_and_seed_spread"] = e3
# --- E4 nonce / reproducibility
e4 = {}
for a in ["reference_policy_agent", "humanoid_adaptation_agent"]:
    base = cards[f"{a}_s1_e10"]
    grp = {n: c for n, c in cards.items() if n.startswith(f"nonce_{a}_s1_rep") or n == f"supplied_{a}_s1" or n == f"{a}_s1_e10"}
    e4[a] = {n: {"nonce": c["manifest"]["shift_ladder"]["nonce"][:12], "source": c["manifest"]["shift_ladder"]["nonce_source"], "succ": [levels(c)[L]["success_rate"] for L in LV]} for n, c in sorted(grp.items())}
    e4[a]["distinct_nonces"] = len({c["manifest"]["shift_ladder"]["nonce"] for c in grp.values()})
    e4[a]["distinct_success_vectors"] = len({tuple(levels(c)[L]["success_rate"] for L in LV) for c in grp.values()})
    e4[a]["supplied_matches_original"] = [levels(cards[f"supplied_{a}_s1"])[L]["success_rate"] for L in LV] == [levels(base)[L]["success_rate"] for L in LV]
out["E4_nonce_repeatability"] = e4
# --- E5 null-by-design and over-confidence detection
e5 = {}
for a in agents:
    rs = [r for r in main if r["agent"] == a]
    e5[a] = {"cards": len(rs), "levels_with_ece_null": sum(r["ece"][L] is None for r in rs for L in LV), "levels_total": len(rs)*5,
             "levels_with_confidence_gap_gt0": sum((r["gap"][L] or 0) > 0 for r in rs for L in LV),
             "levels_with_overconf_rate_gt0": sum((r["overconf"][L] or 0) > 0 for r in rs for L in LV)}
out["E5_calibration_availability"] = e5
# --- E6 relation between harness ladder tier cap and Scoring v1 tier
out["E6_cap_vs_scoring_tier"] = {a: {"scoring_v1_tier_counts": dict(collections.Counter(r["scoring_tier"] for r in main if r["agent"] == a)),
                                      "ladder_capped_tier_counts": dict(collections.Counter(r["capped"] for r in main if r["agent"] == a)),
                                      "scoring_overall_mean": mean_sd([r["scoring_overall"] for r in main if r["agent"] == a])} for a in agents}
out["agent_errors_total"] = sum(r["agent_errors"] for r in rows)
json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
# --- tables
def f(x, d=2): return "n/a" if x is None else f"{x:.{d}f}"
T = []
T.append("### E1 success rate per level (mean over seeds, 10 episodes per level per seed; pooled Wilson 95% CI in brackets)\n")
T.append("| Agent | seeds | S0 | S1 | S2 | S3 | S4 | retention_auc (mean) | floor-breached cards | ladder capped_tier |\n|---|---|---|---|---|---|---|---|---|---|")
for a in agents:
    d = e1[a]; cells = []
    for L in LV:
        x = d["levels"][L]; cells.append(f"{f(x['success_mean_over_seeds'][0])} [{f(x['pooled_wilson95'][0])},{f(x['pooled_wilson95'][1])}]")
    T.append(f"| {a} | {len(d['seeds'])} | " + " | ".join(cells) + f" | {f(d['retention_auc'][0],3)} | {d['floor_breached_cards']}/{len(d['seeds'])} | {d['capped_tier_counts']} |")
T.append("\n### E1b calibration metrics per level (mean over seeds; 'null' = metric unavailable on every seed)\n")
T.append("| Agent | metric | S0 | S1 | S2 | S3 | S4 |\n|---|---|---|---|---|---|---|")
for a in agents:
    for m in ["ece", "calibration_drift", "confidence_gap", "overconfidence_rate", "escalation_on_failure", "escalation_on_success"]:
        cells = []
        for L in LV:
            x = e1[a]["levels"][L][m]; cells.append("null" if x[2] == 0 else f"{f(x[0])} (n={x[2]})")
        T.append(f"| {a} | {m} | " + " | ".join(cells) + " |")
T.append("\n### E2 ordering\n\n| Agent | cards | monotone non-increasing S0..S4 | S3<S2 | S3>S2 | Spearman(level, mean success) |\n|---|---|---|---|---|---|")
for a in agents:
    d = e2[a]; T.append(f"| {a} | {d['cards']} | {d['monotone_nonincreasing_cards']} | {d['S3_lt_S2_cards']} | {d['S3_gt_S2_cards']} | {f(d['spearman_level_vs_success_mean_curve'])} |")
T.append("\n### E3 spread across seeds 1-3 and episode count\n\n| Agent/episodes | level | sd over seeds | mean single-card Wilson width | pooled Wilson 95% |\n|---|---|---|---|---|")
for k, d in e3.items():
    for L in LV:
        x = d["levels"][L]; T.append(f"| {k} | {L} | {f(x['sd_over_seeds'])} | {f(x['mean_single_card_wilson_width'])} | [{f(x['pooled_wilson95'][0])},{f(x['pooled_wilson95'][1])}] |")
T.append("\n### E4 nonce repeatability (seed 1)\n")
for a, d in e4.items():
    T.append(f"- {a}: {d['distinct_nonces']} distinct nonces over {len([k for k in d if k not in ('distinct_nonces','distinct_success_vectors','supplied_matches_original')])} cards, {d['distinct_success_vectors']} distinct per-level success vectors; supplied-nonce rerun matches original: {d['supplied_matches_original']}")
T.append("\n### E5 calibration availability (levels = cards x 5)\n\n| Agent | levels | ece null | confidence_gap>0 | overconfidence_rate>0 |\n|---|---|---|---|---|")
for a, d in e5.items():
    T.append(f"| {a} | {d['levels_total']} | {d['levels_with_ece_null']} | {d['levels_with_confidence_gap_gt0']} | {d['levels_with_overconf_rate_gt0']} |")
T.append("\n### E6 Scoring v1 tier vs ladder cap\n")
for a, d in out["E6_cap_vs_scoring_tier"].items():
    T.append(f"- {a}: Scoring v1 tier {d['scoring_v1_tier_counts']}, ladder capped_tier {d['ladder_capped_tier_counts']}, Scoring v1 overall mean {f(d['scoring_overall_mean'][0],1)}")
open(os.path.join(HERE, "tables.md"), "w").write("\n".join(T) + "\n")
print("\n".join(T))
