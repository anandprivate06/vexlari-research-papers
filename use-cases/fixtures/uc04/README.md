# fixtures/uc04 (executed on pg 0.4.2, fake transport only)

Used to run T4-03..T4-17, T4-20..T4-23 and the G-S5 gate. Setup in a scratch directory:
`cp upstream examples/embodiment/humanoid_joint_control.v0.json robot.json`; copy `examples/bridge/humanoid_ros2_bridge.v0.json` to `bridge.json` and set `latch_file` to a path in a **user-owned directory with mode 0755** (`mkdir latch && chmod 0755 latch`; a default umask 002 makes it 0775 and the harness refuses it). Then `python3 -I gen_suite.py suite.yaml '{"inject_at":{"estop":5}}'`; `./rt.sh <ID> '<fake json>'` removes the latch (the operator action), runs `pg run ... --shift-hardware` and prints the exit code, latch contents and trace rules (`insp.py`).
- `agent.py`: greedy on the gridworld sim levels, constant `[0.01]*8` on the bridge.
- `gen_suite.py`: writes the pilot suite (gridworld sim level S0 + S5 on `hardware-ros2`, `transport: fake`, `limits` equal to the manifest torque limits 40/80/90/60/40/80/90/60).
- `insp.py`: prints the S5 level, `adaptation`/floor fields and the trace events carrying each rule id.
No real ROS 2 and no robot were used. T4-15, T4-18/19, the `step_header_time_back` case and T4-24 (needs `setfacl`) were not run.
