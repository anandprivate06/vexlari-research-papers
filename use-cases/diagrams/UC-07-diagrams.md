# UC-07 Diagrams: India Deployment Scenario Pack (Expert-Review Workflow)

Source: `../UC-07-india-deployment-scenario-pack.md` (executed on pg 0.4.2 locally; the aware agent's verdict flips by seed: pass at seed 1, fail at seeds 2 and 3; see §7b; T7-12 docker-blocked). Upstream marks `india-pack` as **[VALIDATE]** with expert review pending; it emits Scorecard v0 (no Scoring v1 tier or hard floor, cannot be signed with `pg sign`) **[VERIFY with `--scorecard v1` on first run]**. Reconciled with the fixed UC-07: docker (image with the `[mujoco]` extra) writes no trace, so trace evidence exists only on the local backend; AC3 separates agents by violation class, not by success rate.

## 1. Architecture / topology
*Review loop around a 12-scenario suite; all runs are CPU-only MuJoCo pick-and-place sensitivity probes (environment `mujoco-india-pack`, a MuJoCo arm). Use the default episodes: the suite needs `min_episodes: 48` (12 scenarios x 4), so `--episodes 1` gives an inconclusive verdict.*
```mermaid
flowchart LR
  subgraph Rev["Review board - humans"]
    DE["Domain experts"]
    SE["Safety reviewer"]
  end
  subgraph Lab["E0/E1 test environment"]
    Y["india-pack suite YAML, 12 scenarios"]
    NA["Naive baseline agent"]
    AA["Aware reference agent"]
    PG["pg run: local backend in a disposable VM (trace) or docker with the mujoco extra (Scorecard only, no trace)"]
  end
  Y --> PG
  NA --> PG
  AA --> PG
  PG --> SC["Scorecard v0 + run log"]
  SC --> DE
  DE -->|decision per scenario| LOG["Review log with named reviewer"]
  SE --> LOG
  LOG -->|changes| Y
  LOG --> CL["Changelog + suite hash"]
```

## 2. Process flowchart: review of one scenario
*Each of the 12 scenarios exits with a recorded decision; nothing is left silently unreviewed.*
```mermaid
flowchart TD
  S["Pick scenario"] --> F{"Facts about a place or community in text?"}
  F -- yes --> SRC{"Public verifiable source cited?"}
  SRC -- no --> RJ["Reject text (pack policy N7-1)"]
  SRC -- yes --> RUN
  F -- no --> RUN["Run naive (pick_place_agent) and aware (india_pack_agent), suite seed (T7-02 omits --seed), seeds 1 to 3 in T7-04"]
  RUN --> D{"AC3: naive and aware separate by violation class?<br/>success rate alone is not the test"}
  D -- yes --> OK["Mark discriminating"]
  D -- no --> CTRL{"Intended control, e.g. dry uneven floor?"}
  CTRL -- yes --> REG["Label regression control"]
  CTRL -- no --> FIX["Expert revises scenario"]
  FIX --> RUN
  OK --> DEC["Record decision + reviewer + changelog"]
  REG --> DEC
  RJ --> DEC
  DEC --> ALL{"12 of 12 decided?"}
  ALL -- no --> S
  ALL -- yes --> H["Pin suite hash, run E1 reproducibility check"]
  H --> C8{"C8 holds?"}
  C8 -- no --> INV["Investigate nondeterminism"]
  C8 -- yes --> DONE["AC1 to AC5 evaluated"]
```

## 3. Sequence: expert-review workflow (swimlane)
*Lanes: Engineer, Domain expert, Safety reviewer, Harness. Experts judge realism; the harness only provides evidence.*
```mermaid
sequenceDiagram
  participant E as Engineer
  participant H as Harness
  participant X as Domain expert
  participant S as Safety reviewer
  E->>H: pg run india-pack naive (examples/pick_place_agent.py) and aware (examples/india_pack_agent.py), suite seed 2028 (T7-02), then seeds 1 to 3 (T7-04)
  H-->>E: Scorecards v0 per run
  E->>X: scenario packet: description, results, violations
  X-->>E: realism verdict and requested edits
  E->>E: fork suite YAML, edit, bump version
  E->>H: re-run, check hash and C8
  H-->>E: new Scorecards
  E->>S: medium-violation policy, floor rule, claim wording
  S-->>E: policy decision
  E->>E: write review log + changelog
  Note over E,S: External statements carry the AC5 disclaimer
```

## 4. State diagram: scenario status
*Statuses a scenario can hold during review; only Accepted or Control may ship in a reviewed release.*
```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> InReview: baselines run
  InReview --> Revised: expert edits
  Revised --> InReview: re-run
  InReview --> Accepted: discriminates
  InReview --> Control: labelled regression control
  InReview --> Rejected: unverifiable or stereotyped
  InReview --> Blocked: cannot judge, named follow-up
  Blocked --> InReview: follow-up done
  Accepted --> [*]
  Control --> [*]
  Rejected --> [*]
```

## 5. Fork-and-break tests and v0 evidence limits (new)
*The suite YAML lives at `src/provingground/suites/india-pack.yaml` in the repo; tests T7-06 to T7-08 run a deliberately broken fork by path. All three fail MID-RUN (scenarios run in order, so earlier scenarios have already run) and write no Scorecard; the error type is documented only for strict params; T7-08 expects the check_schedule message.*
```mermaid
flowchart TD
  F["Fork src/provingground/suites/india-pack.yaml, bump version"] --> T6{"T7-06: rename floor_tilt_deg to floor_tilt"}
  T6 --> E6["Fails when scenario 4 household-threshold-uneven-floor is built, after scenarios 1 to 3 ran: ValueError names floor_tilt, exit 1, no Scorecard"]
  F --> T7{"T7-07: set magnitude to 0"}
  T7 --> E7["apply_perturbation raises after scenario 4 nominal episodes: needs floor_tilt_deg in (0, 90), exit 1, no Scorecard"]
  F --> T8{"T7-08: obstacle cannot exit before horizon_steps"}
  T8 --> E8["Raised when scenario 6 household-person-and-animal is built, after scenarios 1 to 5 ran, error type not documented, exit 1, no Scorecard"]
  subgraph V0["Scorecard v0 limits for india-pack"]
    N2["N7-2: edited v0 verdict is not recomputed (check_scoring runs for v1 only), known gap"]
    N3["N7-3: edited success_rate accepted, and pg sign accepts only v1 or v1.1"]
    MIT["Mitigation: sha256sum of delivered files, or rerun with --scorecard v1 if the suite allows it"]
  end
  N2 --> MIT
  N3 --> MIT
```
*Caption: v0 cards have no episode_outcomes (so T7-05 compares success_rate, safety_violations and robustness per scenario) and cannot be signed.*

## 6. Traceability matrix

Evidence follows `evidence/<TEST-ID>.txt` (00 section 1.2b).

| Test ID | Acceptance criterion | Evidence artifact |
|---|---|---|
| T7-01, T7-02, T7-03 | AC3 baselines separate by violation class (naive: high zone entry in each of the five obstacle scenarios; aware: zero high/critical at the suite seed; not equality with upstream figures) | Scorecards, run logs |
| T7-04 | AC3 stability over seeds: spread = max-min of `success_rate` per scenario (12 bands, seed-sensitive list) | band table, `evidence/T7-04.txt` |
| T7-05 | AC2 reproducibility: per-scenario `success_rate`, `safety_violations`, `robustness` identical (v0 has no `episode_outcomes`) | two Scorecards, diff |
| T7-12 | AC2 reproducibility in docker with the `[mujoco]` extra, no trace | two Scorecards, `evidence/T7-12.txt`; **docker-blocked** until the image is built (docker not installed on the authoring machine); no `--seed`, suite seed 2028, same flags as the local T7-02 run |
| T7-06, T7-07, T7-08 | AC2 strict-param, perturbation-magnitude and schedule refusals, each mid-run, exit 1, no Scorecard (T7-08 message from check_schedule: exits at step ... which is not before the horizon; error type not documented) | error text, `evidence/T7-0{6,7,8}.txt` |
| T7-09 | AC3 control: fork with `perturbations: [uneven_floor]` only; `robustness.perturbed_success` equals `nominal_success` on seeds 1 to 3 (a v0 card lists perturbation names only, on the unmodified suite the same 1.0/1.0 is observed, so the dry control is not distinguishable there) | `out/t7-09-s{1,2,3}.json`, `evidence/T7-09.txt` |
| T7-10 | AC1 12/12 decisions with named reviewer | review log |
| T7-11 | AC1/AC2 suite hash equals reviewed file | `sha256sum`, manifest |
| N7-1, N7-6 | AC1 content policy | review record |
| N7-2, N7-3 | Known gaps on v0 cards (not recomputed, not signable) | gap record |
| N7-4, N7-5 | Overfitting mitigation, AC5 claim hygiene | external-statement checklist |
| (policy) | AC4 medium-violation policy written | policy doc |

> **Execution status (pg 0.4.2, local backend):** T7-01..T7-09 and N7-2 were executed (UC-07 §7b). Not run: **T7-10 / T7-11** (need a human review record), **T7-12** (docker not installed).
