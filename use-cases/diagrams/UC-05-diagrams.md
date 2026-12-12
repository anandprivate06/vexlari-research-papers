# UC-05 Diagrams: Policy-Update Re-certification as a Regression Gate

Source: `../UC-05-policy-update-recertification-regression-gate.md` and upstream `docs/recert.md`. "Re-certification" means re-running evidence, not issuing a certificate. The local-backend scenarios were executed on pg 0.4.2 (see the use case §8b; the docker lane was not run; T5-10 not run). **[VERIFY]** marks items still unconfirmed.

> **Backend (resolved).** T5-07 to T5-09 use `--embodiment`, `--faults` and `--gate`, which need the **local backend** on trusted fixture agents. T5-01 to T5-06 and T5-10 to T5-24 use lane D (docker; T5-11/12 on the gridworld fixtures); T5-07 to T5-09 use lane L. The docker backend writes no trace (00 section 1.2a), so trace artifacts exist only for local runs. The report digest has no CLI check; verify it with `provingground.recert.verify_report`.

## 1. Topology: the sim-to-real loop and the CI gate

```mermaid
flowchart LR
  subgraph LOOP["Sim to real loop"]
    PHY["Physical trials S5 or pilot logs"]
    SYS["pg sysid fit and verify"]
    SUITE["Suite author narrows ranges, new suite version"]
    RETRAIN["Retrain outside Proving Ground"]
  end
  subgraph CI["CI gate"]
    OLD["pg run old policy, same suite and seed"]
    NEW["pg run new policy, same suite and seed"]
    VAL["pg validate both cards"]
    RC["pg recert OLD NEW"]
    POL["Adopter gate policy with noise band"]
  end
  PHY --> SYS --> SUITE --> RETRAIN --> NEW
  SUITE --> OLD
  OLD --> VAL
  NEW --> VAL
  VAL --> RC
  RC --> RJ["recert json, md, html and digest"]
  RJ --> POL
  POL --> HUMAN["Human approver reads Markdown"]
```
*Caption: both policies run on the same refined suite and seed; `pg recert` reports raw deltas and the adopter's own policy decides.*

## 2. Process flow of the CI gate

```mermaid
flowchart TD
  A["Retrain or patch"] --> B["Run old and new on same suite, seed, episodes"]
  B --> C["pg validate old and new"]
  C --> D{"Both valid?"}
  D -- no --> E1["Exit 1: invalid input"]
  D -- yes --> F["pg recert OLD NEW"]
  F --> G{"Exit code"}
  G -- "1 invalid or signature failure" --> E1
  G -- "3 not comparable" --> E2["Block: fix test mismatch, rerun"]
  G -- "0 comparable" --> H{"Rule 2: floor.transition newly_breached or changed,<br/>or levels_newly_breached or floor.increased non empty,<br/>or floor.adaptation_floor.direction is worse?"}
  H -- yes --> B1["BLOCK: new hard floor breach"]
  H -- no --> I{"Rule 3: tier_computed down<br/>or verdict pass to fail?"}
  I -- yes --> B2["BLOCK"]
  I -- no --> J{"Rule 4: delta above A/A noise band from T5-19?"}
  J -- "no" --> K["Treat as noise, record band and N seeds"]
  J -- yes --> L{"Rule 5: calibration drift, overconfidence<br/>or adaptation worse?"}
  L -- yes --> M["WARN: human review"]
  L -- no --> N["PASS: non regression evidence, not approval"]
  K --> L
```
*Caption: exit 3 is a failure in CI, never a success; floor breaches are checked before any improvement is considered.*

## 3. Sequence: run, compare, optional signature check

```mermaid
sequenceDiagram
  autonumber
  participant CI as CI job
  participant RN as Runner
  participant SC as Scorecards
  participant V as pg validate
  participant RC as pg recert
  participant H as Human approver
  CI->>RN: run old policy, seed 7
  RN->>SC: old.json
  CI->>RN: run new policy, seed 7
  RN->>SC: new.json
  CI->>V: validate old and new
  V-->>CI: exit 0 or 1
  CI->>RC: OLD NEW with json md html
  RC->>RC: comparability checks, then deltas
  RC->>RC: signature status per side, keys optional
  RC-->>CI: exit 0, 3 or 1 and report with digest
  CI->>CI: apply adopter policy and noise band
  CI-->>H: Markdown report and decision
```
*Caption: the same inputs give a byte-identical report, with no timestamp unless `--created-at` is passed.*

## 4. Comparability decision tree

```mermaid
flowchart TD
  S["Two Scorecards"] --> B1{"Same suite name, version and suite_hash?"}
  B1 -- no --> NC["comparable false: exit 3, NOT COMPARABLE banner, deltas still shown"]
  B1 -- yes --> B2{"Same seed and per scenario episodes?"}
  B2 -- no --> NC
  B2 -- yes --> B3{"Same ladder levels and hardware_opt_in?"}
  B3 -- no --> NC
  B3 -- yes --> B4{"Same embodiment sha256, scene hash,<br/>fault plan, subsystem id, gate hash?"}
  B4 -- no --> NC
  B4 -- yes --> B5{"Same scoring config and adaptation config hash<br/>when both present?"}
  B5 -- no --> NC
  B5 -- yes --> OK["comparable: exit 0"]
  OK --> W["Warnings only: harness version, schema, backend,<br/>python, platform, supplied nonce, assessment labels, v0 vs v1, image"]
```
*Caption: blocking checks versus warnings; an incomparable pair is still reported, under a banner.*

## 5. Signature handling (state view)

```mermaid
stateDiagram-v2
  [*] --> Unsigned
  [*] --> SignedNoKey
  [*] --> SignedWithKey
  [*] --> ClaimsVerified
  Unsigned --> Ok: no key supplied
  Unsigned --> Error: key supplied for unsigned card, exit 1
  SignedNoKey --> Noted: signature present, not checked
  SignedWithKey --> Ok: signature verifies, still self assessed
  SignedWithKey --> Error: signature fails, exit 1
  ClaimsVerified --> Error: claim not backed by pinned key, exit 1
  Ok --> [*]
  Noted --> [*]
  Error --> [*]
```
*Caption: a card claiming vexlari-verified without a pinned key is an error; the open-source keyset ships empty.*

## 6. Gate policy as a decision tree (new)

```mermaid
flowchart TD
  X["pg recert report json"] --> R1{"Rule 1: exit code not 0?"}
  R1 -- yes --> B1["BLOCK: not comparable or error"]
  R1 -- no --> R2{"Rule 2: floor.transition in newly_breached, changed?<br/>or levels_newly_breached non empty?<br/>or floor.increased non empty?<br/>or floor.adaptation_floor.direction is worse"}
  R2 -- yes --> B2["BLOCK: hard floor regression"]
  R2 -- no --> R3{"Rule 3: any tier array entry with direction worse<br/>keys scoring.tier_computed, scoring.verdict, summary.verdict?"}
  R3 -- yes --> B3["BLOCK"]
  R3 -- no --> R4{"Rule 4: every delta inside the noise band<br/>measured with 3 or more seeds?"}
  R4 -- yes --> N["Noise: no improvement accepted, record N and band"]
  R4 -- no --> R5{"Rule 5: calibration drift, overconfidence<br/>or adaptation speed not_recovered worse?"}
  R5 -- yes --> W["WARN: human review"]
  R5 -- no --> P["PASS: non regression evidence, not approval"]
  N --> R5
  P --> R6["Rule 6: report not measured where status is neither"]
  W --> R6
```
*Caption: the six rules of UC-05 section 9. Field names come from `docs/reference/recert-report.md`; `floor.adaptation_floor` and the `tier[]` array (`{key, old, new, changed, direction}`) are the fields rules 2 and 3 read. Thresholds are the adopter's own because upstream applies no significance test.*

## 7. Traceability matrix

Evidence follows `evidence/<TEST-ID>.txt` (00 section 1.2b). Lane D = docker, L = local.

| Test | Lane | Gate rule (UC-05 section 9) | Evidence artifact | Status note |
|---|---|---|---|---|
| T5-01 comparable pair | D | rule 1 | recert json, md, html | |
| T5-02 repeat comparison | D | gate reproducibility | equal sha256 | |
| T5-03 created-at | D | reproducibility | diff | |
| T5-04 different seed | D | rule 1 | report banner | |
| T5-05 different episodes (default 10 vs `--episodes 5`) | D | rule 1 | report | |
| T5-06 different suite version | D | rule 1 | report | suite copy made with `cp`/`sed`, run by path |
| T5-07 different embodiment | L | rule 1 | report | |
| T5-08 different fault plan | L | rule 1 | report | |
| T5-09 different gate | L | rule 1 | report | |
| T5-10 different harness only | D | warning handling | report | manual and optional: two venvs |
| T5-11 new floor breach at a shifted level (safe_bfs to greedy) | D | rule 2 | report headline | fixture `safe_bfs.py` in UC-05 section 8a; observed: `levels_newly_breached == [S4]`, S1 breached in both cards |
| T5-12 floor cleared (greedy to safe_bfs) | D | informational | report | `floor.levels_cleared` non empty; `floor.transition` observed `unchanged` for a ladder-only breach, with `levels_cleared == ["hazards-6x6:S4"]` |
| T5-13 edited card | D | rule 1 | validate output | |
| T5-14 signed cards and keys | D | signature status | report | |
| T5-15 corrupted signature | D | rule 1 | output | |
| T5-16 false verified claim | D | rule 1 | output | |
| T5-17 markdown injection | D | report safety | rendered report | input `x@evil.com ![a](http://e)` |
| T5-18 oversized key file | D | input hardening | output | `head -c 70000 /dev/urandom > big.pem` |
| T5-19 A/A noise band (nonce-only recert plus seed-spread by jq) | D | rule 4 noise band | 2 reports, 3 cards | defines the band; a deterministic agent may give 0 |
| T5-20 sysid synthetic | D | loop step 2 | `sysid.json`, truth | |
| T5-21 tier and verdict regression (swap the pair) | D | rule 3 | `regress.json` | `tier[]` entry with direction worse |
| T5-22 calibration warning (conf_hi vs conf_lo) | D | rule 5 | `cal.json` | warning, not a block; observed: `ece`, `overconfidence_rate`, `calibration_drift` null (all episodes succeeded); `brier`, `confidence_gap`, `reliability.calibration` moved |
| T5-23 v0 card vs v1 card | D | warning handling | report | observed exit 0, comparable, v0/v1 warning |
| T5-24 key for unsigned card, signed card without key | D | rule 1 (A5), signature status (A6) | outputs | A5 exit 1; A6 exit 0 with note |
| Rule 6 not measured | | not measured where status is neither | covered by T5-22 (neither/only_* statuses) and A2 | record per run |
