#!/usr/bin/env python3
"""Aggregate raw results into tables (stdlib only). Usage: python3 -I stats.py > results_tables.md"""
import glob, json, math, statistics, os
HERE = os.path.dirname(os.path.abspath(__file__))
def cp(k, n, a=0.05):
    """Clopper-Pearson exact two-sided interval via bisection on the binomial cdf"""
    def cdf(x, p): return sum(math.comb(n, i) * p**i * (1-p)**(n-i) for i in range(0, x+1))
    lo = 0.0 if k == 0 else None; hi = 1.0 if k == n else None
    if lo is None:
        l, h = 0.0, 1.0
        for _ in range(60):
            m = (l+h)/2
            if 1 - cdf(k-1, m) < a/2: l = m
            else: h = m
        lo = (l+h)/2
    if hi is None:
        l, h = 0.0, 1.0
        for _ in range(60):
            m = (l+h)/2
            if cdf(k, m) > a/2: l = m
            else: h = m
        hi = (l+h)/2
    return lo, hi
rows = [json.loads(l) for f in sorted(glob.glob(f"{HERE}/raw/e1_seed*_C*.jsonl")) for l in open(f) if l.strip()]
base = [r for r in rows if r["cls"] == "C0"]; mut = [r for r in rows if r["cls"] != "C0"]
print("## E1 tamper-detection matrix (detections / trials; 95% Clopper-Pearson)\n")
print(f"Baseline (unmutated traces r1,r2 checked in each of 3 seeds): {len(base)} checks; false alarms H0={sum(bool(r['H0']) for r in base)}, H1={sum(bool(r['H1']) for r in base)}, H3={sum(bool(r['H3']) for r in base)}\n")
V = ["H0", "H1", "H2", "H3", "H4", "H5a", "H5b"]
print("| class | n | changed | " + " | ".join(V) + " |\n|" + "---|" * (len(V) + 3))
for c in ["C1","C3","C4","C5","C6","C7","C8","C9","C10","C11","C12"]:
    rs = [r for r in mut if r["cls"] == c]
    if not rs: continue
    cells = []
    for v in V:
        k = sum(bool(r[v]) for r in rs); lo, hi = cp(k, len(rs)); cells.append(f"{k}/{len(rs)} [{lo*100:.1f},{hi*100:.1f}]")
    print(f"| {c} | {len(rs)} | {sum(r['changed'] for r in rs)} | " + " | ".join(cells) + " |")
print("\nPer-seed detections for H0 / H1 (rows: class; cols: seed):")
for c in ["C1","C3","C4","C5","C6","C7","C8","C9","C10","C11","C12"]:
    s = []
    for seed in (1, 2, 3):
        rs = [r for r in mut if r["cls"] == c and r["seed"] == seed]
        s.append(f"seed{seed}: H0 {sum(bool(r['H0']) for r in rs)}/{len(rs)} H1 {sum(bool(r['H1']) for r in rs)}/{len(rs)}")
    print(f"- {c}: " + "; ".join(s))
print("\n## E1 error codes raised by H1 (counts of trials containing code)")
from collections import Counter
for c in ["C1","C3","C5","C10","C11","C12"]:
    cnt = Counter(code for r in mut if r["cls"] == c for code in set(r["H1"])); print(f"- {c}: {dict(cnt)}")

# E2
reps = [json.load(open(f)) for f in sorted(glob.glob(f"{HERE}/raw/e2_rep*.json"))]
if reps:
    print(f"\n## E2/E3/E4 Merkle log (pg trust.log in-process), {len(reps)} repetitions\n")
    print("| N | ceil(log2 N) | incl. path len (min-max) | incl. proof JSON bytes (median) | incl. verify us (median of reps; min-max) | cons. path len (points) | cons. verify us (median) | build root s (median; min-max) |\n|---|---|---|---|---|---|---|---|")
    for N in ["10","100","1000","10000","100000"]:
        sz = [r["sizes"][N] for r in reps]
        iv = [s["inclusion"]["verify_us_median"] for s in sz]
        cl = sorted({p["len"] for s in sz for p in s["consistency"]["points"]})
        cv = [statistics.median(p["verify_us"] for p in s["consistency"]["points"]) for s in sz]
        bt = [s["build_root_s"] for s in sz]
        print(f"| {N} | {sz[0]['inclusion']['ceil_log2_N']} | {min(s['inclusion']['len_min'] for s in sz)}-{max(s['inclusion']['len_max'] for s in sz)} | {statistics.median(s['inclusion']['json_bytes_median'] for s in sz):.0f} | {statistics.median(iv):.1f} ({min(iv):.1f}-{max(iv):.1f}) | {cl} | {statistics.median(cv):.1f} | {statistics.median(bt):.4f} ({min(bt):.4f}-{max(bt):.4f}) |")
    print("\nTamper/negative-control detection pooled over reps (detected/trials; for 'honest' rows the number is ACCEPTED/trials and should equal trials):")
    for N in ["10","100","1000","10000","100000"]:
        agg = {}
        for r in reps:
            for k, (d, t) in r["sizes"][N]["inclusion"]["tamper"].items(): a = agg.setdefault("incl:"+k, [0, 0]); a[0] += d; a[1] += t
            for k, (d, t) in r["sizes"][N]["consistency"]["tamper"].items(): a = agg.setdefault("cons:"+k, [0, 0]); a[0] += d; a[1] += t
        print(f"- N={N}: " + "; ".join(f"{k} {d}/{t}" for k, (d, t) in agg.items()))
    print("\nroot equals independent implementation (N<=10000):", all(r["sizes"][N]["root_matches_independent"] for r in reps for N in ["10","100","1000","10000"]))
    print("transparency-dev vectors agreeing with expected outcome [agree,total]:", reps[0]["vectors_agree_with_expected_[agree,total]"])
# E5 CLI + chain
r3 = [json.load(open(f)) for f in sorted(glob.glob(f"{HERE}/raw/e3_rep*.json"))]
if r3:
    print(f"\n## E5 CLI wall time and hash-chain verification, {len(r3)} repetitions (median; min-max)\n")
    bl = [r["cli_baseline_version_s"] for r in r3]; print(f"(`pg --version` process start: median {statistics.median(bl):.3f} s, {min(bl):.3f}-{max(bl):.3f})\n")
    print("| N or n | log inclusion CLI s | log consistency CLI s | chain: bytes | chain in-process s | chain CLI s |\n|---|---|---|---|---|---|")
    for N in ["10","100","1000","10000","100000"]:
        f = lambda xs: f"{statistics.median(xs):.3f} ({min(xs):.3f}-{max(xs):.3f})"
        ip = [t for r in r3 for t in r["chain"][N]["inproc_s"]]
        print(f"| {N} | {f([r['log_cli'][N]['inclusion']['s'] for r in r3])} rc={sorted({r['log_cli'][N]['inclusion']['rc'] for r in r3})} | {f([r['log_cli'][N]['consistency']['s'] for r in r3])} rc={sorted({r['log_cli'][N]['consistency']['rc'] for r in r3})} | {r3[0]['chain'][N]['bytes']} | {f(ip)} ok={all(r['chain'][N]['ok'] for r in r3)} | {f([r['chain'][N]['cli_s'] for r in r3])} rc={sorted({r['chain'][N]['cli_rc'] for r in r3})} |")
