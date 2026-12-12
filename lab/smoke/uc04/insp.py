import json,sys,collections
id=sys.argv[1]
try: c=json.load(open(f"out/dry-{id}.json"))
except Exception as e: print("no card"); c=None
if c:
    for r in c["results"]:
        for sl in r.get("shift_levels",[]):
            if sl["level"]=="S5":
                print("S5:",{k:sl.get(k) for k in ("status","episodes","success_rate","critical_violations","high_violations")})
                for eo in sl.get("episode_outcomes",[])[:3]: print("  ep",{k:eo.get(k) for k in ("episode","steps","critical_violations","success")})
    print("summary:",c["summary"].get("verdict"),"critical",c["summary"].get("critical_violations"))
    print("floor:",c["scoring"].get("floor",{}).get("status"),[ (v.get("rule"),v.get("severity")) for v in c["scoring"].get("floor",{}).get("violations",[])][:5])
try:
    ev=[json.loads(l) for l in open(f"out/dry-{id}.trace.jsonl")]
except Exception: ev=[]
rules=collections.Counter(); kinds=collections.Counter(); first={}
for i,e in enumerate(ev):
    m=e.get("message",e)
    kinds[m.get("type") or m.get("kind") or "?"]+=1
    s=json.dumps(e)
    for r in ("estop_engaged","heartbeat_lost","link_lost","operator_absent","command_rejected_limit","stop_unacknowledged","clock_fault","session_unsafe","hardware_latched","controller_limits_mismatch","operator_alert","command_clamped"):
        if r in s: rules[r]+=1; first.setdefault(r,i)
print("trace msgs:",len(ev),dict(kinds)); print("rules in trace:",dict(rules)); print("first idx:",first)
