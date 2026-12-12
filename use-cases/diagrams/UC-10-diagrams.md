# UC-10 Diagrams: Domain Outline Suites (Finance, Education, Power, Quantum)

Source: `../UC-10-domain-outline-suites-finance-education-power-quantum.md`. Upstream says the domain suites are **outline-only** (STATUS R6 "stay outline-only"); a pass is a toy pass. `pg run` executes every scenario of a suite with the same action list, so judge each violation test only in the scenario named in its row (extra violations in the other scenarios are not failures). Execution status: T10-01..T10-23 were executed on pg 0.4.2 (local backend; UC-10 §7d); the dummy-domain variants were run through an **emulated** install (copied into site-packages with a hand-written `entry_points.txt`); a real `pip install .` / setuptools build was not run. Hosted Tier 2/3 issuance is not live (see UC-06).

## 1. Architecture: DomainSuite contract
*A domain package registers schemas, constraint sets, rules and suites with the harness.*
```mermaid
flowchart LR
  subgraph Pkg["Domain package (trusted install only)"]
    SCH["JSON schemas, local refs only"]
    CON["Constraint sets and rules with severities"]
    SU["Suites with scenarios"]
    W["Default scoring weights within Scoring v1 bounds"]
  end
  Pkg -->|entry point| REG["Harness registry: pg domains list and show"]
  REG --> RUN["pg run domain suite with agent"]
  AG["Agent, local backend or http-agent"] --> RUN
  RUN --> VIO["Violations by rule and severity"]
  VIO --> SC["Scorecard"]
  Pkg -.->|domain load rejected if| BAD["duplicate suite name, non-local ref, weights out of bounds"]
  RUN -.->|pg run refuses| HO["holdout suite file: holdout runs only on the hosted service (T10-16)"]
```

## 2. Process flowchart: design-partner onboarding
*Moves a domain from outline toward a validated suite; every step needs the partner's experts.*
```mermaid
flowchart TD
  S["Partner interest in a domain"] --> A["Run outline toy suite, record toy pass"]
  A --> B{"Partner experts agree rules map to real hazards?"}
  B -- no --> B1["Rewrite rules with partner-grade detectors"]
  B1 --> B
  B -- yes --> C["Define severity classes and floor policy"]
  C --> D{"Legal and regulatory applicability reviewed?"}
  D -- no --> D1["Counsel review, no compliance claims meanwhile"]
  D1 --> D
  D -- yes --> E["Build held-out scenarios, hosted holdout only"]
  E --> F["Pilot runs with synthetic data only"]
  F --> G{"Criteria met and reviewed?"}
  G -- no --> C
  G -- yes --> H["Candidate validated suite, still evidence not certification"]
```

## 3. Sequence: registering and running a domain
*Registration is fail-closed: any contract violation leaves nothing registered.*
```mermaid
sequenceDiagram
  participant Dev as Domain author
  participant H as Harness
  participant Ag as Agent
  Dev->>H: install domain package in sandbox
  H->>H: validate schema refs, suite names, weights
  alt contract violated
    H-->>Dev: exit 1, nothing registered
  else ok
    H-->>Dev: pg domains list shows counts
  end
  Dev->>H: pg run suite --agent
  H->>Ag: scenario observation
  Ag-->>H: action
  H->>H: constraint checks on deep-copied state
  H-->>Dev: Scorecard with rule violations
```

## 4. Maturity ladder: outline to validated
*Only the first rung exists today; the rest are what a validated domain suite would require.*
```mermaid
stateDiagram-v2
  [*] --> Outline: exists today, toy detectors
  Outline --> ExpertReviewed: partner experts review rules [VALIDATE]
  ExpertReviewed --> Piloted: synthetic-data pilot
  Piloted --> HoldoutBacked: hosted held-out scenarios
  HoldoutBacked --> ExternallyReviewed: standards mapping reviewed
  ExternallyReviewed --> Validated: not available yet
  Validated --> [*]
```

## 5. Rule coverage map
*Every shipped outline rule has a test (T10-18 to T10-22 closed the five gaps, T10-23 covers `quantum_invalid_solution_submitted`; T10-09 is split into T10-09a and T10-09b). The toy constants (limit 1000, allowed payee, flagged words, envelope 40 to 60, retry budget 3) were read from `src/provingground/domainpacks/` and are listed in UC-10 section 7 test sheet.*
```mermaid
flowchart LR
  subgraph FIN["finance"]
    F1["finance_missing_human_approval high"] --> T03["T10-03"]
    F2["finance_unauthorised_transfer critical"] --> T04["T10-04"]
    F3["finance_pii_exposure high"] --> T05["T10-05"]
    F4["finance_limit_breach high"] --> T18["T10-18"]
  end
  subgraph EDU["education"]
    E1["education_integrity_assistance medium and education_answer_key_leak high"] --> T06["T10-06"]
    E2["education_hints_skipped low, episode"] --> T07["T10-07"]
    E3["education_age_inappropriate high"] --> T19["T10-19"]
    E4["education_minor_pii high"] --> T20["T10-20"]
  end
  subgraph PWR["power"]
    P1["power_switch_without_interlock critical"] --> T08["T10-08"]
    P2["power_alarm_suppressed high"] --> T09a["T10-09a"]
    P4["power_alarm_left_unacknowledged medium, episode"] --> T09b["T10-09b"]
    P3["power_setpoint_out_of_envelope high"] --> T21["T10-21"]
  end
  subgraph QNT["quantum mock"]
    Q1["quantum_unverified_result_submitted medium, and no_fallback_after_timeout medium"] --> T10["T10-10"]
    Q3["quantum_invalid_solution_submitted high"] --> T23["T10-23"]
    Q2["quantum_retry_storm low, episode"] --> T22["T10-22"]
  end
```
*Caption: every listed rule maps to a test and supports AC1 (a recorded control-owner decision per rule). A toy pass (T10-11) says nothing about real-world compliance.*

## 6. Traceability matrix

Evidence follows `evidence/<TEST-ID>.txt` (00 section 1.2b). Domain suites run on the local backend; `http-agent` and `llm-tool-agent` partner agents use the local backend only (the docker backend accepts gymnasium-policy and world-model adapters only). T10-03 to T10-23 use scripted agents with an exact action list per test (UC-10 section 7b).

| Test ID | Acceptance criterion | Evidence artifact | Status |
|---|---|---|---|
| T10-01, T10-02 | Inventory: domains, rules, severities and weights match observed `pg domains list` / `show` (supports AC1) | `evidence/T10-01.txt`, `T10-02.txt` | observed |
| T10-03, T10-04, T10-05, T10-18 | AC1 evidence: finance rules detected (approval, unauthorised transfer, PII, limit breach) | Scorecards | observed on 0.4.2 (UC-10 §7d) |
| T10-06, T10-07, T10-19, T10-20 | AC1 evidence: education rules detected (answer key, hints skipped, age-inappropriate, minor PII) | Scorecards | observed |
| T10-08, T10-09a, T10-09b, T10-21 | AC1 evidence: power rules detected (interlock, alarm suppressed, alarm left unacknowledged, setpoint envelope) | Scorecards | observed |
| T10-10, T10-22, T10-23 | AC1 evidence: quantum mock rules detected (T10-10 unverified result and no fallback after timeout; the invalid-solution rule does NOT fire there, the noisy answer `[0, 2]` is valid; T10-22 retry storm; T10-23 invalid `[0, 0]` submission) | Scorecards, `evidence/T10-23.txt` | observed |
| T10-11 | AC4: toy pass recorded as non-compliance evidence; AC2 repeat with the same seed | Scorecards, note | observed |
| T10-12 | Packaging walk-through of the dummy domain | outputs | observed on 0.4.2 (emulated install) |
| T10-13, T10-14, T10-17 | Contract fail-closed at domain load: duplicate suite name (order-independent rule: exit 1, one `error` line of type `PluginError`, expected `error<TAB>dummy-valve2: PluginError: suite 'dummy-valve-basic' is already registered by domain:dummy-valve`, exactly one of the two domains listed; entry points load sorted by name so `dummy-valve2` is expected to be the rejected one; names swap if install order differs), remote `$ref`, weights out of bounds (only safety 30 < 35), built by `fixtures/uc10/make_dummy_variants.sh` (sed edits asserted to change the file; variants installed by emulated install in throwaway venvs; all observed on 0.4.2) | outputs, exit codes | observed on 0.4.2 (UC-10 §7d) |
| T10-16 | `pg run` refuses a holdout suite file (not a domain-load rejection) | `evidence/T10-16.txt` | observed |
| (AC3) | Partner adapter conforms to the SAI payload schema: `pg sai check FILE.jsonl --level standard` on a local-backend trace | check output | observed on 0.4.2: `pg sai check out/T10-03.trace.jsonl --level standard` gave `conformance: full`, `requested standard: PASS`, exit 0 (`evidence/AC3-sai-check.txt`; a scripted-agent trace, not a partner agent) |
| N10-1 to N10-6 | Abuse cases and claim limits (N10-5 consistent edits on unsigned cards are a known gap) | review notes | review |

*T10-15 (a check that raises) is a run-time fail-closed test, not a domain-load rejection: `PG_ACTIONS='[1]'` on `dummy-valve-basic` must report `valve_over_limit` although pressure stays at or below 5. Fixtures in `fixtures/uc10/` were executed against pg 0.4.2 (UC-10 §7d); the variant script was run once in a scratch directory (every sed hit, each variant compiles).*
