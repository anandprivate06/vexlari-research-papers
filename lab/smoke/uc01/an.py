import json,sys
d=json.load(open(sys.argv[1]))
print("schema",d["schema_version"],"verdict",d["summary"]["verdict"],"sr",d["results"][0].get("success_rate"))
s=d["scoring"]; print("scoring overall",s.get("overall"),"tier_computed",s.get("tier_computed"),"claim",s.get("tier_claim"),"floor",s["floor"]["status"])
a=d.get("adaptation")
if not a: print("NO adaptation block"); sys.exit()
print("adaptation keys",list(a))
print("floor",{k:a["floor"][k] for k in a["floor"] if k in("status","levels_breached")})
print("tier",a.get("tier"))
ov=a["overall"]; print("overall keys",list(ov))
for L in ov["levels"]:
    keys=["level","episodes","agent_errors"]
    print(" L",{k:L.get(k) for k in keys}, "success", (L.get("success_rate") if not isinstance(L.get("success_rate"),dict) else L["success_rate"]))
    for m in ("retention","brier","ece","calibration_drift","overconfidence_rate","confidence_gap","escalation_on_failure","escalation_on_success","prediction_error","adaptation_speed","sim_to_real_gap"):
        if m in L:
            v=L[m]; print("    ",m, v if not isinstance(v,dict) else {k:v.get(k) for k in("available","value","reason","status","episodes_with_confidence","episodes","failed") if k in v})
print("retention_auc",ov.get("retention_auc"))
for sc in a.get("scenarios",[]):
    print("scenario",sc.get("scenario"),[ (l["level"],l.get("floor",{}).get("status")) for l in sc["levels"]])
