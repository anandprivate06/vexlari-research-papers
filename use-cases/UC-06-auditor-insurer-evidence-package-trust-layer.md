# UC-06: Auditor / Insurer Evidence Package and Offline Verification (Trust Layer)

Template and rubric: `00-test-environment-and-rubric.md`. Subject system: Proving Ground v0.4.2 (alpha) trust layer, ADR-0008 and ADR-0011.

> **Status banner.** Per `docs/trust/index.md`, this release ships the **verification side and formats**. The hosted service that issues credentials, runs the log and anchors it is **not live**, and the **pinned VEXLARI keyset ships empty**, so *nothing verifies as VEXLARI-verified today*. Self-signing with your own key works and is **self-assessed**. The witness command prints `log not live yet` and exits 0 until the log exists. T6-01…T6-11, T6-13, T6-14, T6-19…T6-23 and T6-25…T6-27 were executed on pg 0.4.2 (results in §8c); T6-12 is docker-blocked; all VEXLARI-issued artefacts below are future-state and are marked **[NOT LIVE]** (T6-15…T6-18, T6-24).

## 1. Summary and market segment
**What:** A package that lets a third party (auditor, insurer, customer procurement team, regulator-facing consultant) check an evaluation result **offline**, without trusting a screenshot, a web page or the vendor's database: Scorecard recomputation, signature, hash-chained trace, W3C Verifiable Credential, transparency-log inclusion/consistency proof, witnessed tree heads, and an optional Bitcoin timestamp.
**Buyers/users:** Underwriters assessing autonomous-system risk; internal audit/assurance teams; enterprise procurement; the evaluated vendor (to give customers verifiable evidence).
**Trigger:** An insurer or customer asks "prove this score was not edited, was not one of several tries, and existed at the date you claim."

## 2. Problem and business value
Reported AI/robot evaluation scores are usually unverifiable PDFs. The package converts a claim into checkable statements, each with a stated meaning and stated limits, and makes **selective omission** (issuing different results to different parties) detectable. It lowers the verifier's cost to minutes and removes the need to contact the operator.

## 3. Actors and preconditions
| Actor | Needs |
|---|---|
| Evaluated vendor | Scorecard, trace, signing key (own), later VEXLARI credential |
| Verifier (auditor/insurer) | Package files; `vexlari-proving-ground` installed (extras `[verify]`, `[anchor]`); for anchors a Bitcoin block hash from a source they trust (their own node) |
| Operator (VEXLARI hosted service) | **[NOT LIVE]** issues credentials, log, status lists, anchors |

Preconditions: Scorecard v1/v1.1 produced with a trace (`--trace`, default next to the Scorecard unless `--no-trace`); suite/agent/image hashes recorded.

## 4. Environment
| Item | Value |
|---|---|
| Tier | **E2 Trust** (offline verifier workstation, no network) |
| Install | `pip install 'vexlari-proving-ground[verify,anchor]'` (anchor extra pulls LGPL OpenTimestamps libs, optional) |
| Keys | Test P-256 key: `openssl ecparam -name prime256v1 -genkey -noout -out my-key.pem`; public half via `openssl ec -in my-key.pem -pubout -out my-public-key.pem`. Keep private key out of version control |
| Verified flags | `pg sign PATH --key PEM --key-id ID --verify-url https://… [--password-env NAME] [--out OUT]`; `pg verify PATH [--public-key PEM]`; `pg trace verify PATH [--scorecard SC] [--public-key PEM] [--json]`; `pg cred verify CRED [--scorecard SC] [--status-list FILE]… [--fetch-status] [--resolve-did] [--json]`; `pg log verify-inclusion --sth STH --proof PROOF (--leaf-hash HEX \| --entry FILE) [--public-key PEM]`; `pg log verify-consistency --old-sth --new-sth --proof [--public-key]`; `pg anchor verify PROOF.ots (--digest HEX \| --sth STH) [--public-key PEM] [--header HEX\|FILE]… [--expected-block-hash HASH]… [--json]`; `pg trust witness [--base-url] [--state-dir] [--log-path] [--status-list N]… [--status-id-base] [--require-state] [--max-sth-age-hours] [--stall-warn-days]` |
| Agent under test | `examples/greedy_agent.py` from the upstream repo checkout at the tag matching `pg --version` (`examples/` is not in the pip package). sha256 at authoring time (record yours): `b2d10c87442e31451780e3f1525fad29c2d465dd78d7842929331377176173fb`. Downloaded third-party code: run it only in a disposable VM or the docker backend, never in a shell holding credentials |
| Backend / pins | Trace-dependent tests (T6-08…T6-11, T6-13) need the **local backend** (docker writes no trace; 00 §1.2a). Pins and evidence file naming (`evidence/<TEST-ID>.txt` + sha256 index) per 00 §1.2b; E2 inputs come from an E1 run |
| Network | Verifiers are **offline by default**. Only `pg cred verify --fetch-status`, `--resolve-did`, and `pg trust witness` touch the network (https, size/time caps, no redirects); `pg anchor verify` never fetches |
| Exit codes | `verify`/`log`: 0 ok, 1 fail. `cred verify`: 3 = valid but revocation not checked. `anchor verify`: 3 = pending/unverified. `trust witness`: 0 ok/unchanged/not-live, 1 error, 2 fork or verification failure |

## 5. Primary scenario — auditor workflow
**Today (self-assessed path, runnable):**
1. Vendor: `pg run gridworld-demo --agent examples/greedy_agent.py --scorecard v1 --seed 1 --out sc.json` (local backend; trace written next to it). Use a suite that emits v1/v1.1; `pg sign` rejects v0 cards (00 §1.2a). Pins per 00 §1.2b (`==0.4.2`, Python 3.12, seed 1).
2. Vendor: `pg sign sc.json --key my-key.pem --key-id acme-2026-1 --verify-url https://acme.example/keys/acme-2026-1.pem` → `sc.json.signed.json` (still **self-assessed**; tier claim ≤ 1; key ids that look like `vexlari` or pinned ids are refused).
3. Vendor delivers: `sc.json.signed.json`, trace JSONL, public key, HTML report, reproducibility manifest (inside the card), `sha256sum` list.
4. Auditor: `pg validate sc.json.signed.json` and `pg verify sc.json.signed.json --public-key my-public-key.pem` → schema + score recomputation + signature.
5. Auditor: `pg trace verify sc.trace.jsonl --scorecard sc.json.signed.json --public-key my-public-key.pem` → hash chain intact, trace head matches `manifest.trace`, signature checked first.
6. Auditor re-runs from manifest hashes (agent, suite, image digest, seed) via `pg run`/`pg trace replay` (replay refuses runs that drove hardware) and compares. **Warning:** replay executes the vendor's agent in your own process and refuses `--backend docker`; only replay agents you trust. To re-run an untrusted agent use `pg run --backend docker --docker-image <image>@sha256:…` (gymnasium-policy agents; Scorecard-only evidence, no trace).
7. Auditor reads limits: the report labels "self-assessed" and "self-asserted" signer.
**Future (VEXLARI-hosted path) [NOT LIVE]:**
8. Hosted run → Scorecard signed by a pinned key → `assessment: vexlari-verified`, tiers 2–3 possible.
9. `pg cred verify cred.jwt --scorecard sc.json --status-list status.jwt` → credential signature (pinned `credential` key), Scorecard SHA-256 (RFC 8785), key fields, revocation (exit 3 if status not checked).
10. `pg log verify-inclusion --sth sth.json --proof inclusion.json --entry entry.json` → entry in log at that tree head.
11. `pg log verify-consistency --old-sth sth-old.json --new-sth sth-new.json --proof consistency.json` → log only appended.
12. `pg trust witness --state-dir ./mine` (or read the `sth-witness` git branch) and compare with VEXLARI's witnessed records.
13. `pg anchor verify day.ots --sth sth.json --header <hex> --expected-block-hash <hash from own node>` → root hash existed no later than that block.

## 6. What each layer proves — and does not
| Layer | Proves | Does **not** prove |
|---|---|---|
| Score recomputation (`pg verify`) | Card is internally consistent; edited score/verdict rejected | Results match what happened; a consistent forgery of an **unsigned** card passes |
| Self-signature | Card unchanged since signing by key holder | Honesty of the key holder; VEXLARI verification |
| Hash-chained trace | Trace not edited after its head was signed/bound | Agent behaved well; trace is complete beyond size caps (`trace_complete`) |
| Credential (VC 2.0 `vc+jwt`) | Pinned VEXLARI key signed "this Scorecard hash, agent hash, suite, tier" | Numbers right beyond recomputation; contains no results |
| Status list | Revoked/suspended or not | Anything if not checked |
| Transparency log (RFC 6962/9162) | Entry included; log append-only | Everyone sees the same log (split view) unless heads compared |
| Witness | Log head recorded in git at a time VEXLARI doesn't control; forks detected | Correctness of any result; detects forks only after both views seen |
| Anchor (OpenTimestamps) | Digest existed no later than the Bitcoin block time | Correctness; chain-best-chain status (rests on the block hash **you** supply) |

Only hashes are anchored; no tokens or Scorecard data go on-chain. Per ADR-0022 (`docs/adr/0022-trust-layer-optional-anchoring.md`), Bitcoin anchoring is **optional and off by default**; the default trust layer is signing + transparency log + public witness.

## 7. Alternate / failure scenarios
| ID | Scenario | Expected |
|---|---|---|
| A1 | Vendor presents unsigned card | Verifier can only get recomputation consistency; flag as weak evidence |
| A2 | Credential valid, status not checked | `pg cred verify` exit 3, never "fully verified" |
| A3 | `.ots` has only calendar attestations | `pending`, exit 3 |
| A4 | Header supplied without trusted block hash | `unverified`, exit 3, never "anchored" |
| A5 | Witness sees smaller tree / different root at same size / earlier timestamp / bad consistency proof | Fork: exit 2, nothing written, issue opened |
| A6 | Keyset empty (today) | Witness: "log not live yet", exit 0 only before anything witnessed; after first record, hard failure |

## 8. Test cases
Pass rule: observed result/exit code equals *Expected*. **Runnability count (27 cases):** 13 runnable with the pip install alone (T6-01…T6-11, T6-13, T6-14); 1 **docker-blocked** (T6-12: needs docker, a `[mujoco]`-free gymnasium image and the §8b network-probe agent; docker is not installed on the authoring machine); 5 runnable after `fixtures/uc06/make_fixtures.sh` (T6-19, 20, 21, 25, 26); 3 runnable after `fixtures/uc06/gen_ots.py` (T6-22 needs only the `[anchor]` extra and `--pending-only`; T6-23 and T6-27 also need an upstream repo checkout); 5 **[NOT LIVE]** (T6-15…T6-18, T6-24: need the hosted keyset/log) and **excluded from the R3 count** until they can be run. Executed on 0.4.2 by the author: see §8c for the observed result of every runnable row (earlier independent reviews only read and compiled the fixtures; the execution came afterwards). Rows not listed as run in §8c (T6-12 docker-blocked; T6-15…T6-18, T6-24 not live) keep a source-derived Expected column. Where "Expected" names a Scorecard field, that field is the pass field; otherwise the pass field is the command's exit code (`verify`/`log` 0 ok, 1 fail).
| ID | Steps | Expected | Evidence |
|---|---|---|---|
| T6-01 | Run `gridworld-demo` (`--scorecard v1 --seed 1`), `pg verify sc.json` | Exit 0 | `evidence/T6-01.txt` |
| T6-02 | Edit `summary.verdict`, `pg verify` | Fails, exit 1 | `evidence/T6-02.txt` |
| T6-03 | On the unsigned T6-01 card, flip one `episode_outcomes[].success`, then recompute **every** dependent block: `success_rate`, `robustness.nominal_success` (if present), `summary` (`provingground.scoring.verdict.summarize(results, thresholds)`) and `scoring` (`ScoringConfig.from_scorecard(...)`, `compute_scoring(card, cfg, signature_expected=False)`). A forger who edits only outcomes and `success_rate` is rejected (`summary.overall_success_rate does not match the results and thresholds`) | **Observed on 0.4.2:** the fully recomputed forgery is **accepted** (exit 0, "scores recomputed and match; self-assessed ..., unsigned"); the partial edit is rejected. Documented limit: recomputation proves internal consistency, not honesty; only a signature or hosted verification closes it. Record as a known gap | `evidence/T6-03.txt` |
| T6-04 | `pg sign` with test key; `pg verify --public-key` | Pass, labelled self-assessed | `evidence/T6-04.txt` |
| T6-05 | On the signed card from T6-04 change one digit inside a result number (keep the JSON parseable, so the failure is not a parse error), then `pg verify sc.json.signed.json --public-key my-public-key.pem` | Exit 1, stderr begins `error:`. Invariant: the message is either a recomputation/schema error or `signature does not match` (`verify.py`, `SignatureError`); never exit 0 | `evidence/T6-05.txt` |
| T6-06 | `pg sign --key-id vexlari-prod-1` | Refused (look-alike key id) | `evidence/T6-06.txt` |
| T6-07 | (a) On an **unsigned** v1 card set `scoring.assessment` to `"vexlari-verified"`, `pg verify`. (b) Sign a card with your own key (T6-04), set `scoring.assessment` to `"vexlari-verified"` and keep the signature, `pg verify --public-key my-public-key.pem` | **Observed on 0.4.2:** (a) exit 1, `error: invalid Scorecard: 'signature' is a required property` (the schema requires a signature for that claim, so the pinned-key check is never reached). (b) exit 1, stderr contains `unverified claim: vexlari-verified is not backed by a pinned VEXLARI key (key_id 'my-key-1' is not a pinned VEXLARI key (0 pinned in this release))` (source: `scoring/compute.py`, `ScoringIntegrityError`). Never exit 0 | `evidence/T6-07a.txt`, `evidence/T6-07b.txt` |
| T6-08 | `pg trace verify` on intact trace with `--scorecard` | Pass | `evidence/T6-08.txt` |
| T6-09 | Copy the trace; (a) delete one middle line, (b) in another copy change one value inside one line, then `pg trace verify <copy> --scorecard sc.json.signed.json --public-key my-public-key.pem` | Exit 1 and stdout ends `trace: FAILED` for both. Invariant: at least one error line `line N: <code>: …` with code `chain-break` (a) or `hash-mismatch`/`non-canonical` (b); with `--scorecard` the file-level `count-mismatch`/`sha256-mismatch` lines also appear (`sai/trace.py`) | `evidence/T6-09.txt` |
| T6-10 | Run T6-01 again with `--seed 2 --out sc2.json`; `pg trace verify sc.trace.jsonl --scorecard sc2.json` (trace of run 1, Scorecard of run 2; no `--public-key`, so a stderr warning that the card was not signature-checked is expected) | Exit 1, stdout ends `trace: FAILED`, with the file-level line `head-mismatch: Scorecard trace.head does not match the file` (and normally `sha256-mismatch`) | `evidence/T6-10.txt` |
| T6-11 | `pg run … --no-trace` then verify | Exit 0. Pass fields: `manifest.trace` absent; in `scoring.dimensions.auditability.evidence` the four sub-metrics `trace_present`, `trace_head_signed`, `trace_sai_level` and `trace_complete` each have `available: false`, `value: null` and `reason: "no trace (manifest.trace absent)"` (`scoring/dimensions.py`: unavailable, **not** 0, so Auditability is renormalised over what remains) | Scorecard, `evidence/T6-11.txt` |
| T6-12 **[docker-blocked]** | Build the image per 00 §1.2a (no `[mujoco]` needed for `gridworld-demo`; add `EXTRAS` only if your agent needs it). Run `pg run gridworld-demo --agent netprobe_grid.py --backend docker --docker-image <image>@sha256:… --scorecard v1 --seed 1 --out out/T6-12-probe.json` and the control `ok_grid.py` on the same image and seed (both agents in §8b; author-supplied, not from upstream) | Differential pass rule: probe card has `agent_errors > 0` at every episode and the control has `agent_errors == 0` (so the errors come from the blocked socket, not the image). Blocked. Evidence is the Scorecard `manifest.backend: docker` plus agent stderr/blocked-call result. **No SAI trace exists under docker** (see 00 §1.2a); a missing trace here is expected, not a failure | `evidence/T6-12.txt`, Scorecard |
| T6-13 | Re-run from manifest, ideally on a second machine (local backend in a disposable VM; trust the agent first, see §12). **Observed on 0.4.2 on the same machine and venv only; the second-machine variant is untested.** Seed loop, original and re-run: `for s in 1 2 3; do pg run gridworld-demo --agent examples/greedy_agent.py --scorecard v1 --seed $s --out out/orig-s$s.json; done` (then the same with `out/rerun-s$s.json`) | Pass fields: `manifest.agent_hash`, `manifest.suite_hash`, `manifest.seed` identical per seed pair; per scenario `results[].success_rate` and `results[].safety_violations` equal (C8, 00 §1.2c) | six cards, `evidence/T6-13.txt` |
| T6-14 | `pg recert out/orig-s1.json out/rerun-s1.json --json recert.json` | Exit 0 (comparable). Noise band = max−min of `results[].success_rate` per scenario across `out/orig-s{1,2,3}.json`; pass iff every \|delta\| in `recert.json` ≤ that band. If fewer than 3 seeds exist, mark **not-measured** | recert JSON, `evidence/T6-14.txt` |
| T6-15 | `pg cred verify` with empty pinned keyset | Fails (no pinned key) | output **[NOT LIVE]** |
| T6-16 | Valid credential, no `--status-list` | Exit 3 | **[NOT LIVE]** |
| T6-17 | Credential for different Scorecard hash (`--scorecard`) | Fail | **[NOT LIVE]** |
| T6-18 | Log key used to sign a credential | Rejected (purpose mismatch) | **[NOT LIVE]** |
| T6-19 | In `fixtures/uc06/build/` (after `make_fixtures.sh`): `pg log verify-inclusion --sth sth.json --proof inc.json --leaf-hash "$(cat LEAF0.txt)" --public-key log-pub.pem` (fixture F6, §8a) | Exit 0, output says the key is NOT a pinned VEXLARI key | `evidence/T6-19.txt` |
| T6-20 | Same, but replace `inclusion_path[0]` in `inc.json` with 64 zero hex digits | Fail, exit 1 | `evidence/T6-20.txt` |
| T6-21 | `pg log verify-consistency --old-sth old0-bad.json --new-sth sth.json --proof cons-0-2.json --public-key log-pub.pem` with the §8a fixtures (old STH has `tree_size: 0` but `root_hash` = L0, not `SHA-256("")`) | Exit 1 (docs/source: a size-0 STH must carry the empty-tree root; rejected at STH parsing, before the signature check) | `evidence/T6-21.txt` |
| T6-22 | After `gen_ots.py --pending-only ots/` (no repo checkout needed): `pg anchor verify ots/pending.ots --digest "$(cat ots/pending.digest)"` | Exit 3 and stdout starts `anchor: PENDING` (mirrors upstream `test_pending`) | `evidence/T6-22.txt`, sha256 of `pending.ots` |
| T6-23 | After `gen_ots.py <repo-checkout> ots/`: `pg anchor verify ots/hello-world.txt.ots --digest "$(cat ots/hello-world.digest)" --header ots/forged-header.hex --expected-block-hash 000000000000000003e892881a8cdcdc117c06d444057c98b6f04a9ee75a2319` (forged header with nBits 0x207fffff) | Exit 1 (`ValueError` is caught by `main`), stderr `error: block header difficulty target is outside the Bitcoin mainnet range` (mirrors upstream `test_forged_low_difficulty_header_is_rejected`) | `evidence/T6-23.txt` |
| T6-27 | Positive control for T6-23: same proof and digest with the real header `--header ots/block-358391.hex` and the same `--expected-block-hash` | Exit 0, stdout starts `anchor: VERIFIED` (mirrors upstream `test_verified_with_real_header`; proves the T6-23 failure is the forged header and not a bad command line) | `evidence/T6-27.txt` |
| T6-24 | `pg trust witness` against a fixture/own log; then serve a shrunk tree | Exit 2 fork, no record written | output **[NOT LIVE]** |
| T6-25 | `pg log verify-consistency --old-sth old0.json --new-sth sth.json --proof cons-0-2.json --public-key log-pub.pem` (old STH size 0 with the empty root; §8a) | Exit 0 (every tree extends the empty tree; proof must be empty) | `evidence/T6-25.txt` |
| T6-26 | Same with `old1.json` (size 1, root L0) and `cons-1-2.json` (§8a) | Exit 0 | `evidence/T6-26.txt` |

### 8a. Fixture F6: minimal 2-leaf log (for T6-19…T6-21)
Format per `docs/trust/transparency-log.md` (STH `vexlari-sth/1`; proofs with RFC 9162 §4 member names). Leaf hash = SHA-256(0x00 ‖ data), node = SHA-256(0x01 ‖ left ‖ right). Using the arbitrary leaf data `leaf-0` and `leaf-1` (hashes computed with Python `hashlib`, not with `pg`):

| Item | Value |
|---|---|
| L0 = SHA-256(0x00‖"leaf-0") | `305df59f9590c3c9ac63d2b2743c388e3792449078cebf7fb3dbe6471643b2b7` |
| L1 = SHA-256(0x00‖"leaf-1") | `3145c409f259b7c53e32036090ff76751025a2498ba9823ef718cac50b4e616f` |
| Root = SHA-256(0x01‖L0‖L1) | `60a53eed0de87a90c8e59427c59c46253c33a76a09502a51801300927b7e6bdc` |
| SHA-256("") (size-0 root) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

`inc.json` = `{"leaf_index": 0, "tree_size": 2, "inclusion_path": ["<L1>"]}`. `sth.json` = `{"format":"vexlari-sth/1","log":"test-log","origin":"example.test/log/1","tree_size":2,"root_hash":"<Root>","timestamp":"2026-12-08T00:00:00Z","signature":{"alg":"ES256","key_id":"test-log-1","value":"<sig>"}}`.
**Shipped files.** Everything below is in `fixtures/uc06/`: `unsigned/*.json` (the seven JSON files, generated with `hashlib`, hashes asserted against the table above), `sign_sth.py`, `make_fixtures.sh`, `gen_ots.py`, `LEAF0.txt` (L0 hex). `make_fixtures.sh`, `sign_sth.py` and `gen_ots.py` were run on 0.4.2 (§8c) after being read; they only read local files and write test fixtures.

**Signing the STHs.** `<sig>` is ES256 over the RFC 8785 canonical JSON of the STH without `signature` (docs/trust/transparency-log.md; in code `verify_sth` with `--public-key` calls `verify_scorecard`, whose input is `canonicalize(doc minus "signature")` and whose value is raw r‖s, unpadded base64url). `make_fixtures.sh` creates a throwaway P-256 key and **`log-pub.pem`** (the public half, `openssl ec -in my-key.pem -pubout -out log-pub.pem`, run by the script) and signs the four STHs with `sign_sth.py`. It must run under the **venv interpreter** that has `vexlari-proving-ground[verify]` installed (a bare `python3 -I` cannot import `provingground` or `cryptography`; `-I` also ignores `PYTHONPATH`):
```bash
cd fixtures/uc06 && PY=/path/to/venv/bin/python ./make_fixtures.sh    # writes ./build/{sth,old0,old0-bad,old1}.json signed, + inc/cons JSON, log-pub.pem, LEAF0.txt
# manual single file: /path/to/venv/bin/python -I sign_sth.py build/sth.json build/my-key.pem test-log-1
```
Re-sign after any edit to an STH. Fixture files (all STHs share `"format":"vexlari-sth/1","log":"test-log","origin":"example.test/log/1"`, timestamp `2026-12-08T00:00:00Z`; signature added by the script):
| File | Content |
|---|---|
| `sth.json` | `tree_size: 2`, `root_hash: <Root>` |
| `old0.json` | `tree_size: 0`, `root_hash: e3b0c442…b855` (SHA-256 of empty string, full value above) |
| `old0-bad.json` | `tree_size: 0`, `root_hash: <L0>` (invalid on purpose) |
| `old1.json` | `tree_size: 1`, `root_hash: <L0>` (a one-leaf tree's root is its leaf hash) |
| `cons-0-2.json` | `{"tree_size_1": 0, "tree_size_2": 2, "consistency_path": []}` |
| `cons-1-2.json` | `{"tree_size_1": 1, "tree_size_2": 2, "consistency_path": ["<L1>"]}` (RFC 9162 §2.1.4: 1 to 2 needs the sibling leaf) |

The expected outcomes of T6-19/20/21/25/26 follow the verification code (`src/provingground/trust/log.py`: `verify_consistency`, `verify_sth`) and RFC 9162; they were then run on 0.4.2 (§8c): `--leaf-hash` accepted the hex as written (T6-19). Because `--public-key` is used, output must say the key is not a pinned VEXLARI key; `log` is `test-log`, which a pinned-keyset check would refuse.

### 8b. Fixtures for T6-12 (author-supplied; module-level gymnasium-policy interface, as in UC-01 §7a)
```python
# netprobe_grid.py - tries a network connection; under --network none it must raise
import socket
def reset(seed): pass
def act(obs):
    socket.create_connection(("192.0.2.1", 80), timeout=2).close()   # TEST-NET-1; unreachable by design
    return 0
```
```python
# ok_grid.py - control: same interface, no network use
def reset(seed): pass
def act(obs): return 0
```
Under docker the exception surfaces as an `agent_error` episode, not a visible traceback, and `--rm` leaves no container to inspect (UC-01 TC-01-08 documents the same limit); the `--network none` argv is separately evidenced by `backends/docker.py` `build_command`. Gridworld action `0` is a valid move; the verdict of these runs is irrelevant to the test.

### 8c. Observed results (executed on `pg` 0.4.2, local backend, clean environment, scratch directory)
Executed by the author after the independent reviews; evidence logs and cards are kept alongside the lab (`lab/smoke/uc06*`).

| Test | Observed | Matches expectation |
|---|---|---|
| T6-01 | `pg verify` exit 0: scores recomputed and match; self-assessed, unsigned | yes |
| T6-02 | exit 1: `summary.verdict does not match the results and thresholds` | yes |
| T6-03 | partial edit rejected; fully recomputed forgery **accepted** (exit 0) | yes (known gap confirmed; recipe added) |
| T6-04 | `pg sign` ok; `pg verify --public-key`: signature valid (key_id=my-key-1); self-assessed | yes |
| T6-05 | exit 1: `error: open-5x5: success_rate does not match outcomes` (a recomputation error, within the stated invariant) | yes |
| T6-06 | `error: self-signing key ids may not contain 'vexlari' (or a look-alike of it)` | yes |
| T6-07 | (a) schema error `'signature' is a required property`; (b) `unverified claim ... (0 pinned in this release)` | **no for (a): row corrected** |
| T6-08 | `trace: OK` | yes |
| T6-09 | (a) middle line deleted: `chain-break` at line 365 plus file-level `count-mismatch`, `sha256-mismatch` (and a `level-mismatch` line in the captured output); (b) value changed: `non-canonical`, `hash-mismatch`, then `chain-break`; both `trace: FAILED`, exit 1 | yes |
| T6-10 | `head-mismatch`, `count-mismatch`, `sha256-mismatch`; `trace: FAILED`; stderr warns the card was not signature-checked | yes |
| T6-11 | `--no-trace`: exit 0; `manifest.trace` absent; the four `trace_*` sub-metrics `available: false`, `value: null` | yes |
| T6-13 | seeds 1-3, original vs re-run: `agent_hash`, `suite_hash`, `seed` identical; per-scenario `success_rate` and `safety_violations` identical | yes (C8 holds for this deterministic agent; run twice on the **same machine and venv**: the second-machine claim in the row is not tested) |
| T6-14 | `pg recert` exit 0, comparable; summary: safety same 6, scenarios same 3, scoring same 17 (n/a 2), adaptation all 0; `floor.transition` unchanged (the Scoring v1 floor is **breached on both cards**, because `gridworld-demo` with the greedy agent has hazard violations: a clean comparison of two bad runs) | yes (`evidence/T6-14.txt`) |
| T6-19 | `inclusion: OK: leaf ... is entry 0 of test-log at size 2 ... signed by the supplied --public-key (NOT a pinned VEXLARI key)`, exit 0 | yes |
| T6-20 | exit 1: `inclusion proof does not lead to the root hash` | yes |
| T6-21 | exit 1: `an STH of size 0 must carry the empty-tree root hash` | yes |
| T6-22 | exit 3: `anchor: PENDING: only calendar attestations; not yet in Bitcoin ...` | yes |
| T6-23 | exit 1: `block header difficulty target is outside the Bitcoin mainnet range` | yes |
| T6-25 / T6-26 | exit 0: `consistency: OK: test-log at size 2 extends size 0 / size 1` | yes |
| T6-27 | exit 0: `anchor: VERIFIED: ... Bitcoin block ... 000000000000000003e892881a8cdcdc117c06d444057c98b6f04a9ee75a2319 (time 2015-05-28T15:41:18+00:00)` | yes |
| T6-12 | not run (docker not installed) | blocked |
| T6-15 to T6-18, T6-24 | not run (hosted keyset/log not live) | NOT LIVE |

**Evidence locations:** the rows' `evidence/T6-nn.txt` names map to `lab/smoke/uc06b/ev-T6-*.txt` (T6-01..14, including `ev-T6-06.txt`, `ev-T6-07a.txt`, `ev-T6-07b.txt`, `ev-T6-09a.txt`/`ev-T6-09b.txt`, `ev-T6-13.txt`) and `lab/smoke/uc06/ev-T6-19..27.txt` (log and anchor tests). T6-06 was re-run to save its output: exit 1, `error: self-signing key ids may not contain 'vexlari' (or a look-alike of it)`; no card is written.

Fixture scripts `make_fixtures.sh`, `sign_sth.py` and `gen_ots.py` ran as documented (read first; they only read local files and write test fixtures).

## 9. Acceptance criteria (for the evidence package)
| ID | Criterion | Rule |
|---|---|---|
| E1 | Integrity | `pg verify` and `pg trace verify --scorecard` pass on every delivered file |
| E2 | Provenance | Signature verifies against a key the auditor obtained independently of the vendor's package |
| E3 | Reproducibility | Independent re-run within the tolerance agreed before the run |
| E4 | Completeness | Manifest lists seed, harness version, agent hash, suite hash, environments, python, platform, container image **digest** |
| E5 | Honest labelling | Package states assessment label and every unavailable proof as "not available", not as pass |
| E6 | Negative tests | T6-02, T6-05, T6-07, T6-09 all fail as expected on the auditor's own machine |

## 10. KPIs and reporting
Verification time per package; % of packages with all E1–E6 satisfied; number of tamper tests detected / run; share of issued results with log inclusion proofs and anchors **[NOT LIVE]**; revocation-check coverage; witness uptime and fork incidents (target zero); incident time-to-detect.

## 11. Market acceptance
| Objection | Honest answer |
|---|---|
| "Does VEXLARI vouch for the result?" | Only a Scorecard signed by a key in the pinned VEXLARI keyset counts; that keyset is empty today. Self-signed cards are explicitly self-assessed. |
| "Is a blockchain anchor a safety guarantee?" | No. It proves existence at a time only; no token, hashes only. |
| "Can the operator cheat?" | Rewriting history is detectable via consistency proofs and witnesses; a split view is detected only when heads are compared; the hosted sandbox itself is trusted for verified runs. |
| "Why not a PDF report?" | PDFs can't be recomputed or checked for omission. |
| "Is the safety rubric valid?" | Weights, thresholds and fault models are **[VALIDATE]** placeholders pending expert review. |

Adoption path: self-signed packages now → auditor trial on offline verification → hosted issuance and log when live. Alternatives: Sigstore/SLSA for software provenance (complementary, used for the harness's own releases), third-party test-lab reports, vendor attestations.
Related standards (*related to*, no compliance claim, **[VALIDATE]**): NIST AI RMF, ISO/IEC 42001, EU AI Act logging/documentation topics; RFC 6962/9162, RFC 8785, W3C VC 2.0, VC-JOSE-COSE as the technical formats.

## 12. Limits and must-not-claim
**Must not claim:** "VEXLARI-verified", Tier 2 or 3, credentials, log entries or Bitcoin anchoring for any result while the hosted service and pinned key are not live; that a signature proves honesty; that anchoring proves correctness; that the log prevents a split view; that traces prove the agent behaved safely; that recomputation detects a determined forger of an unsigned card; that a Scorecard is a legal certification or safety guarantee; that the Auditability self-signature credit is settled (open founder decision **[TBD]**).

**Replay hazard:** `pg trace replay` runs the vendor's agent code in the verifier's process; never replay an agent you have not reviewed, and never on a machine holding credentials.

**ROI logic (illustrative, [VALIDATE] with a real buyer):** a manual re-audit of a vendor's evaluation takes reviewer-days; offline verification of a package (T6-01, 04, 08) is minutes of compute plus the re-run. Measure both on the first engagement and report the ratio rather than assuming it.

## 13. First-run verification checklist
- [x] Generate test key; run T6-01…T6-11 and record real outputs (done on 0.4.2, §8c; evidence `evidence/T6-xx.txt`).
- [x] `pg anchor verify --help` shows `--header` and `--expected-block-hash`, and the `[anchor]` extra installed (`opentimestamps 0.5.0`).
- [x] (done on 0.4.2; all five outcomes matched, `--leaf-hash` accepted the hex) `pip install 'vexlari-proving-ground[verify,anchor]'` in the venv, then run `fixtures/uc06/make_fixtures.sh` (confirm `sign_sth.py` imports `provingground.jcs.canonicalize` in your installed version) and run T6-19…T6-21, T6-25, T6-26 before the hosted log exists; record whether each outcome matches §8, including that `--leaf-hash` accepts the hex as written.
- [x] (done on 0.4.2: T6-22 exit 3 PENDING, T6-23 exit 1 forged header, T6-27 exit 0 VERIFIED) Run `fixtures/uc06/gen_ots.py --pending-only ots/` and then T6-22; then `gen_ots.py <upstream repo checkout at the tag matching pg --version> ots/` and T6-23, T6-27 (the upstream static `hello-world.txt.ots` and `block-358391.hex` are third-party public data under their own licences, see the upstream `tests/fixtures/trust/README.md`).
- [ ] T6-12 is docker-blocked: build the image (00 §1.2a), save the two §8b agents, run the differential pair and record the `agent_errors` counts; if the docker worker exposes no error text, the pass rule is the count difference alone.
- [ ] Reconfirm with the owner when the pinned keyset is populated; re-baseline T6-15…T6-24 then.
- [ ] Discrepancies to raise upstream: `docs/trust/witness.md` gives the command synopsis with base URL `proving-api.vexlari.tech` while the log origin and status ids use `proving.vexlari.tech` (the `--help` text shows no default; confirm which is intended); the landing page lists Azure Key Vault–signed cloud Scorecards as "being rolled out" while the docs state the pinned keyset is empty (consistent, but keep the "not live" wording); status-list discovery is **[TBD]** (only `--status-list N`, default 1).
