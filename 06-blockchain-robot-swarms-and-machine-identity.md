# Blockchain for Multi-Robot Systems: Machine Identity, Byzantine Robustness and Limits

**Anand Mishra**, HECOD Blockchain Inc. Correspondence: via issues at https://github.com/anandprivate06/vexlari-research-papers

**Status:** Draft survey-style position paper with a small, local, software-only experimental component (12 December 2026). What was run: scripted simulations of a fleet of N = 10, 100 and 1000 machine identities using the VEXLARI Proving Ground (pg) 0.4.2 verifier code and CLI (local backend) plus standard Python cryptography, on one shared Azure VM (8 vCPU AMD EPYC 9V45, Linux 7.0.0-1020-azure, Python 3.12.3; host load average roughly 7 to 9 while these experiments ran). Timings are CPU time of this process, 3 repetitions, median and range. **Not run:** any robot, swarm or embedded hardware; ROS 2 or SROS2; any blockchain network, smart contract or consensus protocol (BFT or otherwise); any Byzantine-robustness or fault-injection experiment; any network or ledger latency measurement; secure elements. The paper's claims about those topics remain literature-based or analytical and are labelled **[VALIDATE]**. Every reference was checked against a primary or registry source on 12 December 2026 (see References); a full literature survey remains to be done before submission.

## Abstract
Multi-robot systems face problems where distributed ledgers are sometimes proposed: authenticating machines, agreeing on shared state, auditing actions, and tolerating malicious or faulty members. We assess which of these plausibly benefit from blockchain-style mechanisms and which are better served by conventional tools, and identify latency as the dominant constraint (argued, not measured here). For the audit and identity-registry part we report local experiments on an append-only Merkle log, per-machine signatures and a W3C-style status-list revocation mechanism: inclusion proofs for a registry of 1000 robots are up to 10 hashes (8 to 10 observed; 790 bytes of JSON for a mid-registry leaf) and verify in microseconds; tampering and wrong keys are rejected as expected, and a forked log is rejected only when tree heads are compared or a consistency proof is demanded (a forked tree verifies on its own, exit 0); but the tooling does not by itself detect a replayed stale log head or a stale status list inside its validity window, and `key_id` is a self-asserted label. No blockchain or robot hardware was used.

## 1. Where it has been proposed
Castelló Ferrer (2016, arXiv:1608.00695; later published in the Proceedings of the Future Technologies Conference 2018) discusses blockchain as a framework for robotic swarm systems, covering security, decision making, behaviour differentiation and business models, with scenarios and examples. Strobel, Castelló Ferrer and Dorigo (AAMAS 2018) present a proof of concept in which smart contracts on an Ethereum-style blockchain establish swarm coordination and identify and exclude Byzantine robots in a collective decision-making task; it was evaluated in the ARGoS simulator with 20 simulated e-puck robots, and the authors state that transfer to real e-puck robots was ongoing. These are proofs of concept, in simulation or small labs. Security work specific to the robot software stack is a separate line: SROS2 (Mayoral-Vilches et al., IROS 2022) provides tooling to generate per-participant identity certificates and permissions for ROS 2 graphs on top of DDS-Security.

## 2. Candidate roles
| Need | Ledger helps? | Notes |
|---|---|---|
| Machine identity / attestation | Partly | Public-key identity and certificates do most of the work; a log adds registration/revocation transparency (see Section 5: E1 to E3) |
| Shared audit log of actions | Plausibly yes | Append-only, multi-party verifiable; no real-time requirement. An RFC 6962/9162-style Merkle log is sufficient for the append-only and inclusion properties (Section 5, E2); a consensus chain is not needed for those properties alone |
| Consensus on collective decisions | Sometimes | Classic BFT (Lamport et al., 1982; Castro & Liskov, 1999) targets closed groups with known membership; relative performance against a ledger on robot hardware was not measured here **[VALIDATE]** |
| Real-time control / coordination | No (argued) | Confirmation latency of public chains is, in typical deployments, far above control-loop periods; not measured here **[VALIDATE]** |
| Payments between machines | Possible | Regulatory and key-management issues **[VALIDATE]** |
| Firmware/model provenance | Plausibly yes | Signed hashes anchored for supply-chain integrity; not tested here |

## 3. Constraints
- **Latency and throughput:** control loops commonly run at 10 Hz to kHz rates; public-chain finality is typically seconds to many minutes and varies by chain **[VALIDATE]**; permissioned BFT can be faster depending on configuration **[VALIDATE]**. Ledgers belong on the supervisory/audit plane. Section 5 (E4) measures only the local cost of the verification step, not ledger latency.
- **Compute/energy:** onboard resources are limited; use light clients or gateways. Local verification cost on a server-class core is given in E4; embedded cost was not measured.
- **Key custody:** a robot holding signing keys is a physical-attack target; use secure elements **[VALIDATE]** (not tested).
- **Oracle problem:** the log can only attest what sensors/software report; it cannot verify physical truth.
- **Permissioned vs public:** closed fleets rarely need public chains; a permissioned log or BFT group may suffice, with periodic public anchoring for external credibility **[VALIDATE]**.

## 4. Proposed architecture
Three planes: a real-time control plane (no ledger), a fleet-coordination plane (BFT among known members, not experimentally evaluated here), and an audit plane (append-only log with Merkle proofs, periodically anchored publicly; the log and proof mechanics are what Section 5 exercises). Identity via hardware-backed keys (not tested here).

## 5. Experimental results
All data, scripts, exact commands and checksums: `experiments/06/` (see Data and code availability). Common setup: scripts under `experiments/06/scripts/`, run as `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 <venv python> -I <script> ...` in scratch directories; no network use except installing packages into an experiment-owned virtual environment. Two kinds of timing appear: in-process CPU time (Python `time.process_time`), and whole-CLI-process CPU or wall time, which includes about 0.2 to 0.3 s of interpreter start-up. The "fleet" is N scripted identities on one machine; "robots" here are keys and records, not machines.

**Scope of the tooling.** pg 0.4.2 ships verification code and formats for Scorecard signatures, W3C VC 2.0 `vc+jwt` credentials with Bitstring Status List revocation, and an RFC 6962/9162-style transparency log. Its pinned VEXLARI keyset ships empty and no hosted issuer or log is live, so in these experiments the signing keys, log operator and credential issuer are throwaway test keys created by the scripts, and the credential tests use the verifier library API with an explicit test keyset (as the upstream test-suite does), never a VEXLARI key. pg's credential type is a Scorecard credential, not a machine-identity credential; it is used as a stand-in for a signed per-machine attestation, and what is measured is the generic mechanism.

**E1: per-identity keys and signed attestations (N = 10, 100, 1000).** Each identity has its own P-256 key and a Scorecard self-signed with pg (`self_sign`, ES256). The same 12 060-byte Scorecard (from a `gridworld-demo` run) is signed by every identity.

| N | sign CPU ms, median [min-max] | verify CPU ms per call, median of 3 repetitions [range] | verified with own key | verified with another identity's key | tampered card rejected | signed card bytes |
|---|---|---|---|---|---|---|
| 10 | 0.920 [0.689-17.988] | 0.278 [0.273-0.429] | 10/10 | 0/10 (10 rejected) | 10/10 | 12298 |
| 100 | 0.967 [0.607-22.629] | 0.389 [0.295-0.448] | 100/100 | 0/100 | 100/100 | 12298 |
| 1000 | 0.599 [0.555-17.167] | 0.276 [0.274-0.282] | 1000/1000 | 0/1000 | 1000/1000 | 12298 |

Per-identity cost is flat in N, as expected. The CLI (`pg sign`/`pg verify`, 10 identities per N, 3 verifications each) succeeded on all 10 sampled identities per N; whole-process verify wall time was 0.21 to 0.28 s median (range 0.195 to 0.357 s), dominated by interpreter start-up. Two behaviours matter for identity: (i) `key_id` is a signer-chosen label: a card signed by robot-0001's key but labelled `robot-0000` is rejected under robot-0000's key and accepted under robot-0001's key, reporting the label `robot-0000`, so the binding of identity to key must come from the verifier's key registry, not from the card; (ii) `pg sign` refuses key ids containing `vexlari` or look-alikes (exit 1), which protects the issuer's name but not a fleet's.

**E2: identity registry as an append-only Merkle log (N = 10, 100, 1000).** Leaves are canonical JSON registration records; the operator key is a test P-256 key; verification uses `pg log verify-inclusion` / `verify-consistency` and the pg library.

| N | inclusion path hashes | inclusion proof JSON bytes (mid leaf) | all N leaves verify in-process | in-process verify CPU, median | CLI inclusion verify wall s, median [range] (9 runs) | consistency N to N+1: hashes / JSON bytes |
|---|---|---|---|---|---|---|
| 10 | 2-4 | 354 | 10/10 | 3.6 us | 0.26 [0.24-0.29] | 3 / 288 |
| 100 | 4-7 | 572 | 100/100 | 7.2 us | 0.21 [0.20-0.72] | 4 / 362 |
| 1000 | 8-10 | 790 | 1000/1000 | 6.1 us | 0.21 [0.21-0.24] | 7 / 580 |

Failure behaviour (identical at all three N, CLI exit code 1 each time): tampered path element, truncated path, extended path, wrong leaf index, a leaf hash for an unregistered robot, a proof whose tree size differs from the signed tree head's, a signed tree head checked with a different operator key, and a signed tree head with its root or tree size edited but signature kept. A revocation record appended for one robot at index N was proven included in the next signed tree head (exit 0), and the consistency proof from size N to N+1 verified (exit 0). Two observed limits: (i) a stale signed tree head from before the revocation still verifies the revoked robot's registration (exit 0), because the tool checks the signature and Merkle path but has no notion of a newer head; (ii) a forked tree of the same size, signed by the same key, verifies on its own (exit 0) but is rejected when its head is compared with the honest head or a consistency proof is demanded ("equal tree sizes with different root hashes", exit 1). Verifiers therefore need a freshness policy and head comparison (witnessing); the log also has no query "all entries for robot X", so a verifier must obtain proof that no later revoke entry exists by other means **[VALIDATE]**.

**E3: credentials, status-list revocation, tamper and replay (N = 10, 100, 1000; library API with a test issuer).** Per-robot `vc+jwt` credentials were issued by the test issuer, verified with and without a Bitstring Status List, and 10% of the identities (random, fixed seed) were revoked.

| N | credential bytes (JWS) | verify + status CPU ms per call, median of 3 [range] | 10% revoked set classified exactly | payload-tampered credential rejected | credential presented with another robot's Scorecard rejected | stale list (pre-revocation, inside its validity window) accepts revoked robot | status list bytes, no revocations / about 10% revoked |
|---|---|---|---|---|---|---|---|
| 10 | 1478 | 0.666 [0.590-0.944] | 10/10 | 10/10 | 10/10 | 1/1 | 900 / 903 |
| 100 | 1479 | 0.774 [0.764-0.783] | 100/100 | 100/100 | 100/100 | 10/10 | 900 / 920 |
| 1000 | 1480 | 0.870 [0.830-0.881] | 1000/1000 | 200/200 (sample) | 1000/1000 | 100/100 | 900 / 1082 |

Other outcomes: a status list past its `validUntil`, or without one, is rejected (freshness is enforced by the list's own expiry); an expired credential is rejected; a credential signed by a different key under the same `kid` is rejected; with no status list supplied verification returns with `status_checked` false (the CLI reports this with a distinct exit code per its documentation); with the default (empty) pinned keyset both the library and `pg cred verify` reject the credential (exit 1), as designed. The status list is a fixed-size bitstring (131 072 bits); a list with a random 50% of bits set was 29 978 bytes. Replaying an old status list is accepted until its expiry, so revocation latency is bounded by `validUntil`, not by the moment of revocation.

**E4: local verification cost against control-loop periods (derived from E1 to E3, N = 1000 runs).** On this VM, one core: ES256 verification of a signed attestation 0.276 ms; Merkle inclusion verification (1000 leaves) 0.006 ms; credential plus status-list verification 0.870 ms. As shares of a 1 kHz period (1 ms) these are 27.6%, 0.6% and 87.0%; of a 100 Hz period, 2.8%, 0.06% and 8.7%; of a 10 Hz period, 0.28%, 0.006% and 0.87%. These are server-class-core CPU times for verification only; they are neither embedded-hardware figures nor ledger confirmation latency, so they do not test the claim that ledgers are too slow for control loops.

**What the results do and do not support.** Within this scope they support: Merkle-log inclusion proofs were measured at three sizes only (N = 10, 100, 1000: 2-4, 4-7 and 8-10 hashes), which is consistent with growth in log2 N but does not establish it, and they are cheap to verify; per-identity signing and verification cost does not grow with fleet size; tampering, wrong keys, head-to-head comparison of forked trees and expired lists are detected (a forked tree is not detected when verified on its own). They do not show that a blockchain improves any of these properties over a conventional signed append-only log, that any swarm-level Byzantine tolerance holds, or anything about robots.

## 6. Validation programme
Done (this paper): E1 to E4 above. Remaining, in priority order:
1. Run the same registry and attestation flow on representative embedded hardware or a ROS 2 / SROS2 stack, with secure-element key storage, and measure sign/verify time and power **[VALIDATE]**.
2. Measure end-to-end latency of an actual permissioned ledger and of a BFT group on a robot-class network, against control-loop periods **[VALIDATE]**.
3. Reproduce a Byzantine collective-decision experiment (for example the Strobel et al. scenario) with and without a ledger, using fault-injection suites **[VALIDATE]**.
4. Add head-witnessing and a freshness policy to the registry flow and measure revocation latency and split-view detection time.
5. Review of the legal and liability claims by qualified counsel **[VALIDATE]**.

## 7. Threats to validity
- **Scope:** software-only simulation on one shared VM; no robot, no network, no blockchain. All generalisation to robots or ledgers is outside the data.
- **Test issuer and keys:** all keys are throwaway test keys generated by the scripts; credential tests use the verifier library with an experimenter-supplied keyset. The numbers describe the verification code paths, not a deployed issuer.
- **Stand-in artefacts:** pg credentials and Scorecards are not machine-identity certificates; every identity signs the same Scorecard; leaves are synthetic records.
- **Timing:** host load average was about 7 to 9 on 8 vCPUs (higher on other days), and the host is shared; CPU-time is reported, with 3 repetitions and ranges, but cache and SMT contention are not controlled. The first call of a process is slower (visible in the sign-time maxima). Single-run CLI timings include interpreter start-up.
- **Sampling:** CLI-level checks used samples (10 identities, 3 leaves, 200 tamper cases at N = 1000); in-process checks covered all N.
- **Test design:** the failure and replay cases were written by the same author as the system under test's evaluation and cover only the listed cases.
- **Software versions:** pg 0.4.2 (alpha) and `cryptography` 51.0.1; behaviour may change in later releases.
- **Literature:** the survey is not systematic.

## 8. Research directions
Latency-aware hybrid designs; evaluating Byzantine robustness with fault-injection suites; standardising signed robot telemetry; head witnessing and freshness policy for identity registries; legal liability allocation using verifiable logs.

## 9. Data and code availability
Repository: https://github.com/anandprivate06/vexlari-research-papers, folder `experiments/06/` (scripts, raw JSON and stdout, `results.md`, `SHA256SUMS`, pinned `requirements-freeze.txt`). Harness: VEXLARI Proving Ground 0.4.2, repository commit `55f11016e9aff6f36aef079158f059c5bc20f76d` (clone used for source reading; the CLI used was the pg 0.4.2 package). The base Scorecard is the `gridworld-demo` v1 card from an earlier local run (`sha256 dd8f5188e952459763f2e6daf81d24f265d3f6f98f352988b788d0d2da61b196`). Traces are not stored in git because of size; they are published as the release asset `evidence-traces-2026-12-12.tar.gz` of the repository https://github.com/anandprivate06/vexlari-research-papers (tag `evidence-traces-2026-12-12`, extract at repository root); `SHA256SUMS` in `experiments/06/` lists them. Experiments are re-runnable offline after installing the pinned packages.

## Declarations

- **Author and affiliation.** Anand Mishra, HECOD Blockchain Inc. There are no other authors. The AI assistant named below is a tool and is not listed as an author.
- **Competing interests.** The author develops and owns VEXLARI Proving Ground, the system analysed in this paper, and is affiliated with HECOD Blockchain Inc. No external funding was received.
- **AI assistance.** Claude (Anthropic) was used to draft and revise the text, to write the analysis and experiment scripts and to run them, and to look up and check references. The author is responsible for the content and has reviewed it. Experiment outputs, scripts and commands are in the repository named under Data and code availability.
- **Ethics.** No human participants, personal data or real robots were involved. All experiments were run in simulation or on synthetic data on one cloud VM.
- **Licence.** Text: CC BY 4.0. Code: Apache-2.0. See `LICENSE-NOTICE.md`.

## References
Each entry was checked on 12 December 2026 against the source indicated.
- Castelló Ferrer, E. (2016). The blockchain: a new framework for robotic swarm systems. arXiv:1608.00695 (v1 2 August 2016; v4 25 June 2017). Published as: Castelló Ferrer, E., in Proceedings of the Future Technologies Conference (FTC) 2018, Advances in Intelligent Systems and Computing, Springer, pp. 1037-1058. doi:10.1007/978-3-030-02683-7_77.
- Strobel, V., Castelló Ferrer, E., Dorigo, M. (2018). Managing Byzantine robots via blockchain technology in a swarm robotics collective decision making scenario. Proceedings of the 17th International Conference on Autonomous Agents and MultiAgent Systems (AAMAS 2018), pp. 541-549. PDF: https://www.ifaamas.org/Proceedings/aamas2018/pdfs/p541.pdf
- Lamport, L., Shostak, R., Pease, M. (1982). The Byzantine generals problem. ACM Transactions on Programming Languages and Systems 4(3), 382-401. doi:10.1145/357172.357176
- Castro, M., Liskov, B. (1999). Practical Byzantine fault tolerance. Proceedings of the Third Symposium on Operating Systems Design and Implementation (OSDI 99), USENIX, pp. 173-186. https://www.usenix.org/legacy/publications/library/proceedings/osdi99/castro.html ; doi:10.5555/296806.296824
- Mayoral-Vilches, V., White, R., Caiazza, G., Arguedas, M. (2022). SROS2: Usable cyber security tools for ROS 2. 2022 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS), pp. 11253-11259. doi:10.1109/IROS47612.2022.9982129; arXiv:2208.02615.
- Laurie, B., Messeri, E., Stradling, R. (2021). Certificate Transparency Version 2.0. RFC 9162 (Experimental; obsoletes RFC 6962, Laurie, Langley, Kasper, 2013). https://www.rfc-editor.org/rfc/rfc9162 (related to the log format exercised in Section 5; this paper makes no compliance claim).
- W3C (2025). Verifiable Credentials Data Model v2.0. W3C Recommendation, 15 May 2025. https://www.w3.org/TR/vc-data-model-2.0/ (related to the credential format exercised in E3; no compliance claim).
