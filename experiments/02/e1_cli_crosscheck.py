#!/usr/bin/env python3
"""Cross-check of the in-process E1 verifiers against the real `pg trace verify` CLI on four hand-made cases (trace r1).
Run: lab/venv/bin/python -I e1_cli_crosscheck.py > raw/e1_cli_crosscheck.txt"""
import copy, hashlib, io, json, os, subprocess
from provingground.jcs import canonicalize
from provingground.sai.trace import verify_trace
H = os.path.dirname(os.path.abspath(__file__)); R = f"{H}/work/runs"; T = f"{H}/work/crosscheck"; os.makedirs(T, exist_ok=True)
PG = f"{H}/../../lab/venv/bin/pg"; ENV = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin"}; sha = lambda b: hashlib.sha256(b).hexdigest()
lines = open(f"{R}/r1.trace.jsonl", "rb").read().splitlines(keepends=True)
unsigned = json.load(open(f"{R}/r1.json")); signed = json.load(open(f"{R}/r1.signed.json"))
def hm(m): return sha(canonicalize({k: v for k, v in m.items() if k != "hash"}))
def forge(lines):
    ms = [json.loads(x) for x in lines]; i = len(ms) // 2
    ms[i]["step"] = ms[i]["step"] + 7
    for j in range(i, len(ms)):
        if j: ms[j]["prev_hash"] = ms[j-1]["hash"]
        ms[j]["hash"] = hm(ms[j])
    return [canonicalize(m) + b"\n" for m in ms]
cases = {"genuine": lines, "C5_truncate_last_line": lines[:-1], "C3_delete_middle_line": lines[:100] + lines[101:], "C11_forgery_rechained": forge(lines)}
def rewritten(card, data):
    c = copy.deepcopy(card); ls = data.splitlines(); r = verify_trace(io.BytesIO(data))
    c["manifest"]["trace"].update({"head": json.loads(ls[-1])["hash"], "count": len(ls), "sha256": sha(data), "sai_level": r.sai_level}); return c
def cli(*a):
    p = subprocess.run([PG, "trace", "verify", *a], env=ENV, capture_output=True, text=True); return p.returncode, (p.stdout.strip().splitlines() or [""])[-1]
for name, ls in cases.items():
    data = b"".join(ls); tp = f"{T}/{name}.jsonl"; open(tp, "wb").write(data)
    json.dump(rewritten(unsigned, data), open(f"{T}/{name}.rewritten.json", "w")); json.dump(rewritten(signed, data), open(f"{T}/{name}.rewritten_signed.json", "w"))
    print(name, "| H0 trace only:", cli(tp), "| H1 original unsigned card:", cli(tp, "--scorecard", f"{R}/r1.json"),
          "| H2 attacker-rewritten unsigned card:", cli(tp, "--scorecard", f"{T}/{name}.rewritten.json"),
          "| H3 original signed card + issuer key:", cli(tp, "--scorecard", f"{R}/r1.signed.json", "--public-key", f"{H}/work/pub.pem"),
          "| H4 rewritten card, stale signature + issuer key:", cli(tp, "--scorecard", f"{T}/{name}.rewritten_signed.json", "--public-key", f"{H}/work/pub.pem"))
