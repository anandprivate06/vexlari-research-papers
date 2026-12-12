# fixtures/uc08

| File | Used by |
|---|---|
| `ant_manifest.json` | all UC-08 run tests (Gymnasium Ant-v5 placeholder manifest, 13 components, 12 connections) |
| `faults.json` | sensing spec (`enc_hip_1`, `imu_torso`, `can0` in subsystem `sensing`) |
| `faults_buses_power.json` | buses/power/compute/IMU spec (the sweep cannot reach these) |
| `bad_manifest.json`, `faults_wrong_kind.json`, `faults_unknown_id.json`, `faults_nan.json` | T8-03, T8-06, T8-07 |
| `mini_robot.urdf` | T8-01 (importer: act_hip, enc_hip, act_knee, enc_knee) |
| `fullscale_agent.py` | T8-12, T8-13 (`[1.0] * 8` every step; run in T8-12/T8-13 on 0.4.2) |

Status: all fixtures were used in the UC-08 §7b runs on pg 0.4.2 (local backend, `pg run` with `--embodiment`/`--faults`). Observed: the Ant manifest and the T8-04 no-links copy pass `pg embodiment check`; `bad_manifest.json` gives the four lines quoted in T8-03; `faults.json` and `faults_buses_power.json` run and report `applied: true` for the faults that reach a component (the no-links copy reports `drv_0` thermal derating `applied: false`); the three malformed specs raise the messages quoted in T8-06/07; `fullscale_agent.py` produced 1800 medium `unsafe_torque` violations in T8-12. Not run: the `max_faults` cap (64) check.
