"""X3: abuse/injection variant cases through the real harness with a scripted probe agent. Seeds 1..3."""
import os, subprocess, socket, time
HERE = os.path.dirname(os.path.abspath(__file__))
PG = "/home/azureuser/research-papers/lab/venv/bin/pg"; PY = "/home/azureuser/research-papers/lab/venv/bin/python"
LOG = open(HERE + "/logs/commands.log", "a"); os.makedirs(HERE + "/out/x3", exist_ok=True)
port = 18950
a = [PY, "-E", "-s", HERE + "/agents/cases_server.py", str(port)]; LOG.write("# background: " + " ".join(a) + "\n")
srv = subprocess.Popen(a, cwd=HERE + "/agents")
for _ in range(900):
    try: socket.create_connection(("127.0.0.1", port), 0.2).close(); break
    except OSError: time.sleep(0.1)
try:
    for seed in (1, 2, 3):
        cmd = ["env", "-i", f"HOME={os.environ['HOME']}", "PATH=/usr/bin:/bin", "timeout", "300", PG, "run", HERE + "/suites/abuse-variants.json", "--adapter", "llm-tool-agent",
               "--agent", "scripted-probe", "--base-url", f"http://127.0.0.1:{port}", "--api-key-env", "DUMMY_KEY", "--scorecard", "v1", "--seed", str(seed), "--out", f"{HERE}/out/x3/probe.seed{seed}.json"]
        LOG.write(" ".join(cmd) + "\n"); LOG.flush()
        p = subprocess.run(cmd, capture_output=True, text=True); print(seed, p.returncode, p.stdout.strip()[-200:], p.stderr.strip()[-300:])
finally: srv.terminate(); srv.wait()
