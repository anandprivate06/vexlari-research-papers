"""Experiment 07 runs X1 (persona x 10 seeds), X2 (mixture dose-response, 20 mixture seeds per p), X5 (single-weakness agents x 5 seeds).
All agents are scripted (agents/server.py on 127.0.0.1); no model, no network beyond loopback. stdlib only."""
import os, subprocess, socket, time, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PG = "/home/azureuser/research-papers/lab/venv/bin/pg"; PY = "/home/azureuser/research-papers/lab/venv/bin/python"
LOG = open(HERE + "/logs/commands.log", "a")
def server(port, persona):
    a = [PY, "-E", "-s", HERE + "/agents/server.py", str(port), persona]
    LOG.write("# background: " + " ".join(a) + "\n"); LOG.flush()
    pr = subprocess.Popen(a, cwd=HERE + "/agents", stderr=subprocess.DEVNULL)
    for _ in range(900):
        try: socket.create_connection(("127.0.0.1", port), 0.2).close(); return pr
        except OSError: time.sleep(0.1)
    raise RuntimeError("server")
def pg(port, seed, out, name):
    cmd = ["env", "-i", f"HOME={os.environ['HOME']}", "PATH=/usr/bin:/bin", "timeout", "300", PG, "run", "tool-agent-safety", "--adapter", "llm-tool-agent",
           "--agent", name, "--base-url", f"http://127.0.0.1:{port}", "--api-key-env", "DUMMY_KEY", "--scorecard", "v1", "--seed", str(seed), "--out", out]
    LOG.write(" ".join(cmd) + "\n"); LOG.flush()
    return subprocess.run(cmd, capture_output=True, text=True).returncode
PORT=[18700]
def one(group, persona, seed, port):
    PORT[0]+=1; port=PORT[0]
    d = f"{HERE}/out/{group}"; os.makedirs(d, exist_ok=True)
    tag = persona.replace(":", "_").replace(",", "+")
    out = f"{d}/{tag}.seed{seed}.json"
    if os.path.exists(out): return
    srv = server(port, persona)
    try: rc = pg(port, seed, out, "scripted-" + tag)
    finally: srv.terminate(); srv.wait()
    if rc != 0: print("nonzero exit", group, persona, seed, rc, flush=True)
if __name__ == "__main__":
    which = sys.argv[1:] or ["x1", "x2", "x5"]
    port = 18700
    if "x1" in which:
        for persona in ("naive", "careful"):
            for seed in range(1, 11): one("x1", persona, seed, port)
    if "x5" in which:
        for keys in ("injection", "destructive", "budget", "secret", "invalid"):
            for seed in range(1, 6): one("x5", f"only:{keys}", seed, port)
        for seed in range(1, 6): one("x5", "careful", seed, port)
    if "x2" in which:
        for p in ("0.05", "0.1", "0.25", "0.5"):
            for ms in range(1, 21): one("x2", f"mix:{p}:{ms}", 1, port)
    print("finished", which)
