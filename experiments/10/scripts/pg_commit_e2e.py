#!/usr/bin/env python3
"""Experiment A2: commit -> evaluate with real pg runs -> reveal -> verify, 3 repetitions with fresh random held-out seeds.
Evaluator commits to 3 held-out seeds (+params) BEFORE the runs; each pg run uses one committed seed (pg run --seed S) on gridworld-demo with examples/random_agent.py.
Verifier checks (i) reveal opens the commitment, (ii) each Scorecard's manifest.seed equals the committed seed, (iii) a cheating evaluator who runs a
different seed than committed is caught by (ii), and a cheating reveal (different seeds) is caught by (i). pg itself has no commitment feature; this is external.
Output: results_commit_e2e.json"""
import hashlib, json, os, secrets, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commit_protocol as cp
E = "/home/azureuser/research-papers/experiments/10"; R = "/home/azureuser/research-papers"; PG = f"{R}/lab/venv/bin/pg"
AGENT = f"{R}/lab/pg-src/examples/random_agent.py"; SID = "gridworld-demo/heldout-v1"
def pg_run(name, seed):
    d = f"{E}/runs/{name}"; os.makedirs(d, exist_ok=True)
    p = subprocess.run(["env", "-i", f"HOME={os.environ['HOME']}", "PATH=/usr/bin:/bin", "timeout", "600", PG, "run", "gridworld-demo", "--agent", AGENT, "--seed", str(seed), "--no-trace", "--out", "card.json"], cwd=d, capture_output=True, text=True)
    open(f"{d}/cmd.txt", "w").write(f"$ pg run gridworld-demo --agent {AGENT} --seed {seed} --no-trace --out card.json\n"); open(f"{d}/stdout.txt", "w").write(p.stdout); open(f"{d}/stderr.txt", "w").write(p.stderr)
    c = json.load(open(f"{d}/card.json")); return c, hashlib.sha256(open(f"{d}/card.json", "rb").read()).hexdigest()
out = {"repetitions": []}
for rep in range(1, 4):
    items = [{"seed": secrets.randbelow(2**31), "params": {"suite": "gridworld-demo"}} for _ in range(3)]
    C, salts = cp.commit(SID, items)                       # published BEFORE evaluation
    cards = []; rec = {"rep": rep, "commitment": C.hex(), "seeds": [i["seed"] for i in items]}
    for j, it in enumerate(items):
        c, sha = pg_run(f"commit_e2e_rep{rep}_seed{j}", it["seed"]); cards.append((c, sha))
    rec["scores"] = [c["summary"]["overall_success_rate"] for c, _ in cards]; rec["card_sha256"] = [s for _, s in cards]
    # reveal + verify
    rec["reveal_opens_commitment"] = cp.verify_reveal(C, SID, items, salts)
    rec["card_seeds_match_committed"] = [c["manifest"]["seed"] == it["seed"] for (c, _), it in zip(cards, items)]
    # cheating evaluator A: ran a different seed for item 0 than committed
    cheat_c, _ = pg_run(f"commit_e2e_rep{rep}_cheat", (items[0]["seed"] + 1) % 2**31)
    rec["cheat_run_other_seed_detected"] = cheat_c["manifest"]["seed"] != items[0]["seed"]
    # cheating evaluator B: reveals different seeds than committed
    items_b = [dict(i) for i in items]; items_b[1] = {"seed": (items[1]["seed"] + 1) % 2**31, "params": items[1]["params"]}
    rec["cheat_reveal_other_seed_rejected"] = not cp.verify_reveal(C, SID, items_b, salts)
    out["repetitions"].append(rec); print(json.dumps(rec), flush=True)
json.dump(out, open(f"{E}/results_commit_e2e.json", "w"), indent=1)
