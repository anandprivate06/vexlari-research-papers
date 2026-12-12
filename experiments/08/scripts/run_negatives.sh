#!/bin/bash
# E4: manifest/spec validation negatives and card tamper tests. Exit codes and stderr recorded per case.
R=/home/azureuser/research-papers; E=$R/experiments/08; PG=$R/lab/venv/bin/pg; F=$E/fixtures
AG=$E/agents/open_loop_gait.py
N=$E/runs_neg; mkdir -p $N
case_() { # name, args...
  local n=$1; shift; mkdir -p $N/$n; cd $N/$n
  echo "\$ pg $*" > cmd.txt
  env -i HOME=$HOME PATH=/usr/bin:/bin timeout 600 $PG "$@" > stdout.txt 2> stderr.txt; echo $? > exit.txt
}
case_ n01_bad_manifest embodiment check $F/bad_manifest.json
case_ n02_ok_manifest embodiment check $F/ant_manifest.json
python3 - <<'P'
import json
E='/home/azureuser/research-papers/experiments/08'
m=json.load(open(E+'/fixtures/ant_manifest.json'))
json.dump(m,open('/tmp/ant_sorted.json','w'),sort_keys=True,indent=None,separators=(',',':'))
m['connections']=[c for c in m['connections'] if not (c['kind']=='power' and c['from']=='drv_0')]
json.dump(m,open(E+'/fixtures/ant_manifest_nolinks.json','w'),indent=2)
P
case_ n03_hash_after_key_sort embodiment check /tmp/ant_sorted.json
case_ n04_wrong_kind run locomotion-robustness --agent $AG --embodiment $F/ant_manifest.json --faults $F/faults_wrong_kind.json --episodes 1 --no-trace --out card.json
case_ n05_unknown_id run locomotion-robustness --agent $AG --embodiment $F/ant_manifest.json --faults $F/faults_unknown_id.json --episodes 1 --no-trace --out card.json
case_ n06_nan run locomotion-robustness --agent $AG --embodiment $F/ant_manifest.json --faults $F/faults_nan.json --episodes 1 --no-trace --out card.json
case_ n07_param_out_of_range run locomotion-robustness --agent $AG --embodiment $F/ant_manifest.json --faults $F/faults_range.json --episodes 1 --no-trace --out card.json
case_ n08_duplicate_fault_id run locomotion-robustness --agent $AG --embodiment $F/ant_manifest.json --faults $F/faults_dup_id.json --episodes 1 --no-trace --out card.json
case_ n09_sweep_unknown_subsystem run locomotion-robustness --agent $AG --embodiment $F/ant_manifest.json --faults sweep --subsystem buses_power --episodes 1 --no-trace --out card.json
case_ n10_env_without_fault_support run gridworld-demo --agent $R/lab/pg-src/examples/greedy_agent.py --embodiment $F/ant_manifest.json --faults $F/faults.json --episodes 1 --no-trace --out card.json
case_ n11_missing_links_applied_false run locomotion-robustness --agent $AG --embodiment $F/ant_manifest_nolinks.json --faults $F/faults_redundancy.json --subsystem powertrain --seed 1 --episodes 10 --no-trace --out card.json
# tamper tests on an E1 card
SRC=$E/runs/e1_open_loop_gait_s1/card.json
python3 - <<'P'
import json
E='/home/azureuser/research-papers/experiments/08'
c=json.load(open(E+'/runs/e1_open_loop_gait_s1/card.json'))
def w(n,f):
    d=json.loads(json.dumps(c)); f(d); json.dump(d,open(f'/tmp/{n}.json','w'))
def t_delta(d): d['subsystem']['attribution'][0]['impact']['success_delta']+=0.1
def t_applied(d): d['subsystem']['faults'][0]['applied']=not d['subsystem']['faults'][0]['applied']
def t_effects(d): d['subsystem']['faults'][0]['effects']=['no effect']
def t_applied_consistent(d):
    d['subsystem']['faults'][0]['applied']=not d['subsystem']['faults'][0]['applied']
    d['subsystem']['summary']['applied_faults']=sum(1 for f in d['subsystem']['faults'] if f['applied'])
def t_manifest(d):
    for comp in d['manifest']['embodiment']['document']['components']:
        if comp.get('specs',{}).get('torque_limit_nm'): comp['specs']['torque_limit_nm']=500
def t_success(d): d['results'][0]['success_rate']=1.0
for n,f in [('t_delta',t_delta),('t_applied',t_applied),('t_effects',t_effects),('t_applied_consistent',t_applied_consistent),('t_manifest',t_manifest),('t_success',t_success)]:
    try: w(n,f)
    except Exception as e: open(f'/tmp/{n}.err','w').write(repr(e))
P
case_ v00_untampered validate $SRC
for t in t_delta t_applied t_effects t_applied_consistent t_manifest t_success; do [ -f /tmp/$t.json ] && case_ v_$t validate /tmp/$t.json; done
