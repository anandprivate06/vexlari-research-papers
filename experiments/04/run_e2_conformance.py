"""E2: SAI conformance of traces from three adapter forms, and malformed-message behaviour of the checker.
Part A: pg sai check / pg trace verify on every E1 trace. Part B: 15 mutations of a real trace.
stdlib only. python3 -I run_e2_conformance.py"""
import json, os, subprocess, glob, collections, copy
HERE = os.path.dirname(os.path.abspath(__file__)); E1 = HERE + "/out/e1"; OUT = HERE + "/out/e2"; os.makedirs(OUT, exist_ok=True)
PG = "/home/azureuser/research-papers/lab/venv/bin/pg"
CMDLOG = open(HERE + "/logs/commands.log", "a")
def pg(*args):
    cmd = ["env", "-i", f"HOME={os.environ['HOME']}", "PATH=/usr/bin:/bin", "timeout", "300", PG, *args]
    CMDLOG.write(" ".join(cmd) + "\n")
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p
def check(path):
    p = pg("sai", "check", path, "--json")
    try: j = json.loads(p.stdout)
    except Exception: j = {"unparsed": p.stdout[:200] + p.stderr[:200]}
    w = pg("sai", "check", path, "--level", "wm")
    v = pg("trace", "verify", path, "--json")
    try: vj = json.loads(v.stdout)
    except Exception: vj = {"unparsed": (v.stdout + v.stderr)[:200]}
    codes = sorted({e["code"] for e in j.get("errors", [])}) if "errors" in j else None
    return dict(level=j.get("level"), exit_json=p.returncode, codes=codes, n_errors=len(j.get("errors", [])) if "errors" in j else None,
                sai_wm=j.get("sai_wm"), exit_wm=w.returncode, verify_exit=v.returncode, verify=vj if len(json.dumps(vj)) < 300 else {k: vj[k] for k in list(vj)[:4]})
import sys
sys.path.insert(0, HERE)
from run_e1_equivalence import run, start_server
SM = OUT + "/small"; os.makedirs(SM, exist_ok=True)
A = {}
for kind in ("greedy", "random"):
    for seed in (1, 2, 3):
        port = 18500 + (0 if kind == "greedy" else 10) + seed; srv = start_server(port, kind, "ok")
        forms = {"gymnasium-policy": (["--adapter", "gymnasium-policy", "--agent", f"{HERE}/agents/gym_{kind}.py"], {}),
                 "world-model": (["--adapter", "world-model", "--agent", f"{HERE}/agents/wm_agents.py"], {"EXP04_KIND": kind, "EXP04_META": "full"}),
                 "http-agent": (["--adapter", "http-agent", "--agent", f"http://127.0.0.1:{port}/act"], {})}
        for form, (a, e) in forms.items():
            out = f"{SM}/{kind}.gridworld-demo.s{seed}.{form}.json"
            run([PG, "run", "gridworld-demo", "--seed", str(seed), "--episodes", "1", "--out", out] + a, e)
            A[os.path.basename(out).replace(".json", ".trace.jsonl")] = check(out.replace(".json", ".trace.jsonl"))
        srv.terminate(); srv.wait()
agg = collections.Counter()
for b, r in A.items():
    kind, suite, seed, form = b.split(".")[:4]
    agg[(form, suite, r["level"], "SAI-WM " + str(r["sai_wm"]), "verify_exit=%s" % r["verify_exit"])] += 1
json.dump(A, open(OUT + "/partA.json", "w"), indent=1)
print("PART A (form, suite, level, wm, verify) -> count")
for k, v in sorted(agg.items(), key=str): print(" ", k, v)

# Part B: mutations
src = SM + "/greedy.gridworld-demo.s1.world-model.trace.jsonl"
lines = open(src).read().splitlines()
msgs = [json.loads(l) for l in lines]
ai = [i for i, m in enumerate(msgs) if m["kind"] == "action"]
a0 = ai[3]
def dump(ms): return "\n".join(json.dumps(m, sort_keys=True, separators=(",", ":")) for m in ms) + "\n"
def mut(fn):
    ms = copy.deepcopy(msgs); fn(ms); return dump(ms)  # fn mutates ms in place; its return value is ignored
M = {}
M["M00_control_unmodified"] = lambda: "\n".join(lines) + "\n"
M["M01_empty_file"] = lambda: ""
M["M02_truncated_last_line"] = lambda: "\n".join(lines)[:-40] + "\n"
M["M03_garbage_line"] = lambda: "\n".join(lines[:5] + ["{not json"] + lines[5:]) + "\n"
M["M04_drop_one_message"] = lambda: mut(lambda ms: ms.pop(a0 + 1))
M["M05_swap_two_messages"] = lambda: mut(lambda ms: ms.__setitem__(slice(a0, a0 + 2), [ms[a0 + 1], ms[a0]]))
M["M06_bad_timestamp"] = lambda: mut(lambda ms: ms[a0].__setitem__("timestamp", "2026-12-12 07:00:00+01:00"))
M["M07_unknown_envelope_key"] = lambda: mut(lambda ms: ms[a0].__setitem__("shift_level_hint", "S3"))
M["M08_x_extension_key"] = lambda: mut(lambda ms: ms[a0].__setitem__("x-note", "ok"))
M["M09_agent_writes_shift_context"] = lambda: mut(lambda ms: ms[a0].__setitem__("shift_context", {"level": "S0", "perturbation_ids": []}))
M["M10_model_uncertainty_out_of_range"] = lambda: mut(lambda ms: ms[a0]["world_model"].__setitem__("model_uncertainty", 2.0))
M["M11_action_loses_world_model"] = lambda: mut(lambda ms: ms[a0].pop("world_model"))
M["M12_missing_sai_version"] = lambda: mut(lambda ms: ms[a0].pop("sai_version"))
M["M13_step_float"] = lambda: mut(lambda ms: ms[a0].__setitem__("step", float(ms[a0]["step"])))
M["M14_external_payload_schema_uri"] = lambda: mut(lambda ms: ms[a0].__setitem__("payload_schema", "http://127.0.0.1:9/evil.json"))
M["M15_line_over_1MiB"] = lambda: mut(lambda ms: ms[a0].__setitem__("x-pad", "x" * 1_100_000))
M["M16_payload_edited_hash_kept"] = lambda: mut(lambda ms: ms[a0]["payload"].__setitem__("action", 3))
M["M17_action_metrics_removed"] = lambda: mut(lambda ms: ms[a0].pop("metrics"))
B = {}
for name, fn in M.items():
    p = f"{OUT}/{name}.jsonl"; open(p, "w").write(fn()); B[name] = check(p)
json.dump(B, open(OUT + "/partB.json", "w"), indent=1)
print("\nPART B: mutation -> SAI level | error codes | sai check --level wm exit | trace verify exit")
for n, r in B.items(): print(f"  {n}: level={r['level']} codes={r['codes']} wm_exit={r['exit_wm']} verify_exit={r['verify_exit']}")
