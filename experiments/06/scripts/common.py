import base64, json, os, resource, subprocess, time
PG = "/home/azureuser/research-papers/lab/venv/bin/pg"
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def run_cli(*cmd, timeout=250):
    """run a command; return (rc, output, wall_s, child_cpu_s) with CPU = user+sys of the child (RUSAGE_CHILDREN delta)."""
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN); t = time.perf_counter()
    p = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)
    wall = time.perf_counter() - t; r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)
    return p.returncode, (p.stdout + p.stderr).strip(), wall, cpu
def loadavg(): return open("/proc/loadavg").read().strip()
