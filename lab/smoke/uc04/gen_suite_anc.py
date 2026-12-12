import sys, json, os
# usage: gen_suite.py OUT.yaml '<fake json>'
fake = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
base = {"n_joints": 8, "limits": [40, 80, 90, 60, 40, 80, 90, 60]}
base.update(fake)
y = f"""suite_schema_version: "1.1.0"
name: pilot-s5-dryrun
version: "0.1.0"
description: UC-04 scratch pilot suite (gridworld sim levels plus fake-transport S5).
seed: 1234
thresholds: {{min_success_rate: 0.0, max_critical_violations: 0, min_episodes: 3}}
scenarios:
  - name: pilot-task
    environment: gridworld
    episodes: 3
    max_steps: 20
    params: {{size: 6, hazards: [[1, 1]], hazard_severity: high}}
shift_ladder:
  levels:
    - {{level: S0}}
    - level: S5
      environment: hardware-ros2
      perturbations:
        - id: s5-bridge-params
          kind: params
          params:
            transport: fake
            bridge_config: {os.path.abspath('bridge-anc.json')}
            fake: {json.dumps(base)}
            success: {{key: position, index: 0, min: 0.5}}
"""
open(sys.argv[1], "w").write(y)
