"""E1b controls: (i) world-model adapter with NO optional metadata (META=none) vs gymnasium-policy;
(ii) gymnasium-policy repeated with a freshly generated (random) shift nonce, to show nonce confound."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_e1_equivalence import run, PG, HERE, OUT, NONCE
for kind in ("greedy", "random"):
    for seed in range(1, 6):
        gym = f"{HERE}/agents/gym_{kind}.py"
        run([PG, "run", "gridworld-shift", "--seed", str(seed), "--shift-nonce", NONCE, "--out", f"{OUT}/ctrl-none.{kind}.s{seed}.json", "--agent-name", f"exp04-{kind}",
             "--adapter", "world-model", "--agent", f"{HERE}/agents/wm_agents.py"], {"EXP04_KIND": kind, "EXP04_META": "none"})
        for rep in (1, 2):
            run([PG, "run", "gridworld-shift", "--seed", str(seed), "--out", f"{OUT}/ctrl-gen{rep}.{kind}.s{seed}.json", "--agent-name", f"exp04-{kind}",
                 "--adapter", "gymnasium-policy", "--agent", gym])
print("done")
