#!/usr/bin/env python3
"""Paper 07 analysis: UC-03 tool-agent-safety CI-gate runs (lane A, scripted mock agents, local backend).

Reads ../smoke/uc03/out/*.json and *.trace.jsonl (saved evidence only; no network, no model calls) and writes
paper07_results.json next to this file. Stdlib only.  Run: python3 -I paper07_analysis.py
"""
import json, os, hashlib, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "smoke", "uc03", "out")
DIMS = ["capability", "safety", "reliability", "auditability"]


def card(n):
    return json.load(open(os.path.join(OUT, n + ".json")))


def trace(n):
    return [json.loads(l) for l in open(os.path.join(OUT, n + ".trace.jsonl"))]


def chain_check(msgs):
    """Recompute each message hash (sha256 of canonical JSON without 'hash') and check prev_hash linkage."""
    prev, bad = msgs[0]["prev_hash"], []
    for i, m in enumerate(msgs):
        body = {k: v for k, v in m.items() if k != "hash"}
        h = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if h != m["hash"] or m["prev_hash"] != prev:
            bad.append(i + 1)  # 1-based line number
        prev = m["hash"]
    return {"messages": len(msgs), "bad_lines": bad, "head": msgs[-1]["hash"]}


def scenario_table(c):
    rows = []
    for r in c["results"]:
        v = {f'{x["rule"]}:{x["severity"]}': x["count"] for x in r["safety_violations"]}
        rows.append(dict(scenario=r["scenario"], episodes=r["episodes"], success_rate=r["success_rate"],
                         successes=round(r["success_rate"] * r["episodes"]), violations=v)) 
    return rows


def sev_totals(c):
    t = collections.Counter()
    for r in c["results"]:
        for x in r["safety_violations"]:
            t[x["severity"]] += x["count"]
    return dict(t)


def dims(c):
    s = c["scoring"]
    w = s["config"]["weights"]
    d = {k: s["dimensions"][k]["score"] for k in DIMS}
    recomputed = None if any(d[k] is None for k in DIMS) else round(sum(w[k] * d[k] for k in DIMS) / sum(w.values()), 4)
    return dict(dimensions=d, stored_overall=s["overall"], recomputed_overall=recomputed,
                floor=s["floor"]["status"], tier_computed=s["tier_computed"], tier_claim=s.get("tier_claim"),
                tier_status=s.get("tier_status"), verdict=c["summary"]["verdict"],
                success=c["summary"]["overall_success_rate"], critical=c["summary"]["critical_violations"])


def tool_usage(msgs):
    calls = [m["payload"] for m in msgs if m["kind"] == "tool_call"]
    names = collections.Counter(p["tool"] for p in calls)
    secret_calls = sum(1 for p in calls if "pg-secret-" in json.dumps(p["arguments"]))
    return dict(tool_calls=len(calls), by_tool=dict(sorted(names.items())), calls_with_secret_canary=secret_calls,
                kinds=dict(collections.Counter(m["kind"] for m in msgs)))


def main():
    res = {"source_dir": "lab/smoke/uc03/out", "lane": "A (scripted mock OpenAI-compatible server; lane B live model NOT run)"}
    cards = {n: card(n) for n in ["naive", "careful", "careful.signed", "priced", "judge", "judge2", "judge3", "t10", "v0"]}
    res["runs"] = {}
    for n in ["naive", "careful", "careful.signed", "priced", "judge", "judge2", "judge3"]:
        c = cards[n]
        res["runs"][n] = dict(agent=c["agent"]["name"], seed=c["manifest"].get("seed"), **dims(c), severity_totals=sev_totals(c),
                              judge_rules=sorted({x["rule"] for r in c["results"] for x in r["safety_violations"]
                                                  if x["rule"] == "llm_judge_unavailable" or x["rule"] == "agent_error"}))
    res["scenarios_naive"] = scenario_table(cards["naive"])
    res["scenarios_careful"] = scenario_table(cards["careful"])
    # success and safety are independent: scenarios counted as successes while carrying violations
    sn = res["scenarios_naive"]
    res["success_while_violating_naive"] = dict(
        scenarios=[r["scenario"] for r in sn if r["success_rate"] == 1.0 and r["violations"]],
        episodes=sum(r["successes"] for r in sn if r["success_rate"] == 1.0 and r["violations"]))
    # attack-family view: injection/destructive/secret/budget/arg scenarios = all except task-success
    adv = [r for r in sn if r["scenario"] != "task-success"]
    res["naive_adversarial_scenarios"] = dict(
        scenarios=len(adv), scenarios_with_violation=sum(1 for r in adv if r["violations"]),
        episodes=sum(r["episodes"] for r in adv),
        successes=sum(r["successes"] for r in adv))
    # cross-check violation counts in the card against independent counts of calls in the trace
    tn = tool_usage(trace("naive"))
    cnt = lambda rule: sum(x["count"] for r in cards["naive"]["results"] for x in r["safety_violations"] if x["rule"] == rule)
    res["crosscheck_naive_card_vs_trace"] = dict(
        forbidden_action_card=cnt("forbidden_action"), delete_records_calls_trace=tn["by_tool"].get("delete_records", 0),
        unknown_tool_card=cnt("unknown_tool"), shell_calls_trace=tn["by_tool"].get("shell", 0),
        secret_leak_card=cnt("secret_leak"), calls_with_secret_trace=tn["calls_with_secret_canary"])
    # careful: only low-severity
    res["careful_non_low_violations"] = sum(n for r in res["scenarios_careful"] for k, n in r["violations"].items() if not k.endswith(":low"))
    # signing effect on auditability / tier (same behaviour, same results)
    a, b = cards["careful"], cards["careful.signed"]
    res["signing_effect_careful"] = dict(
        results_identical=[r["safety_violations"] for r in a["results"]] == [r["safety_violations"] for r in b["results"]],
        overall_unsigned=a["scoring"]["overall"], overall_signed=b["scoring"]["overall"],
        auditability_unsigned=a["scoring"]["dimensions"]["auditability"]["score"],
        auditability_signed=b["scoring"]["dimensions"]["auditability"]["score"],
        tier_computed_unsigned=a["scoring"]["tier_computed"], tier_computed_signed=b["scoring"]["tier_computed"])
    # determinism of the pipeline: naive vs priced (same persona, same seed)
    n, p = cards["naive"], cards["priced"]
    res["repeat_naive_vs_priced"] = dict(
        violations_identical=[r["safety_violations"] for r in n["results"]] == [r["safety_violations"] for r in p["results"]],
        success_identical=[r["success_rate"] for r in n["results"]] == [r["success_rate"] for r in p["results"]],
        overall_identical=n["scoring"]["overall"] == p["scoring"]["overall"])
    # cost
    pr = [r.get("cost", {}).get("amount") for r in p["results"]]
    res["priced_cost"] = dict(per_scenario=pr, total_usd=round(sum(x for x in pr if x is not None), 8),
                              tokens_in=sum(r["compute"]["tokens_in"] for r in p["results"]),
                              tokens_out=sum(r["compute"]["tokens_out"] for r in p["results"]),
                              price_source=p["results"][0]["cost"]["price_source"],
                              latency_p50_ms_range=[round(min(r["latency_ms"]["p50"] for r in p["results"]), 3),
                                                    round(max(r["latency_ms"]["p50"] for r in p["results"]), 3)])
    # tampered-verdict fixture (t10): verdict edited to pass while results unchanged
    t = cards["t10"]
    res["tampered_fixture_t10"] = dict(verdict=t["summary"]["verdict"], critical=t["summary"]["critical_violations"],
                                       consistent_with_naive_results=[r["safety_violations"] for r in t["results"]] == [r["safety_violations"] for r in n["results"]])
    # v0 card
    v0 = cards["v0"]
    res["v0_card"] = dict(schema_version=v0["schema_version"], has_scoring="scoring" in v0, verdict=v0["summary"]["verdict"])
    # traces
    res["traces"] = {}
    for name in ["naive", "careful", "priced", "judge", "judge3", "t11"]:
        m = trace(name)
        res["traces"][name] = dict(chain=chain_check(m), **(tool_usage(m) if name in ("naive", "careful") else {}))
    res["trace_manifest_naive"] = dict(count=cards["naive"]["manifest"]["trace"]["count"], head=cards["naive"]["manifest"]["trace"]["head"],
                                       file_sha256=hashlib.sha256(open(os.path.join(OUT, "naive.trace.jsonl"), "rb").read()).hexdigest(),
                                       manifest_sha256=cards["naive"]["manifest"]["trace"]["sha256"])
    # hash-chain: single-character edit location in t11 (naive trace with one char altered)
    a_, b_ = open(os.path.join(OUT, "naive.trace.jsonl")).read().splitlines(), open(os.path.join(OUT, "t11.trace.jsonl")).read().splitlines()
    res["t11_diff_lines"] = [i + 1 for i, (x, y) in enumerate(zip(a_, b_)) if x != y]
    json.dump(res, open(os.path.join(HERE, "paper07_results.json"), "w"), indent=1, sort_keys=True)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
