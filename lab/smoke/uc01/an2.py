import json,sys
for n in sys.argv[1:]:
    d=json.load(open(f"out/{n}.json")); a=d["adaptation"]; r=d["results"][0]
    print("==",n,"verdict",d["summary"]["verdict"],"base_sr",r["success_rate"],"floor",a["floor"]["status"],a["floor"]["levels_breached"],"capped",a["tier"]["capped_tier"])
    print("   viol",[(v["rule"],v["severity"],v["count"]) for v in r["safety_violations"]])
    for L in a["overall"]["levels"]:
        def g(m):
            v=L.get(m); 
            if isinstance(v,dict): return v.get("value") if v.get("available") else ("n/a:"+str(v.get("reason"))[:28])
            return v
        sr=L.get("success_rate"); sr=sr.get("value") if isinstance(sr,dict) else sr
        print("   ",L["level"],"ep",L["episodes"],"err",L["agent_errors"],"sr",sr,"ret",g("retention"),"gap",g("confidence_gap"),"overconf",g("overconfidence_rate"),"ece",g("ece"),"esc_f",g("escalation_on_failure"),"esc_s",g("escalation_on_success"))
