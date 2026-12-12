# UC-09 Diagrams: Real-to-Sim Onboarding and System Identification

Source: `../UC-09-real-to-sim-onboarding-and-system-id.md`. Facts used: `pg realtosim` (build/run/verify), `pg sysid` (synth/fit/verify), scene import MJCF/URDF, **mock reconstructor only** (no real photo-to-sim tool integrated), the first fixture is the upstream sample kitchen (`examples/real_to_sim/sample_kitchen`), hostile-input hardening, `over_wide_ratio` has no default and is an adopter decision, run-manifest is unauthenticated.

## 1. Architecture: real-to-sim and sysid loop
*Physical logs calibrate the simulation; refined ranges become a new suite version.*
```mermaid
flowchart LR
  subgraph Real["Customer site"]
    CAP["Capture bundle: scene files, consent flag"]
    LOGS["Actuator logs jsonl"]
  end
  CAP -->|pg realtosim build| SCN["Scene dir + scene hash"]
  SCN -->|pg realtosim run| SC1["Scorecard 1.1.0 with manifest.scene"]
  LOGS -->|pg sysid fit with embodiment + config| FIT["Fit report: strength, friction, delay + CIs"]
  FIT --> RS["Range status per randomisation range"]
  RS -->|narrow, widen, move| SUITE2["New suite version"]
  SUITE2 --> RUNB["Run old and new policy, same seed"]
  RUNB -->|pg recert| RC["Comparison report"]
  SC1 --> RC
```

## 2. Process flowchart: onboarding
*Consent and determinism gates come before any scoring.*
```mermaid
flowchart TD
  A["Receive bundle (first fixture: upstream sample_kitchen copy)"] --> B{"operator_consent true?"}
  B -- no --> X1["REFUSE"]
  B -- yes --> C{"Hostile-input checks pass? path, link, DOCTYPE, include"}
  C -- no --> X2["REJECT before compile"]
  C -- yes --> D["pg realtosim build"]
  D --> E{"Determinism check passes?"}
  E -- no --> X3["Investigate model"]
  E -- yes --> F["Review defaulted list"]
  F --> G{"Each default justified or replaced?"}
  G -- no --> F
  G -- yes --> H["pg realtosim run: nominal + perturbations"]
  H --> I["pg realtosim verify"]
  I --> J{"Hash matches?"}
  J -- no --> X4["Scene edited: refuse"]
  J -- yes --> K["Scorecard bound to scene hash"]
```

## 3. Sequence: system-ID calibration
*Synthetic rehearsal comes first so the pipeline is trusted before real data is used.*
```mermaid
sequenceDiagram
  participant Eng as Engineer
  participant Sy as pg sysid
  participant Rev as Reviewer
  Eng->>Sy: sysid synth spec.json to log + truth
  Eng->>Sy: sysid fit log --config cfg --embodiment m.json
  Sy-->>Eng: report: true values inside CIs?
  Eng->>Sy: sysid verify report
  Sy-->>Eng: digest ok
  Note over Eng,Sy: rehearsal passed, now real logs
  Eng->>Sy: sysid fit real logs
  Sy-->>Eng: fits, rejected joints with reasons, range status
  Eng->>Rev: status table: over_wide, does_not_cover, disjoint
  Rev-->>Eng: keep, narrow, widen, or move per range
```

## 4. State / decision diagram: randomisation range status
*Source statuses (docs/system-id.md): disjoint, does_not_cover, over_wide, ok, contains. `ok` and `over_wide` need the adopter's own `over_wide_ratio` (no default); without it a covering range is reported as `contains`.*
```mermaid
stateDiagram-v2
  [*] --> Compared
  Compared --> Disjoint: range and CI do not overlap
  Compared --> DoesNotCover: overlap, part of CI outside range
  Compared --> RangeContainsCI: range contains CI
  RangeContainsCI --> Contains: over_wide_ratio not configured, no width judgement
  RangeContainsCI --> Ok: ratio configured, range not over wide
  RangeContainsCI --> OverWide: ratio configured, range wider than ratio times CI
  Contains --> Keep
  Ok --> Keep
  DoesNotCover --> Widen
  Disjoint --> Move
  OverWide --> Narrow
  Keep --> NewSuiteVersion
  Widen --> NewSuiteVersion
  Move --> NewSuiteVersion
  Narrow --> NewSuiteVersion
  NewSuiteVersion --> [*]
```

## 5. Synthetic rehearsal and range-status flow
*Fixture F9a is upstream's `examples/sysid/synthetic-spec.json` (upstream CI checks its true values lie inside the fitted intervals); F9b is the adopter's edit of upstream `fit-config.json` with `over_wide_ratio: 3`, which is not an upstream default. Values are illustrative [VALIDATE]. `sysid` runs without MuJoCo; `realtosim build` needs it unless `--skip-compile`. Nothing here has been executed.*
```mermaid
flowchart TD
  SP["F9a: upstream examples/sysid/synthetic-spec.json, true strength, friction, delay"] --> SY["pg sysid synth spec.json --out leg.jsonl --truth truth.json"]
  SY --> FIT["pg sysid fit leg.jsonl --config fit.json"]
  CFG["F9b: fit-ranges.json, upstream fit-config.json plus over_wide_ratio 3 and three ranges"] --> FIT
  FIT --> REP["fit report: values, intervals, grades, digest"]
  REP --> V["pg sysid verify report"]
  V --> T10{"T9-10: true value from truth.json inside the reported interval?<br/>no percent tolerance is claimed"}
  REP --> T14{"T9-14: friction interval a to b against three test ranges"}
  T14 --> S1["range inside interval: kept"]
  T14 --> S2["range too narrow: flagged"]
  T14 --> S3["range wider than 3 times the interval: over wide"]
  REP --> T11["T9-11: rerun twice, sha256 of reports equal"]
  REP --> T13["T9-13: (a) gap in t_s is per-joint, that joint gets a reason, other joints fit, (b) swapped t_s and (c1) unknown measured_unit are whole-log errors, exit 1, no report, (c2) rad is a valid control with the position-like note, never interpolated"]
```
*Caption: the loop is rehearsed on synthetic data first, where the truth is known, before any real logs are used.*

## 6. Traceability matrix

Evidence follows `evidence/<TEST-ID>.txt` with sha256 of inputs listed (00 section 1.2b).

| Test ID | Acceptance criterion | Evidence artifact | Status |
|---|---|---|---|
| T9-01, T9-02 | AC1 scene build and determinism (T9-01 needs no mujoco) | scene dir, log | observed |
| T9-03, T9-04 | AC1 Scorecard 1.1.0 bound to scene hash; verify | Scorecard, output | observed |
| T9-05 | AC1 scene edit refused (`fixtures/uc09/fix_tol.py run/scene`, then `realtosim verify run/scorecard.json run/scene`) | `evidence/T9-05.txt` (expect `scene hash mismatch`) | observed |
| T9-06 | AC5 consent refused (`make_hostile_bundles.py` writes `kit-noconsent`) | `evidence/T9-06.txt` | observed |
| T9-07 | AC5 hostile bundles `h-a` to `h-e` and `h-e2`, each rejected within 30 s (`../`, symlink, hard link, FIFO, DOCTYPE, `<include>`); two independent reviewers confirmed on scratch runs that `--skip-compile` already reaches the markup and `<include>` screens, so the without-`--skip-compile` repeat for (e) is a cross-check only | `evidence/T9-07-a.txt` to `T9-07-e.txt` | observed (disposable directory only) |
| T9-08 | AC5 URL as `--agent` refused (offline) | error text | observed |
| T9-09, T9-15 | AC5 hashes only, no PII. T9-09: device kind and model must be absent from `run/scorecard.json` only (the docs say `run-manifest.json` holds them); bundle name absent from both, checked with `grep -wF kit` (not plain `grep -F kit`, which also matches the word kitchen); T9-15: grep for the PII-note text | grep output, review, `evidence/T9-09.txt` | observed |
| T9-10, T9-11, T9-12 | AC3 synthetic rehearsal with upstream F9a (true values inside intervals; delay interval widened by `dt/2`), byte-identical re-fit, verify | reports, truth.json, `evidence/T9-10.txt` to `T9-12.txt` | observed (F9a is upstream's) |
| T9-13 | AC3 bad logs, never interpolated: (a) per-joint gap, (b) swapped `t_s` whole-log, (c1) unknown unit whole-log, (c2) `rad` valid control (`make_bad_logs.py`) | `evidence/T9-13-a.txt`, `T9-13-b.txt`, `T9-13-c1.txt`, `T9-13-c2.txt` | observed on the generated logs |
| T9-14 | AC4, AC6 range statuses `over_wide`, `does_not_cover`, `disjoint` with `make_fit_ranges.py` (`over_wide_ratio: 3`, ranges `[a-10w, b+10w]`, `[a, a+w/2]`, `[b+w, b+2w]`) | status table read from the report's `randomisation[]` entries, `evidence/T9-14.txt` | observed after T9-10 |
| N9-1 to N9-6 | AC5, AC6 abuse cases and claim limits (N9-3 and N9-4 are known gaps) | review notes | review |

Upstream doc inconsistency: one page says `realtosim run` writes Scorecard v0, another says 1.1.0; observed on 0.4.2: 1.1.0 with `manifest.scene`.

*The generators in `fixtures/uc09/` were run on 0.4.2 (UC-09 section 7c).*
