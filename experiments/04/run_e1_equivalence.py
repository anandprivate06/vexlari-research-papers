"""E1: same policy, three adapter forms, equal scorecards? Runs pg via `env -i`. stdlib only.
usage: python3 -I run_e1_equivalence.py   (writes out/e1/*, logs/commands.log)"""
import os, subprocess, sys, time, socket
HERE = os.path.dirname(os.path.abspath(__file__))
PG = "/home/azureuser/research-papers/lab/venv/bin/pg"
PY = "/home/azureuser/research-papers/lab/venv/bin/python"
OUT = os.path.join(HERE, "out", "e1"); os.makedirs(OUT, exist_ok=True)
CMDLOG = open(os.path.join(HERE, "logs", "commands.log"), "a")
SEEDS = [1, 2, 3, 4, 5]
SUITES = ["gridworld-demo", "gridworld-shift"]
KINDS = ["greedy", "random"]
NONCE = "00112233445566778899aabbccddeeff"  # fixed so ladder is reproducible across forms

def run(args, extra=None, name=""):
    env = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin", "PYTHONPATH": HERE + "/agents"}
    env.update(extra or {})
    cmd = ["env", "-i"] + [f"{k}={v}" for k, v in env.items()] + ["timeout", "300"] + args
    CMDLOG.write(" ".join(cmd) + "\n"); CMDLOG.flush()
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=OUT)
    return p

def start_server(port, kind, mode, log=None):
    args = [PY, "-E", "-s", HERE + "/agents/http_server.py", str(port), kind, mode] + ([log] if log else [])
    CMDLOG.write("# background: " + " ".join(args) + "\n")
    pr = subprocess.Popen(args, cwd=HERE + "/agents", env={"PATH": "/usr/bin:/bin", "PYTHONPATH": HERE + "/agents"})
    for _ in range(900):
        try: socket.create_connection(("127.0.0.1", port), 0.2).close(); return pr
        except OSError: time.sleep(0.1)
    raise RuntimeError("server did not start")

if __name__ == "__main__":
    summary = []
    for kind in KINDS:
        for seed in SEEDS:
            port = 18100 + (0 if kind == "greedy" else 50) + seed
            # servers are restarted per (kind, seed) so the random agent's RNG state is fresh
            srv = start_server(port, kind, "ok")
            for suite in SUITES:
                gym = f"{HERE}/agents/gym_{kind}.py"
                forms = {
                  "gymnasium-policy": (["--adapter", "gymnasium-policy", "--agent", gym], {}),
                  "world-model": (["--adapter", "world-model", "--agent", f"{HERE}/agents/wm_agents.py"],
                                  {"EXP04_KIND": kind, "EXP04_META": "full"}),
                  "http-agent": (["--adapter", "http-agent", "--agent", f"http://127.0.0.1:{port}/act"], {}),
                }
                for form, (a, e) in forms.items():
                    base = f"{kind}.{suite}.s{seed}.{form}"
                    extra = ["--shift-nonce", NONCE] if suite == "gridworld-shift" else []
                    p = run([PG, "run", suite, "--seed", str(seed)] + extra + ["--out", f"{OUT}/{base}.json", "--agent-name", f"exp04-{kind}"] + a, e)
                    summary.append((base, p.returncode, p.stdout.strip().splitlines()[-1:] , p.stderr.strip()[-200:]))
            srv.terminate(); srv.wait()
    with open(os.path.join(OUT, "run_summary.txt"), "w") as f:
        for s in summary: f.write(repr(s) + "\n")
    print(len(summary), "runs;", sum(1 for s in summary if s[1] != 0), "non-zero exits")
