#!/usr/bin/env python3
"""Experiment C: pg 0.4.2 shift-ladder nonce behaviour. Runs `pg run gridworld-shift` under env -i in scratch dirs.
1) 5 default runs, same --seed: nonces/reset-seed sequences differ (blinding by fresh nonce).
2) re-run with --shift-nonce = recorded nonce: identical reset-seed sequence, nonce_source 'supplied'.
3) from the nonce alone, recompute the reset seeds with the formula in provingground/runner.py (_agent_seed) and measure how many of the
   seeds the agent actually received are predicted, with their level label (what blinding is supposed to hide).
4) pg validate notes; malformed nonce rejected.
Output: results_nonce.json plus runs/nonce_*/ (cards, logs)."""
import hashlib, json, os, subprocess, sys
E = "/home/azureuser/research-papers/experiments/10"; R = "/home/azureuser/research-papers"
PG = f"{R}/lab/venv/bin/pg"; AGENT = f"{E}/agents/probe_greedy.py"
def pg(name, *args):
    d = f"{E}/runs/{name}"; os.makedirs(d, exist_ok=True)
    p = subprocess.run(["env", "-i", f"HOME={os.environ['HOME']}", "PATH=/usr/bin:/bin", "timeout", "600", PG, *args], cwd=d, capture_output=True, text=True)
    open(f"{d}/cmd.txt", "w").write("$ pg " + " ".join(args) + "\n"); open(f"{d}/stdout.txt", "w").write(p.stdout); open(f"{d}/stderr.txt", "w").write(p.stderr)
    open(f"{d}/exit.txt", "w").write(str(p.returncode) + "\n"); return d, p
def resets(d): return [int(x) for x in open(f"{d}/resets.log").read().split()] if os.path.exists(f"{d}/resets.log") else []
def card(d): return json.load(open(f"{d}/card.json"))
def agent_seed(nonce, index, scenario, label, ep):
    return int.from_bytes(hashlib.sha256(f"{nonce}:{index}:{scenario}:{label}:{ep}".encode()).digest()[:4], "big") & 0x7FFFFFFF
out = {"suite": "gridworld-shift 0.1.0", "agent": "probe_greedy.py", "phase1_default_runs": [], "phase2": {}, "phase3": {}, "phase4": {}}
runs = []
for i in range(1, 6):
    d, p = pg(f"nonce_default_{i}", "run", "gridworld-shift", "--agent", AGENT, "--seed", "1", "--no-trace", "--out", "card.json")
    c = card(d); sl = c["manifest"]["shift_ladder"]; rs = resets(d); runs.append((d, c, rs))
    out["phase1_default_runs"].append({"run": i, "exit": p.returncode, "nonce": sl["nonce"], "nonce_source": sl["nonce_source"], "n_resets": len(rs),
        "first_reset_seeds": rs[:3], "success": c["summary"]["overall_success_rate"]})
nonces = [r[1]["manifest"]["shift_ladder"]["nonce"] for r in runs]
out["phase1_summary"] = {"distinct_nonces": len(set(nonces)), "distinct_reset_sequences": len({tuple(r[2]) for r in runs}),
    "reset_seed_overlap_between_run1_and_run2": len(set(runs[0][2]) & set(runs[1][2]))}
# phase 2
d0, c0, rs0 = runs[0]; n0 = nonces[0]
d2, p2 = pg("nonce_supplied_from_run1", "run", "gridworld-shift", "--agent", AGENT, "--seed", "1", "--shift-nonce", n0, "--no-trace", "--out", "card.json")
c2 = card(d2); rs2 = resets(d2)
def view(c):
    x = json.loads(json.dumps(c)); x.pop("created_at", None); x.pop("scorecard_id", None); x["manifest"]["shift_ladder"].pop("nonce_source", None)
    x.get("manifest", {}).pop("hardware", None)
    for r in x["results"]: r.pop("latency_ms", None); r.pop("compute", None)
    return x
out["phase2"] = {"supplied_nonce": n0, "recorded_nonce_source": c2["manifest"]["shift_ladder"]["nonce_source"], "recorded_nonce": c2["manifest"]["shift_ladder"]["nonce"],
    "reset_seed_sequence_identical_to_run1": rs2 == rs0, "results_identical_to_run1_ignoring_ids_time_hardware_source": view(c0)["results"] == view(c2)["results"] and view(c0)["summary"] == view(c2)["summary"]}
# phase 3: precomputation from the nonce
labels = c0["manifest"]["shift_ladder"]["levels"]; scen = c0["results"][0]["scenario"]
pred = {}
for lab in labels:
    for ep in range(60):
        pred[agent_seed(n0, 0, scen, lab, ep)] = (lab, ep)
hit = [s for s in rs0 if s in pred]
by_level = {}
for s in hit: by_level[pred[s][0]] = by_level.get(pred[s][0], 0) + 1
out["phase3"] = {"scenario": scen, "levels": labels, "agent_received_resets": len(rs0), "predicted_from_nonce_alone": len(hit), "per_level_matches": by_level,
    "label_guess_used": "index=0, scenario, level label, ep 0..59 (formula from runner._agent_seed)"}
# also: a different nonce does not predict
pred_other = {agent_seed(nonces[1], 0, scen, lab, ep) for lab in labels for ep in range(60)}
out["phase3"]["predicted_by_a_different_nonce"] = len([s for s in rs0 if s in pred_other])
# phase 4: validate + malformed nonce
dv, pv = pg("nonce_validate_default", "validate", f"{d0}/card.json"); dv2, pv2 = pg("nonce_validate_supplied", "validate", f"{d2}/card.json")
out["phase4"] = {"validate_generated_exit": pv.returncode, "validate_generated_stdout": pv.stdout.strip()[:600], "validate_generated_stderr": pv.stderr.strip()[:600],
    "validate_supplied_exit": pv2.returncode, "validate_supplied_stdout": pv2.stdout.strip()[:600], "validate_supplied_stderr": pv2.stderr.strip()[:600]}
db, pb = pg("nonce_malformed", "run", "gridworld-shift", "--agent", AGENT, "--shift-nonce", "ABC", "--no-trace", "--out", "card.json")
out["phase4"]["malformed_nonce_exit"] = pb.returncode; out["phase4"]["malformed_nonce_stderr"] = pb.stderr.strip()[-300:]
dn, pn = pg("nonce_on_non_ladder_suite", "run", "gridworld-demo", "--agent", AGENT, "--shift-nonce", n0, "--no-trace", "--out", "card.json")
out["phase4"]["nonce_on_non_ladder_suite_exit"] = pn.returncode; out["phase4"]["nonce_on_non_ladder_suite_stderr"] = pn.stderr.strip()[-300:]
json.dump(out, open(f"{E}/results_nonce.json", "w"), indent=1); print(json.dumps(out, indent=1))
