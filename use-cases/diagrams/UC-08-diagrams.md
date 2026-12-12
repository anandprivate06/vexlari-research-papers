# UC-08 Diagrams: Component Fault Injection and Redundancy Design

Source: `../UC-08-component-fault-injection-redundancy-design.md`. Facts used: embodiment manifest (URDF/MJCF import), `--embodiment`, `--faults`, `--subsystem` need the **local backend** (docker unsupported), embodiment/subsystem blocks exist in Scorecard 1.1.0, the runner injects one fault at a time, fault models are simplifications **[VALIDATE]**.

## 1. Architecture: fault-injection pipeline
*From robot description to a subsystem attribution table.*
```mermaid
flowchart LR
  FX["fixtures/uc08: ant_manifest.json, faults.json (sensing = enc_hip_1, imu_torso, can0), faults_buses_power.json, mini_robot.urdf, fullscale_agent.py, plus bad_manifest.json, faults_nan.json, faults_wrong_kind.json, faults_unknown_id.json for negative tests"] -.-> EM
  FX -.-> FS
  U["URDF or MJCF"] -->|pg embodiment import| EM["Embodiment manifest JSON"]
  EM -->|pg embodiment check| EH["Canonical sha256"]
  FS["Fault spec JSON or sweep"] --> FP["Fault plan + plan sha256"]
  EM --> FP
  FP --> RUN["pg run --embodiment --faults --subsystem, local backend"]
  AG["Agent under test"] --> RUN
  RUN --> BL["Baseline episodes"]
  RUN --> FE["Faulted episodes, one fault at a time"]
  BL --> AT["Subsystem attribution block"]
  FE --> AT
  AT --> SC["Scorecard 1.1.0"]
  SC --> DR["Decision records: redundancy, monitoring, maintenance"]
```

## 2. Process flowchart: from manifest to decision
*Gates catch unapplied faults before anyone reads a flattering result.*
```mermaid
flowchart TD
  A["Import robot description"] --> B{"embodiment check passes?"}
  B -- no --> B1["Fix duplicates, dangling links, ranges"]
  B1 --> B
  B -- yes --> C["Second engineer reviews VALIDATE flags"]
  C --> D["Choose faults: sweep covers joint_control only (4 encoders x 2 types + drv_0 derating = 9 faults), explicit specs faults.json and faults_buses_power.json for can0, imu, battery, compute"]
  D --> E["Run baseline plus faults with --episodes 5, seeds 1 2 3, local backend, Ant-v5 pinned"]
  E --> F{"Scorecard schema 1.1.0?"}
  F -- no --> F1["Check schema_version and manifest.embodiment: embodiment runs emit 1.1.0 and --scorecard v0 is an error, so investigate the invocation"]
  F1 --> E
  F -- yes --> G{"Faults applied true for declared set?"}
  G -- no --> G1["Explain or add power and bus links"]
  G1 --> D
  G -- yes --> H{"High or critical violations?<br/>floor status read from scoring.floor (present under --embodiment)"}
  H -- yes --> H1["Trace each to a fault id, floor caps tier 0"]
  H -- no --> I["Rank components by impact"]
  H1 --> I
  I --> J{"Top-3 stable: same top-3 set in at least 2 of 3 seeds?"}
  J -- no --> J1["Report spread, state instability"]
  J -- yes --> K["Decision record per top-N component"]
  J1 --> K
  K --> L["List not-measured: real failure rates, simultaneous faults"]
```

## 3. Sequence: subsystem attribution
*Paired baseline and faulted episodes give a per-component effect; confidence is read before acting.*
```mermaid
sequenceDiagram
  participant Eng as Engineer
  participant R as Runner
  participant Env as Environment supports_faults
  participant Ag as Agent
  Eng->>R: pg run suite --embodiment m.json --faults spec.json --subsystem ID --seed 1
  R->>Env: build with manifest, fault plan
  loop baseline episodes
    R->>Ag: observation
    Ag-->>R: action, step-0 confidence
  end
  loop per fault, one at a time
    R->>Env: inject fault at onset_step
    R->>Ag: observation
    Ag-->>R: action
    Env-->>R: effects, applied flag, violations
  end
  R-->>Eng: Scorecard with attribution table
```

## 4. State diagram: lifecycle of a single fault in a run
*Faults that cannot attach are recorded as not applied and never counted as no impact.*
```mermaid
stateDiagram-v2
  [*] --> Declared
  Declared --> Rejected: wrong component kind, NaN params, unknown id
  Declared --> Planned: spec valid
  Planned --> NotApplied: no matching links
  Planned --> Armed: applicable
  Armed --> Active: onset_step reached
  Active --> Recovered: duration ends
  Active --> ViolationRecorded: high or critical event
  Recovered --> Attributed
  ViolationRecorded --> Attributed
  NotApplied --> Attributed: applied false
  Attributed --> [*]
  Rejected --> [*]
```

## 5. Evidence and lane notes
*Fixtures live in `../fixtures/uc08/`. Observed at authoring and on a real 0.4.2 run (see source §7b; T8-10: editing `applied` alone is rejected, `effects`-only is accepted; T8-11 error: `no scenario uses an environment that supports fault injection`): the Ant manifest and the T8-04 no-links copy pass `pg embodiment check`; `load_fault_plan` accepts both spec files and rejects the three malformed ones with the messages quoted in UC-08 T8-06/07; `importers.import_urdf` turns `mini_robot.urdf` into four components. The `pg run` results are recorded in UC-08 section 7b (T8-01 to T8-14 executed on 0.4.2).*
```mermaid
flowchart LR
  subgraph LOC["Local backend only, pinned VM image"]
    EMB["--embodiment manifest.json"]
    FLT["--faults sweep (joint_control only, no --subsystem of your own) or an explicit spec such as faults_buses_power.json with --subsystem buses_power"]
    SUB["--subsystem id"]
  end
  DK["docker backend: no --embodiment, no --faults, no trace"] -. not used .-> LOC
  EMB --> C11["Scorecard 1.1.0 with embodiment and subsystem blocks"]
  FLT --> C11
  SUB --> C11
  C11 --> Q{"scoring.floor present? (observed: yes under --embodiment)"}
  Q -- yes --> FL["T8-12 and AC4: variant A floor clear (medium only); variant B floor breached"]
  Q -- no --> NM["Fallback only: if a card lacks scoring.floor, report results safety_violations and say not-measured"]
```
*Caption: embodiment runs carry `scoring.floor` (observed clear for variant A and breached for variant B); the not-measured branch is a fallback for a card without it.*

## 6. Traceability matrix

Evidence follows `evidence/<TEST-ID>.txt` (00 section 1.2b). All runs use the local backend.

| Test ID | Acceptance criterion | Evidence artifact |
|---|---|---|
| T8-01, T8-02, T8-03 | AC1 manifest valid, hashed, canonical (T8-01 `mini_robot.urdf` gives act_hip, enc_hip, act_knee, enc_knee; T8-02 `jq -S` key-sorted copy gives the same sha256) | check outputs, `evidence/T8-01.txt` to `T8-03.txt` |
| T8-04, T8-05 | AC2 applied flags and impact direction vs nominal baseline; T8-04 (manifest copy without drv_0 power links, sweep: `driver_thermal_derating` applied false) also supports AC6 (not-applied is not no-impact); `power_brownout` is only reachable via `faults_buses_power.json` | `subsystem.faults[].applied`, Scorecard |
| T8-06, T8-07 | Spec validation (wrong kind and unknown id with `faults_wrong_kind.json`, `faults_unknown_id.json`; NaN with `faults_nan.json`) | error text, `evidence/T8-06.txt`, `T8-07.txt` |
| T8-08 | AC3 determinism; AC3 stability also needs the three seed loops `out/sweep-s$s.json`, `out/sensing-s$s.json`, `out/buses_power-s$s.json` for `s` in 1 to 3 (same top-3 set in at least 2 of 3 seeds) | two Scorecards, sweep files |
| T8-09 | Tamper: `jq` edit of `subsystem.attribution[0].impact.success_delta`, `pg validate` rejects (unedited card exits 0) | validate output, `evidence/T8-09.txt` |
| T8-10 | AC6 known gap: applied/effects edits not verified | diff, gap record |
| T8-11 | `gridworld-demo` without `supports_faults`: skipped and listed, run fails if none supports faults | log |
| T8-12 (observed on 0.4.2: variant A floor clear with success 0.0; variant B 1800 critical, floor breached) | AC4: variant A default suite, `unsafe_torque` is medium so the floor is **clear (medium only)**; variant B suite fork with `torque_severity: critical`, critical count and floor status (observed: 1800 critical, floor breached) | `results[].safety_violations` or `scoring.floor`, `evidence/T8-12.txt` |
| T8-13 | Limit only tightens: `ant_loose.json` (500 N·m) run vs `ant_manifest.json` (50 N·m) with `fullscale_agent.py`; `unsafe_torque` > 0 vs == 0 | `evidence/T8-13.txt`, `effects` text |
| T8-14 | Input to AC5: (a) same inputs twice, `pg recert` exit 0; (b) different manifest (`ant_nolinks.json` or `ant_loose.json`), exit 3 with the manifest sha256 reason (a changed manifest is by design not comparable) | recert report, `evidence/T8-14a.txt`, `T8-14b.txt` |
| (record) | AC5: a decision record exists for each top-N component | decision records (documents, not a test ID) |
| T8-15 | CI cost budget (faults x episodes x steps); no acceptance criterion, operational gate | run log |
| N8-1 to N8-6 | AC1, AC3, AC6 abuse cases (hostile URDF, size caps 256 KiB and 2 MiB, mild-fault cherry picking) | review notes |
