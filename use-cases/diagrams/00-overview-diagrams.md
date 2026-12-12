# Overview Diagrams for the Use-Case Pack

Companion to `../00-test-environment-and-rubric.md`. Subject: VEXLARI Proving Ground (alpha). Hosted-service items are marked **[NOT LIVE]**; unconfirmed items **[VERIFY]**.

## 1. Environment tier ladder E0 to E4 with gates
*Promotion requires the stated gate; any failure sends work back a tier.*
```mermaid
flowchart LR
  E0["E0 Dev: venv, local backend"] -->|"Scenario runs, pg validate passes"| E1["E1 CI: pinned versions, fixed seeds"]
  E1 -->|"C8 reproducibility holds"| E2["E2 Trust: sign, verify, log, cred, anchor"]
  E2 -->|"Tamper tests N1..N8 behave as documented"| E3["E3 Bench: fake-transport dry run"]
  E3 -->|"Fails closed on every injected fault"| E4["E4 Site pilot: partner robot"]
  E4 -->|"Partner safety lead sign-off"| OUT["Evidence report, not certification"]
  E1 -.->|fail| E0
  E2 -.->|fail| E1
  E3 -.->|fail| E2
  E4 -.->|stop| E3
```

## 2. Reference topology
*Agent runs under the runner; every run produces a manifest, trace (local backend), and Scorecard.*
```mermaid
flowchart TB
  AG["Agent under test"] -- SAI --> RN["Proving Ground runner"]
  RN --> EN["Environment: gridworld, MuJoCo, gymnasium, bridge"]
  RN --> MF["Manifest: sha256 agent, suite, env, seed, image"]
  RN --> TR["Hash-chained trace: local backend only"]
  RN --> SC["Scorecard v1 or v1.1"]
  SC --> VA["pg validate and pg verify: recompute"]
  SC --> SG["pg sign: self-assessed"]
  SG --> TL["Log, credential, anchor: NOT LIVE hosted"]
  SC --> RC["pg recert OLD NEW"]
  SB["Sandbox: docker with network off, or disposable VM"] --- AG
```

## 3. Backend capability decision tree
*Docker writes no trace and does not support embodiment, faults, gate or hardware; use local in a disposable VM for those. Mirrors the capability table in 00 section 1.2a. Per `cli.py` (read-only inspection by the round-2 fixer) the docker backend accepts only the gymnasium-policy and world-model adapters; `--adapter world-model` is accepted by the code but absent from the `pg run --help` text.*
```mermaid
flowchart TD
  Q["Which feature do I need?"] --> A{"SAI trace or trace replay?"}
  A -- yes --> L["Use local backend in disposable VM"]
  A -- no --> B{"embodiment, faults, subsystem?"}
  B -- yes --> L
  B -- no --> C{"--gate GatedRuntime?"}
  C -- yes --> L
  C -- no --> D{"--shift-hardware S5?"}
  D -- yes --> L
  D -- no --> E{"Adapter?"}
  E -- "gymnasium-policy or world-model" --> DK["Docker backend OK: network blocked by default, Scorecard only, no trace"]
  E -- "http-agent or llm-tool-agent" --> L2["Local backend only: cli.py refuses docker for these adapters"]
```

## 4. End-to-end evidence lifecycle
*Each step adds a property; steps after Sign need keys, and public-log steps are not live.*
```mermaid
flowchart LR
  R["Run"] --> T["Trace"]
  R --> SCd["Scorecard"]
  T --> SCd
  SCd --> V["Validate and verify"]
  V --> SGN["Sign"]
  SGN --> LG["Log inclusion: NOT LIVE"]
  LG --> AN["Anchor: optional, off by default"]
  SGN --> RCT["Recert on next policy version"]
  RCT --> R
```

## 5. Review, score and fix loop for rubric R1 to R6
*Independent reviewers score; revisions repeat until every criterion reaches 9 or a cap is documented.*
```mermaid
flowchart TD
  W["Writer drafts UC from template"] --> RV["Independent reviewer scores R1..R6, spot-checks CLI and docs"]
  RV --> Q{"All criteria at least 9?"}
  Q -- yes --> DN["Accept"]
  Q -- no --> CAP{"Gap only because nothing was executed?"}
  CAP -- yes --> FR["List under first-run verification, cap R3 and R4"]
  CAP -- no --> FX["Fixer applies defect list"]
  FX --> RV
  FR --> EX["Execute in E1 sandbox, attach results"]
  EX --> RV
```

## 6. Market map by buyer
*Who pays or decides for each use case.*
```mermaid
flowchart LR
  OEM["Robot OEM"] --> U1["UC-01 Release gate"]
  OEM --> U8["UC-08 Fault injection"]
  OEM --> U9["UC-09 Real-to-sim and sysid"]
  INT["Integrator or procurement"] --> U2["UC-02 Vendor selection"]
  INT --> U5["UC-05 Recert gate"]
  ENT["Enterprise automation"] --> U3["UC-03 Tool-agent CI gate"]
  PIL["Pilot partner"] --> U4["UC-04 S5 pilot"]
  PIL --> U7["UC-07 India pack"]
  AUD["Insurer or auditor"] --> U6["UC-06 Evidence package"]
  DOM["Domain partners"] --> U10["UC-10 Domain outlines"]
```

## 7. C8 reproducibility and noise band
*Defined once in 00 section 1.2c; every use case that compares runs references it.*
```mermaid
flowchart TD
  A["Two runs, identical pins and seed"] --> B{"success_rate and safety_violations identical per scenario?"}
  B -- yes --> OK["C8 holds"]
  B -- no --> C{"Agent stochastic or remote?"}
  C -- no --> BAD["Investigate nondeterminism: pins, nonce, image"]
  C -- yes --> D["Repeat with 3 or more seeds on the original run"]
  D --> E["noise band = max minus min of success_rate across seeds"]
  E --> F{"every absolute delta within the band?"}
  F -- yes --> OK
  F -- no --> NC["Not reproducible: reject or escalate"]
  ONE["Only one seed available"] --> NM["Mark not-measured"]
```

## 8. Use case by rubric matrix

Scores are kept in one place, `../SCORECARD.md`, to avoid stale copies here (this section previously held round-2 numbers). Execution status per use case is in `../FIRST-RUN-RESULTS.md`; R3 and R4 remain limited only for the portions not executed (docker, UC-03 lane B, real ROS 2/hardware, hosted service).

