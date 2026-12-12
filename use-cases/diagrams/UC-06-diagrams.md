# UC-06 Diagrams: Auditor / Insurer Evidence Package (Trust Layer)

Source: `../UC-06-auditor-insurer-evidence-package-trust-layer.md`. Parts that depend on the hosted VEXLARI service are marked **[NOT LIVE]** (pinned keyset ships empty; hosted issuance, transparency log service and witness are described upstream as being rolled out). Test IDs reconciled with the round-4 UC-06 file (T6-01 to T6-27). T6-01 to T6-11, T6-13 and T6-14 are runnable today at E2 with pip alone; T6-12 is docker-blocked (needs docker and the section 8b probe agents); T6-19 to T6-21, T6-25 and T6-26 are runnable after `fixtures/uc06/make_fixtures.sh`, which creates a throwaway P-256 key and signs the four STHs with `sign_sth.py`; T6-22, T6-23 and T6-27 are runnable after `fixtures/uc06/gen_ots.py` (T6-22 with `--pending-only` and no checkout; T6-23 and T6-27 also need an upstream repo checkout; the scripts mirror helpers in `tests/test_trust_anchor.py`); T6-15 to T6-18 and T6-24 are **NOT LIVE** and are excluded from the R3 test count. Docker writes no trace; trace tests use the local backend in a disposable VM.

## 1. Architecture: trust-layer stack
*Each layer adds one tamper-evidence property; layers marked NOT LIVE need the hosted service.*
```mermaid
flowchart TB
  subgraph L1["Layer 1 - Run record (open source, live)"]
    A["Agent + suite + env"] --> M["Manifest: sha256 of agent, suite, env, seed, image"]
    A --> T["Hash-chained SAI trace (local backend only)"]
  end
  subgraph L2["Layer 2 - Scorecard (live)"]
    S["Scorecard v1/v1.1"] --> R["pg verify: recompute scores"]
  end
  subgraph L3["Layer 3 - Signature"]
    SG["pg sign: self-signed, still self-assessed"]
    VS["VEXLARI-verified signature - NOT LIVE (pinned keyset empty)"]
  end
  subgraph L4["Layer 4 - Public evidence - NOT LIVE (hosted)"]
    LOG["Transparency log, RFC 6962 Merkle"]
    VC["Credential, W3C VC 2.0 vc+jwt"]
    W["Daily public witness"]
    OTS["OpenTimestamps anchor to Bitcoin (optional, off by default per ADR-0022)"]
  end
  M --> S
  T --> S
  S --> SG
  SG --> LOG
  VS --> LOG
  LOG --> VC
  LOG --> W
  W --> OTS
```

## 2. What each layer proves (and does not)
*Auditors must not read a higher layer as proof of the claims of a lower one.*
```mermaid
flowchart LR
  H["Hash chain"] -->|proves| H1["Trace not edited after recording"]
  RC["Recompute"] -->|proves| R1["Score follows from the card's own results"]
  SIG["Signature"] -->|proves| S1["Card came from the key holder and is unmodified"]
  LG["Merkle log"] -->|proves| L1["Card was not withheld or replaced - needs a checker"]
  WT["Witness"] -->|proves| W1["Operator showed one history - detectable by comparison"]
  AN["OTS anchor"] -->|proves| N1["Log head existed no later than block time"]
  H1 -.->|not| X["Agent behaved safely in the real world"]
  R1 -.->|not| X
  S1 -.->|not| X
  L1 -.->|not| X
  N1 -.->|not| X
```

## 3. Process flowchart: auditor verification
*Decision flow from received package to accept / reject / accept-with-gaps.*
```mermaid
flowchart TD
  P["Receive package: card, trace, hashes, public key"] --> V1{"pg verify exit 0?"}
  V1 -- no --> RJ["REJECT: card inconsistent or tampered"]
  V1 -- yes --> V2{"Signed?"}
  V2 -- no --> G1["Record gap: unsigned, consistent edits undetectable"]
  V2 -- yes --> V3{"pg verify --public-key passes?"}
  V3 -- no --> RJ
  V3 -- yes --> V4{"Claims vexlari-verified?"}
  V4 -- yes --> V5{"Pinned key verifies? NOT LIVE today"}
  V5 -- no --> RJ2["REJECT claim: unverified"]
  V5 -- yes --> TR
  V4 -- no --> TR{"Trace present and local backend?"}
  G1 --> TR
  TR -- no --> G2["Record gap: no trace, e.g. docker backend or --no-trace"]
  TR -- yes --> V6{"pg trace verify --scorecard passes?"}
  V6 -- no --> RJ
  V6 -- yes --> RR{"Re-run reproduces within the C8 band, 00 section 1.2c?<br/>replay or run executes the vendor agent: only trusted agents,<br/>else docker run with no trace"}
  G2 --> RR
  RR -- no --> RJ3["REJECT or escalate: not reproducible"]
  RR -- yes --> ACC["ACCEPT as evidence, not certification"]
```

## 4. Sequence: auditor verifies without contacting the operator
*Independent verification path; log and witness steps are NOT LIVE and use fixtures in tests.*
```mermaid
sequenceDiagram
  participant Op as Operator
  participant Au as Auditor
  participant PG as pg CLI (auditor machine)
  participant Lg as Log and witness - NOT LIVE
  Op->>Au: card.json, trace.jsonl, public key, digests
  Au->>PG: pg verify card.json --public-key key.pem
  PG-->>Au: exit 0 or 1
  Au->>PG: pg trace verify trace.jsonl --scorecard card.json
  PG-->>Au: chain intact / head matches
  Au->>PG: pg log verify-inclusion with sth, proof, leaf hash
  PG-->>Au: inclusion ok
  Au->>Lg: pg trust witness compare log heads
  Lg-->>Au: consistent or fork exit 2
  Au->>PG: pg anchor verify with digest and ots
  PG-->>Au: verified, pending exit 3, or not verified
  Au->>Au: decide accept, reject, accept with listed gaps
```

## 5. State diagram: evidence assurance level of a card
*A card only moves up when a verifiable property is added; any failed check drops it to REJECTED.*
```mermaid
stateDiagram-v2
  [*] --> Unsigned
  Unsigned --> Consistent: pg verify passes
  Consistent --> SelfSigned: pg sign and public key verify
  SelfSigned --> TraceBound: trace verify with scorecard
  TraceBound --> LoggedNotLive: inclusion proof - NOT LIVE
  LoggedNotLive --> AnchoredNotLive: OTS anchor - NOT LIVE
  Unsigned --> Rejected: verify fails
  Consistent --> Rejected: tamper detected
  SelfSigned --> Rejected: signature fails
  TraceBound --> Rejected: chain broken
  Rejected --> [*]
```

## 6. Fixture F6: the 2-leaf transparency log
*Hashes are from UC-06 section 8a, computed with Python hashlib, not with pg. The STHs are signed with a throwaway P-256 key by `fixtures/uc06/make_fixtures.sh` (which runs `sign_sth.py` under the venv interpreter); the scripts were run on 0.4.2 (UC-06 section 8c). The key is not a pinned VEXLARI key.*
```mermaid
flowchart TD
  D0["data leaf-0"] --> L0["L0 = SHA-256 of 0x00 plus leaf-0<br/>305df59f...43b2b7"]
  D1["data leaf-1"] --> L1["L1 = SHA-256 of 0x00 plus leaf-1<br/>3145c409...e616f"]
  L0 --> ROOT["Root = SHA-256 of 0x01 plus L0 plus L1<br/>60a53eed...7e6bdc"]
  L1 --> ROOT
  ROOT --> STH["sth.json: vexlari-sth/1, tree_size 2, root_hash, ES256 signature added by sign_sth.py"]
  L1 --> INC["inc.json: leaf_index 0, tree_size 2, inclusion_path with L1"]
  INC --> T19["T6-19 verify-inclusion: pass, labelled not a pinned VEXLARI key"]
  INC --> T20["T6-20 replace path entry with 64 zeros: fail, exit 1"]
  E0["SHA-256 of empty string e3b0c442...b855"] --> T21["T6-21 old STH tree_size 0 with root L0 not the empty root: fail, exit 1"]
  E0 --> T25["T6-25 old0.json size 0 with the empty root, cons-0-2.json empty proof: pass, exit 0"]
  L0 --> T26["T6-26 old1.json size 1 root L0, cons-1-2.json: pass, exit 0"]
```
*Caption: one leaf path proves inclusion (T6-19), a corrupted path is rejected (T6-20), a size-0 STH with a wrong root is rejected (T6-21), and the two valid consistency proofs pass (T6-25, T6-26).*

## 7. Traceability matrix

Evidence files follow `evidence/<TEST-ID>.txt` (00 section 1.2b). Tier E2 per 00 section 1.1.

| Test ID | Acceptance or property | Evidence artifact | Status |
|---|---|---|---|
| T6-01 | Clean card verifies, exit 0 | `evidence/T6-01.txt` | observed |
| T6-02 | Recompute rejects edited verdict | `evidence/T6-02.txt` | observed |
| T6-03 | Known gap: consistent edit on unsigned card accepted | `evidence/T6-03.txt` (gap record, not a pass) | observed |
| T6-04, T6-05 | Signature binds card | `evidence/T6-04.txt`, `T6-05.txt` | observed |
| T6-06, T6-07 | Look-alike key id refused; false verified claim refused | `evidence/T6-06.txt`, `T6-07.txt` | observed |
| T6-08 to T6-10 | Trace integrity and head binding (local lane) | `evidence/T6-08.txt` to `T6-10.txt` | observed |
| T6-11 | `--no-trace`: the four `trace_*` sub-metrics are `available: false`, `value: null`, reason `no trace (manifest.trace absent)` (not 0) | Scorecard, `evidence/T6-11.txt` | observed |
| T6-12 | Docker backend: differential pair `netprobe_grid` (agent_errors > 0) vs `ok_grid` (agent_errors == 0); no trace exists | `manifest.backend: docker`, two cards, `evidence/T6-12.txt` | docker-blocked |
| T6-13 | Reproduction within C8 (trusted agent, local backend; observed on the same machine, second-machine run not tested) | two cards, `evidence/T6-13.txt` | observed |
| T6-14 | `pg recert` of re-run vs original within noise band, or not-measured with one seed | recert report, `evidence/T6-14.txt` | observed |
| T6-15 to T6-18 | Credential checks | output | **NOT LIVE** (excluded from R3 count) |
| T6-19 to T6-21 | Merkle inclusion, corrupted path, size-0 wrong-root rule with fixture F6 | proofs, STH, `evidence/T6-19.txt` to `T6-21.txt` | observed (after `make_fixtures.sh`) |
| T6-25, T6-26 | Valid consistency proofs: size 0 to 2 and size 1 to 2 (fixtures old0, old1, cons-0-2, cons-1-2) | `evidence/T6-25.txt`, `T6-26.txt` | observed (after `make_fixtures.sh`) |
| T6-22, T6-23, T6-27 | Anchor: pending proof exit 3 `anchor: PENDING`; forged low-difficulty header exit 1 `outside the Bitcoin mainnet range`; positive control with the real block header exit 0 `anchor: VERIFIED` | `evidence/T6-22.txt`, `T6-23.txt`, `T6-27.txt` | observed on 0.4.2 (after `gen_ots.py`; `--pending-only` for T6-22; repo checkout for T6-23, T6-27; needs the `[anchor]` extra) |
| T6-24 | Witness fork detection (exit 2) | output | **NOT LIVE** (excluded from R3 count) |

*Runnability count (27 cases): 13 with pip alone (T6-01 to T6-11, T6-13, T6-14), 1 docker-blocked (T6-12), 5 after `make_fixtures.sh` (T6-19, 20, 21, 25, 26), 3 after `gen_ots.py` (T6-22, 23, 27), 5 NOT LIVE (T6-15 to T6-18, T6-24). All runnable rows were executed on 0.4.2 (UC-06 section 8c); T6-12 is docker-blocked and the five NOT LIVE rows were not run.*
