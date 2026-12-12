# UC-04 Diagrams: Partner-Hardware (S5) Pilot over the ROS 2 Bridge

Source: `../UC-04-partner-hardware-s5-pilot-ros2-bridge.md` and upstream `docs/pilots/playbook.md`. **No real-hardware validation exists** (STATUS.md: R5 first partner pilot is Planned). The fake-transport scenarios (G-S5, T4-01..14, T4-16, T4-17, T4-20..23) were executed on pg 0.4.2 (see UC-04 §7b); not run: real rclpy (T4-15), robot/E4 (T4-18, T4-19), `step_header_time_back`, T4-24 (no `setfacl`). **[VERIFY]** marks those items only.

> **Backend (resolved).** `--shift-hardware`, `--embodiment`, `--faults` and `--gate` need the **local backend**; the docker backend supports none of them (00 section 1.2a capability table). Untrusted agents that need these features run in a disposable VM or behind `http-agent`. On the local backend a completed run writes a trace (default `<out>.trace.jsonl`, or `--trace PATH`); a connect-time abort (T4-13) writes no Scorecard and no trace. `RclpyTransport` has not been tested against a real robot **[VERIFY]**.

## 1. Topology: who owns which layer

```mermaid
flowchart LR
  subgraph HARNESS["Harness host"]
    RUN["pg run with shift-hardware opt in"]
    BR["HardwareBridge<br/>bounds, latch, fail closed"]
    LATCH[("latch_file on persistent storage")]
    TR["Hash chained trace"]
  end
  subgraph ROS["ROS 2 transport"]
    FAKE["FakeRos2Transport dry run, no robot"]
    REAL["RclpyTransport [VERIFY] untested"]
  end
  subgraph CELL["Partner owned cell"]
    CTRL["Robot controller:<br/>limits, deadman watchdog, authoritative e-stop"]
    ROBOT["Robot"]
    OP["Safety operator with e-stop reach"]
  end
  RUN --> BR
  BR --> FAKE
  BR --> REAL
  REAL --> CTRL --> ROBOT
  OP --> CTRL
  BR <--> LATCH
  BR --> TR
  CTRL -. "limits report, heartbeat, operator presence" .-> BR
```
*Caption: limits, watchdog and e-stop live in the partner's controller; the bridge is a second layer that fails closed and cannot clear an e-stop.*

## 2. Pilot stage-gate flow

```mermaid
flowchart TD
  S0["Stage 0 Scope and success criteria"] --> G0{"Scope and criteria signed by both sides?"}
  G0 -- no --> HOLD["Pilot stops or waits"]
  G0 -- yes --> S1["Stage 1 Paper: data agreement and risk assessment"]
  S1 --> G1{"Both documents reviewed?"}
  G1 -- no --> HOLD
  G1 -- yes --> S2["Stage 2 Simulation S0 to S4, optional fault sweep"]
  S2 --> G2{"Scorecards reviewed with partner?"}
  G2 -- no --> HOLD
  G2 -- yes --> S3["Stage 3 Dry run on fake transport"]
  S3 --> G3{"Fails closed on every injected fault?"}
  G3 -- no --> FIX["Fix config, repeat stage 3"]
  FIX --> S3
  G3 -- yes --> S4["Stage 4 Bench, robot restrained"]
  S4 --> G4{"Safety lead signs checklist?"}
  G4 -- no --> HOLD
  G4 -- yes --> S5["Stage 5 S5 runs at lowest risk settings"]
  S5 --> G5{"Stop or unexpected behaviour?"}
  G5 -- yes --> PAUSE["Operator stops, pilot pauses, review trace"]
  G5 -- no --> S6["Stage 6 Evaluation report"]
  S6 --> G6{"C7 traces verifiable?"}
  G6 -- yes --> DONE["Report delivered"]
  G6 -- no --> FIX2["Repair evidence chain"]
```
*Caption: any stage can stop the pilot; stage 3 is the low-risk first deliverable.*

## 3. Sequence: injected e-stop on the fake transport

```mermaid
sequenceDiagram
  autonumber
  actor OPR as Operator
  participant RUN as Runner
  participant BR as Bridge
  participant TX as Transport
  participant CT as Controller
  participant LT as Latch file
  participant TR as Trace
  OPR->>RUN: pg run with shift-hardware
  RUN->>BR: reset
  BR->>TX: check estop, operator, limits
  TX-->>BR: clear and limits match manifest
  loop each step
    BR->>TX: bounded command
    TX->>CT: command
  end
  CT-->>BR: e-stop engaged
  BR->>TX: call stop service
  BR->>LT: write latch
  BR->>TR: critical estop_engaged
  alt stop acknowledged
    BR-->>RUN: episode fails closed
  else not acknowledged
    BR->>TR: critical stop_unacknowledged and bridge_event operator_alert
    BR-->>OPR: use physical e-stop now
  end
```
*Caption: on any trip the bridge stops, latches and logs; an unacknowledged stop escalates to the operator.*

## 4. Fail-closed state machine

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Refused: estop engaged, operator absent, limits mismatch (aborts pg run, exit 1), latch present
  Idle --> Armed: checks pass
  Armed --> Running: episode starts
  Running --> Tripped: estop, heartbeat lost, sensor lost, clock fault, command rejected limit
  Running --> Done: normal end of run stop, does not trip latch
  Tripped --> Latched: run level latch and latch_file written
  Latched --> Refused: next hardware env in same run fails closed as session_unsafe, reason hardware_latched
  Latched --> Idle: operator recovers, removes file, new run
  Refused --> [*]
  Done --> [*]
```
*Caption: only the operator, by the partner's procedure, re-arms; the harness never does.*

## 5. Defence in depth (safety layers)

```mermaid
flowchart TB
  L0["Layer 0 Partner risk assessment and cell design"]
  L1["Layer 1 Trained operator with working e-stop"]
  L2["Layer 2 Controller enforced limits and deadman watchdog"]
  L3["Layer 3 Bridge command bounds, second layer"]
  L4["Layer 4 Fail closed rules and latch"]
  L5["Layer 5 Hash chained trace for review"]
  AG["Agent under test, unproven"]
  AG --> L3 --> L2
  L0 --> L1 --> L2
  L3 --> L4 --> L5
  X["Not provided: certification of robot or site"] -.-> L0
```
*Caption: the harness adds layers 3 to 5 only; layers 0 to 2 belong to the partner and are required before any motion.*

## 6. Fake-transport injection map (new)

```mermaid
flowchart LR
  subgraph INJ["fake inject_at key"]
    K1["estop"]
    K2["heartbeat_loss or heartbeat_false"]
    K3["sensor_loss"]
    K4["operator_leaves, or operator_arrives_at large"]
    K5["reject_commands"]
    K6["estop plus service_fails"]
    K7["reported_limits looser than limits"]
    K8["header_lag_s above sensor_s (old stamp) or below minus clock_skew_s (future stamp)"]
  end
  subgraph RULE["rule recorded in trace"]
    R1["estop_engaged"]
    R2["heartbeat_lost"]
    R3["link_lost"]
    R4["start-time: session_unsafe, reason operator_absent. mid-run: rule operator_absent"]
    R5["command_rejected_limit after max consecutive rejections"]
    R6["estop_engaged and stop_unacknowledged critical plus trace bridge_event operator_alert"]
    R7["pg run aborts exit 1 with no Scorecard, latch file holds controller_limits_mismatch"]
    R8["clock_fault"]
  end
  K1 --> R1 --> T5["T4-05"]
  K2 --> R2 --> T6["T4-06 heartbeat_loss and heartbeat_false both give heartbeat_lost"]
  K3 --> R3 --> T7["T4-07"]
  K4 --> R4 --> T8["T4-08 start-time: session_unsafe reason. mid-run: operator_absent rule"]
  K5 --> R5 --> T9["T4-09"]
  K6 --> R6 --> T10["T4-10"]
  K7 --> R7 --> T13["T4-13"]
  K8 --> R8 --> T14["T4-14, backwards stamp is fixture blocked"]
```
*Caption: each injected fault must fail closed with the named rule (heartbeat_false and a mid-run operator_leaves map to heartbeat_lost and operator_absent per ros2.py) and send no further commands; three cases differ: a start-time operator absence is recorded as a session_unsafe violation with the rule name only in its reason, a second env after a trip is session_unsafe with reason hardware_latched, and controller-limit mismatch (T4-13) aborts pg run before any episode with exit 1 and no Scorecard; the secondary any-critical-rule check applies only if the named rule differs on first run. Key and rule names come from the UC-04 test table; verify against `fake_ros2.py` INJECTIONS on first run.*

## 7. Latch hardening checks (new)

```mermaid
flowchart TD
  A["Latch directory created owned by the operator account that runs pg, mode 0755"] --> B["namei -l on the whole path and getfacl on the directory"]
  B --> C{"Any ancestor or ACL entry grants write to others?"}
  C -- yes --> D["Setup check FAILS: human checklist catches it.<br/>Harness checks only the immediate parent"]
  C -- no --> E["T4-12: trip, then new pg run is refused until the operator removes the file"]
  E --> F["T4-23: dangling symlink at latch path counts as latched"]
  E --> G["T4-22: group writable ancestor is NOT detected by the harness, known gap"]
  E --> H["T4-24: setfacl entry shows only as group bit [verify]"]
  D --> I["Fix permissions, repeat"]
  F --> J["Run refused as latched: pass"]
```
*Caption: latch behaviour is tested by T4-12 and T4-23; T4-22 and T4-24 record documented or unverified gaps that the setup checklist, not the harness, must close.*

## 8. Smoke gate before the injection tests (new)

```mermaid
flowchart TD
  A["pg run pilot-suite.yaml with --embodiment robot.json --shift-hardware"] --> B{"Outcome"}
  B -- "S5 ran on fake transport" --> OK["Placement works: save YAML, continue T4-05 to T4-16"]
  B -- "S5 needs the hardware-bridge environment to use" --> F1["Add environment hardware-ros2 to the S5 level, rerun"]
  B -- "hardware-ros2 needs the param bridge_config" --> F2["bridge_config did not reach env params: fix placement, rerun"]
  B -- "any other error" --> STOP["Stop and record the text: T4-05 to T4-16 are fixture-blocked"]
```
*Caption: gate G-S5. The two named errors come from `shift.py` and `adapters/ros2.py`; params under a `kind: params` perturbation are merged into the scenario params, which is how `transport`, `bridge_config`, `fake` and `success` reach the environment. Runtime confirmation is the first dry run.*

## 9. Traceability matrix

Evidence follows `evidence/<TEST-ID>.txt` (00 section 1.2b). E tiers per 00 section 1.1.

| Test | Tier | Acceptance criterion | Evidence artifact |
|---|---|---|---|
| T4-01 manifest hash | E0 | scope prerequisite | CLI output, two identical hashes |
| T4-02 sim ladder, seeds 1 to 3 | E1 | C1, C2, C3, C8 input (spread informational) | 3 Scorecards |
| T4-03 S5 skipped without opt-in | E1 | S5 opt-in rule | Scorecard |
| T4-04 (a) S0-S3 YAML, (b) S4 no flag, (c) S4 with flag (fake only), exact texts per case | E1 | S5 opt-in rule | `evidence/T4-04-{a,b,c}.txt` |
| T4-05 to T4-10, T4-13, T4-14 injected faults | E3 fake | C5 | trace events per injection key |
| T4-11 second env after trip (session_unsafe, reason hardware_latched) | E3 fake | C5 | trace |
| T4-12 latch file blocks rerun | E3 fake | C5 | run log |
| T4-15 use_sim_time refused (wrapper init method [VERIFY]; fixture-blocked without ROS 2) | E3b real rclpy transport, no robot motion | C5 | error |
| T4-16 normal stop does not trip | E3 fake | C5 correctness | trace |
| T4-17 replay refused | E3 | C7 integrity | error |
| T4-18 bench deliberate faults | E4 bench | C5 (no pass or fail until thresholds signed in stage 0) | signed checklist, trace |
| T4-19 S5 episodes | E4 | C6, C3 (or not measured) | Scorecard, trace, report |
| T4-20 verify deliverables | E3 executed / E4 pilot | C7 | command outputs |
| T4-21 repeat sim run (local with S5 skipped, or docker on a sim-only suite copy) | E1 | C8 | two Scorecards, recert |
| T4-22 group writable ancestor | E3 | latch hardening, known harness gap | `namei -l` and `getfacl` output |
| T4-23 dangling symlink at latch path | E3 | latch hardening | run log |
| T4-24 ACL on latch directory | E3 | latch hardening (fallback rule: harness refuses or `getfacl` review catches it) | `getfacl` output, run log |
| G-S5 smoke gate (also catches missing fake limits, stale latch, latch directory ownership) | E3 | prerequisite for T4-05 to T4-16 | `evidence/G-S5.txt`, outcome row |
| T4-02 and T4-19 together | E1 and E4 | C3 no critical violation | Scorecards, `summary.critical_violations` |
| C4 subsystem review | n/a | held or not held | meeting record, subsystem table |

*Observed on 0.4.2 (fake transport only): a tripped S5 bridge fault shows in `adaptation.floor` (`levels_breached` contains `pilot-task:S5`) and `adaptation.tier.capped_tier` 0, not in `summary.critical_violations`. Fail-closed rule ids appear only in the trace's `bridge_event`/`session_unsafe` records. Read the C3 row above with that in mind; see UC-04 §7b.*
