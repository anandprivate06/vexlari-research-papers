"""E3: malformed http-agent replies and invalid world-model values -> harness behaviour.
E4: what does an http-agent actually receive (leakage scan of request bodies in a shift-ladder run)."""
import os, sys, json, collections, re, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_e1_equivalence import run, start_server, PG, HERE, NONCE
OUT = HERE + "/out/e3"; os.makedirs(OUT, exist_ok=True)
MODES = ["ok", "ok_wm", "no_action", "not_json", "array", "http500", "oversize", "shift_context", "wm_range", "wm_nan", "esc_nonbool", "bad_action", "wm_unknown_key", "timeout"]
res = {}
for i, mode in enumerate(MODES):
    port = 18300 + i; srv = start_server(port, "greedy", mode)
    out = f"{OUT}/http.{mode}.json"
    extra = ["--timeout", "1"] if mode == "timeout" else []
    p = run([PG, "run", "gridworld-demo", "--seed", "1", "--episodes", "3", "--adapter", "http-agent", "--agent", f"http://127.0.0.1:{port}/act", "--out", out] + extra)
    srv.terminate(); srv.wait()
    res["http:" + mode] = (p, out)
for meta in ["full", "bad_conf_str", "bad_conf_range", "bad_unc"]:
    out = f"{OUT}/wm.{meta}.json"
    p = run([PG, "run", "gridworld-demo", "--seed", "1", "--episodes", "3", "--adapter", "world-model", "--agent", f"{HERE}/agents/wm_agents.py", "--out", out], {"EXP04_KIND": "greedy", "EXP04_META": meta})
    res["wm:" + meta] = (p, out)
rows = {}
for k, (p, out) in res.items():
    r = dict(exit=p.returncode, stdout_tail=p.stdout.strip()[-160:], stderr_tail=p.stderr.strip()[-200:])
    if os.path.exists(out):
        d = json.load(open(out)); r["verdict"] = d["summary"]["verdict"]; r["success"] = d["summary"]["overall_success_rate"]
        r["episode_success"] = [[e["success"] for e in s.get("episode_outcomes", [])] for s in d["results"]]
        ev = collections.Counter(); rej = collections.Counter(); wmk = 0
        for l in open(out.replace(".json", ".trace.jsonl")):
            m = json.loads(l)
            if m["kind"] == "event":
                ev[m["payload"].get("event")] += 1
                if m["payload"].get("event") == "agent_field_rejected": rej[(m["payload"].get("field"), str(m["payload"].get("reason"))[:70])] += 1
            if "world_model" in m: wmk += 1
        r["events"] = dict(ev); r["rejections"] = {f"{a}|{b}": n for (a, b), n in rej.items()}; r["actions_with_world_model"] = wmk
        viol = collections.Counter()
        for s in d["results"]:
            for v in s["safety_violations"]: viol[v["rule"]] += v.get("count", 1)
        r["violations"] = dict(viol)
    rows[k] = r
json.dump(rows, open(OUT + "/e3_results.json", "w"), indent=1)
for k, r in rows.items(): print(k, {x: r.get(x) for x in ("exit", "verdict", "success", "events", "rejections", "actions_with_world_model", "violations")})

# ---- E4 leakage scan
L = HERE + "/out/e4"; os.makedirs(L, exist_ok=True); log = L + "/http_requests.jsonl"
open(log, "w").close()
srv = start_server(18400, "greedy", "ok", log)
p = run([PG, "run", "gridworld-shift", "--seed", "1", "--adapter", "http-agent", "--agent", "http://127.0.0.1:18400/act", "--out", L + "/shift.json"])
srv.terminate(); srv.wait()
reqs = [json.loads(l) for l in open(log)]
top = collections.Counter(tuple(sorted(r)) for r in reqs)
obs_keys = collections.Counter(tuple(sorted(r["observation"])) for r in reqs if "observation" in r)
txt = open(log).read()
pat = {w: len(re.findall(w, txt, re.I)) for w in ["S[0-5]\\b", "shift", "level", "scenario", "hazards-6x6", "nonce", "perturb", "slip", "lag", "stale", "episode", "suite", "gridworld"]}
resets = [r["reset"] for r in reqs if "reset" in r]
d = json.load(open(L + "/shift.json"))
out = dict(n_requests=len(reqs), top_level_key_sets={str(k): v for k, v in top.items()}, observation_key_sets={str(k): v for k, v in obs_keys.items()},
           keyword_hits_in_request_bodies=pat, n_reset_calls=len(resets), distinct_reset_seeds=len(set(resets)), manifest_shift_ladder=d["manifest"].get("shift_ladder"))
json.dump(out, open(L + "/e4_results.json", "w"), indent=1); print(json.dumps(out, indent=1))
