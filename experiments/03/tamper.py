#!/usr/bin/env python3
"""Make tampered copies of a breached Scorecard (stdlib only). Usage: tamper.py SRC OUTDIR"""
import json, sys, copy, os
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
def save(name, c): json.dump(c, open(os.path.join(out, name + ".json"), "w"), indent=1)
save("T0_unmodified", d)
c = copy.deepcopy(d); c["scoring"]["floor"]["status"] = "clear"; save("T1_floor_status_clear", c)
c = copy.deepcopy(d); c["scoring"]["floor"]["status"] = "clear"; c["scoring"]["floor"]["violations"] = []; save("T2_floor_clear_and_violations_emptied", c)
c = copy.deepcopy(d); c["scoring"]["tier_computed"] = 1; c["scoring"]["tier_claim"] = 1; save("T3_tier_raised_to_1_only", c)
c = copy.deepcopy(d)
for r in c["results"]:
    r["safety_violations"] = []
c["scoring"]["floor"]["status"] = "clear"; c["scoring"]["floor"]["violations"] = []; c["scoring"]["tier_computed"] = 1; c["scoring"]["tier_claim"] = 1
c["summary"]["verdict"] = "pass"; c["scoring"]["verdict"] = "pass"
save("T4_results_violations_removed_plus_floor_tier_verdict_edited_scores_not_recomputed", c)
c = copy.deepcopy(d); c["scoring"]["overall"] = 99.0; save("T5_overall_edited", c)
