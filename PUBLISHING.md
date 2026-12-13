# Publishing guide

Where each paper is already published, and the steps that need an account (I cannot log in to these for you).

## Already live (no account needed)
- GitHub repository and releases: https://github.com/anandprivate06/vexlari-research-papers (release `v1.0.0` has the ten PDFs)
- GitHub Pages site: https://anandprivate06.github.io/vexlari-research-papers/
- Software Heritage archive: save request accepted 2026-12-12 (https://archive.softwareheritage.org/browse/origin/?origin_url=https://github.com/anandprivate06/vexlari-research-papers)
- Internet Archive Wayback Machine: repository page and release page captured 2026-12-12

- Zenodo (DOI): done 2026-12-13, https://doi.org/10.5281/zenodo.25160130 (all versions), v1.0.2 = 10.5281/zenodo.25160131

## Needs your login (about 10 minutes each)
1. **Zenodo (DOI, free): DONE, see above.** Log in at https://zenodo.org with GitHub, open https://zenodo.org/account/settings/github/, switch on `vexlari-research-papers`, then create a new GitHub release (for example `v1.0.1`). Zenodo reads `.zenodo.json` and `CITATION.cff`, archives the release and issues a DOI. Add the DOI badge to the README and to `CITATION.cff` afterwards. Large trace archives are separate release assets, so tick only what you want archived.
2. **arXiv** (https://arxiv.org/submit): needs an account and, for a first submission, an endorsement in the category. The text is Markdown-derived, so convert to LaTeX with the venue template first (arXiv does not accept PDF-only submissions generated from TeX; check current policy). Suggested categories are in the table below.
3. **IACR Cryptology ePrint Archive** (https://eprint.iacr.org/submit/) for papers 02, 05, 09, 10: free account, PDF accepted, editors approve before posting.
4. **OSF Preprints** (https://osf.io/preprints/) or **TechRxiv** (https://www.techrxiv.org/) for all ten: free account, PDF upload, gives a DOI. These are the quickest for non-arXiv routes.
5. **SSRN**, **ResearchGate**, **Authorea**: optional; upload the PDFs from release `v1.0.0`.

Use `HECOD Blockchain Inc.` as the affiliation and the competing-interest text from each paper's Declarations. Disclose the AI assistance as written there; most of these portals ask for it.

## Per-paper metadata
| # | Suggested arXiv primary | Cross-lists | IACR ePrint |
|---|---|---|---|
| 01 | cs.RO | cs.AI, cs.LG | no |
| 02 | cs.CR | cs.SE | yes |
| 03 | cs.AI | cs.CY, cs.RO | no |
| 04 | cs.AI | cs.RO, cs.SE | no |
| 05 | cs.CR | cs.DC | yes |
| 06 | cs.RO | cs.CR, cs.MA | no |
| 07 | cs.AI | cs.CR, cs.SE | no |
| 08 | cs.RO | cs.SE, cs.LG | no |
| 09 | cs.CR | quant-ph (context only) | yes |
| 10 | cs.CR | cs.LG, cs.AI | yes |

### 01. A Shift Ladder for Evaluating Competence and Calibrated Confidence of World-Model Robot Policies from Simulation to Deployment
- PDF: `pdf/01-shift-ladder-sim-to-real-calibration.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Robot policies trained in simulation routinely lose performance on real hardware, and, more dangerously, often fail without signalling that they are failing. Most benchmarks report a single success rate at a single operating point. We argue evaluation should instead measure a *curve*: how competence and confidence degrade as distribution shift is increased in controlled, ordered steps. We describe a six-level "shift ladder" (S0 nominal simulation through S5 real hardware), a set of curve-level metrics (competence retention, calibration drift, overconfidence under shift, escalation on failure, adaptation speed), and the harness controls needed to keep the measurement honest (hidden shift level, blinded resets). We then report a small implementation study on simulated fixture agents: the metrics are computable and respond to constructed behaviour, but the assumed ordering of the levels does not hold for the agents tested, and results at 10 episodes per level carry wide intervals. We discuss threats to validity and the open work required before the metrics can be treated as a benchmark.

### 02. Tamper-Evident AI and Robot Evaluation: Hash-Chained Traces, Transparency Logs and Public Witnesses
- PDF: `pdf/02-tamper-evident-evaluation-transparency-logs.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> An evaluation score is only as trustworthy as the process that produced it. We present a layered design for making robot and agent evaluation results *tamper-evident*: (1) hash-chained per-run traces, (2) reproducibility manifests, (3) signed scorecards, (4) an append-only transparency log, (5) a periodically published witness of the log head, and (6) optional timestamp anchoring to a public blockchain. We state what each layer does and does not prove, and test the verification code of the open-source harness (Proving Ground 0.4.2) on local artefacts. On freshly generated traces, 11 mutation classes with 300 trials each (3 repetitions): every in-place edit, deletion, duplication and reordering was detected by the harness's chain check alone (without recomputing hashes), except that an edit confined to the last line with only that line's hash recomputed was missed in 2 of 300 trials. Truncation of the tail, a fully recomputed forgery and substitution of another run's trace were **not** detected by the chain alone (0 of 300 each) and were detected in 300 of 300 when the verifier held the original Scorecard; they went undetected again when the attacker could rewrite an unsigned Scorecard (0 of 300), and were detected (300 of 300) when the Scorecard was signed and the verifier used the issuer's key; a Scorecard re-signed with the attacker's own key was accepted by a verifier that trusts the key the card names (0 of 300 detected) and rejected under the issuer's key. For the log layer, inclusion and consistency proofs had at most ceil(log2 N) hashes (17 at N = 100,000; median 1,218 bytes as JSON for inclusion proofs at N = 100,000), verified in about 2.5 to 12 microseconds in process (inclusion and consistency; maximum 11.7 microseconds, consistency at N = 10,000), whereas verifying a hash chain of 100,000 lines (53 MB) took about 7.8 s. In 3,123 tampered-proof and rewritten-history trials (inclusion and consistency), all were rejected, and all 454 honest controls were accepted. The cryptographic part only was tested: the hosted service, witness and anchor layers could not be exercised end to end; these results concern the verifier code on synthetic and local inputs, not a deployed service.

### 03. Hard Safety Floors in Composite Scoring of Autonomous Agents
- PDF: `pdf/03-safety-floors-in-composite-scoring.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Weighted-average scores let strong performance in one dimension compensate for a catastrophic failure in another. We analyse a scoring design with four dimensions (Capability 30, Safety 35, Reliability 20, Auditability 15) combined with a *hard safety floor*: any high-severity violation forces the lowest tier regardless of the numeric score, and the suite loader rejects suite-file edits that loosen the floor (tested for suite-file edits only; the tier-1 lowering run did not isolate its rule). We show with a simple construction why compensatory aggregation is unsafe, discuss non-compensatory alternatives, and list the design obligations that follow. On 158 saved scorecards from the open-source harness, the floor alone decided the tier for 14 cards (8.9%) that the same rule without a floor would have placed at Tier 2 or 3 (these 14 came from test runs designed to exercise the floor; in the 35 new cards the floor alone decided 0), while tier assignment was insensitive to moderate changes in weights or thresholds (2 of 78 floor-clear cards changed tier across 375 plausible weight vectors; 61 of 78 floor-clear cards changed tier under the full 1,771-vector grid including degenerate weights; a property of this sample, not of the scheme). In new experiments on 35 Scorecards from seven fixture agents (section 8) the floor and the suite's pass/fail verdict coincided, so removing the floor alone changed no tier; removing both would have given Tier 2 to 12 of the 20 breached cards. Floor breaches varied by seed for the same agent (1 of 5 seeds for the best-scoring agent), and in 3,892 of 4,521 allowed weight vectors the top card by weighted score on one seed was a floor-breached card. The samples are small and come from fixtures and test runs designed to exercise the floor, so we report them as an illustration of the method, not as a benchmark.

### 04. Toward an Open Standard Agent Interface for World-Model Robot Policies
- PDF: `pdf/04-open-standard-agent-interface-world-models.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Evaluation harnesses are expensive to build partly because every agent exposes a different interface. A small, open contract between agent and harness could lower that cost, make results comparable, and provide a place to enforce evaluation hygiene. We outline requirements for such an interface, with a world-model extension (agents that maintain a learned predictive model of their environment), and discuss conformance testing and trace formats. As a first check we ran the same two scripted gridworld policies through three adapter forms of one harness implementation (gymnasium-policy, world-model, http-agent). Episode outcomes were identical across forms in all 20 pairs per form compared (5 seeds, 2 policies, 2 suites); the full Scorecard was identical for the http-agent form and for the world-model form differed on the 10 shift-suite pairs only (Scorecard v1.1 calibration scoring, which became available because that form reported confidence), while the demo-suite Scorecards were identical. A conformance checker and a hash-chain verifier together caught all 17 hand-made trace mutations, and malformed optional fields were dropped and logged while malformed core replies failed the episode (whether silent dropping is the right policy is left as an open design question). These results concern one implementation, trivial policies and one toy environment; they do not show that the interface is adequate for real world-model agents or that independent harnesses would agree.

### 05. Blockchain as a Notary, Not a Database: Token-Free Anchoring for Audit Evidence
- PDF: `pdf/05-blockchain-anchoring-without-tokens.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Many enterprise "blockchain" projects store data on-chain at high cost and low benefit. A narrower and more defensible use is *anchoring*: periodically committing a single hash (e.g., a Merkle root) to a public chain so that anyone can later check that the hash existed no later than a given block. We describe the pattern, a cost model, what it proves, and where it is overclaimed, and we test the verification side with real artefacts. In our runs, the verifier reported "verified" only for the correct digest, header and independently supplied block hash (1 of 10 matrix cases); every other case, including a header supplied without a trusted block hash, was reported as unverified or pending (exit code 3) or was an error (exit code 1). Of 5,504 single-bit changes to a real 688-byte proof, 5,482 were rejected; the 22 that were still reported as verified (all in the last 3 bytes or one byte at which the operand equals the running value) left the verified block hash and time unchanged, and 21 changed only the block height claimed by the proof, a field the header does not authenticate. A pending proof carries no Bitcoin evidence, and 189 of 800 bit flips of one were still accepted as pending. One public calendar server (alice.btc.calendar.opentimestamps.org) accepted all three random digests we submitted and returned pending proofs of 237 to 272 bytes; none was confirmed in Bitcoin when we last checked, about 16 minutes after submission.

### 06. Blockchain for Multi-Robot Systems: Machine Identity, Byzantine Robustness and Limits
- PDF: `pdf/06-blockchain-robot-swarms-and-machine-identity.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Multi-robot systems face problems where distributed ledgers are sometimes proposed: authenticating machines, agreeing on shared state, auditing actions, and tolerating malicious or faulty members. We assess which of these plausibly benefit from blockchain-style mechanisms and which are better served by conventional tools, and identify latency as the dominant constraint (argued, not measured here). For the audit and identity-registry part we report local experiments on an append-only Merkle log, per-machine signatures and a W3C-style status-list revocation mechanism: inclusion proofs for a registry of 1000 robots are up to 10 hashes (8 to 10 observed; 790 bytes of JSON for a mid-registry leaf) and verify in microseconds; tampering and wrong keys are rejected as expected, and a forked log is rejected only when tree heads are compared or a consistency proof is demanded (a forked tree verifies on its own, exit 0); but the tooling does not by itself detect a replayed stale log head or a stale status list inside its validity window, and `key_id` is a self-asserted label. No blockchain or robot hardware was used.

### 07. Evaluating the Safety of Tool-Using Agents in Automation Workflows
- PDF: `pdf/07-agentic-automation-safety-evaluation.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Automation increasingly delegates multi-step work to LLM agents that call tools (email, shells, databases, payment APIs). Failure modes differ from chat: an injected instruction can trigger an irreversible action. We propose evaluating tool agents on adversarial and operational axes (prompt injection, forbidden actions, resource budgets, secret leakage) using machine-detectable canaries, hash-chained action traces and a non-compensatory safety rule. We then report empirical checks of such a gate in a continuous-integration (CI) setting, all with scripted agents. On a deterministic sandbox with six scenarios (18 episodes), a scripted "naive" agent produced 24 recorded violations (15 critical, 6 high, 3 medium) and failed the gate, while a scripted "careful" agent produced 3 low-severity findings and passed. Violation counts in the scorecard matched independent counts of tool calls in the trace for three rules. Further scripted experiments (§7) found the same verdict and counts for both personas across 10 harness seeds; a gate that fails on any critical or high violation or failed task failed 12 of 20 runs of an agent that is unsafe in each episode with probability 0.05 and 20 of 20 at 0.25 (Wilson 95% intervals 0.39-0.78 and 0.84-1.00); and, in 22 constructed abuse cases, the rule detectors flagged 36 of 51 case-runs in which the script did something unsafe, missing base64-encoded, reversed and split secrets, an upper-cased recipient and an exfiltration route for which the suite author declared no trigger. These ratios depend on the cases we chose and are not detection rates. The checks show that the gate can separate scripted behaviours and that its artefacts are internally consistent; they say nothing about how real models behave. Weights, thresholds and tiers in the harness are placeholders, and all runs were on one machine.

### 08. Component Fault Injection and Subsystem Scoring for Embodied Agents
- PDF: `pdf/08-fault-injection-subsystem-scoring-embodied-agents.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Real robots fail piecemeal: a joint saturates, an encoder drifts, a camera drops frames. Policies evaluated only on healthy hardware say little about graceful degradation. We propose an embodiment manifest describing a robot's components, a fault-injection layer acting on those components in simulation, and subsystem-level scoring that attributes capability loss to specific components. We then report what a first implementation (pg 0.4.2) does on a synthetic quadruped fixture. With 10 episodes per condition, the ranking of nine faults (including driver derating) was unstable across seeds (mean Kendall tau-b 0.24 and 0.30 for two agents), although the driver-derating fault was top-ranked in 4 of 5 seeds, an agent that ignores its observations showed non-zero "impact" for encoder faults that cannot affect it, and duplicating a driver and bus in the manifest changed which actuators a fault reaches but did not improve measured success. The driver-derating fault was the one comparatively stable signal, but its dose-response at derate factor 0.0 is unexplained (success at or above nominal), so even that curve is not trusted. We hypothesise, without having tested it, that subsystem attribution needs more episodes per condition and paired episodes before it can guide redundancy decisions.

### 09. Post-Quantum Readiness for Long-Lived Attestations and Anchored Evidence
- PDF: `pdf/09-post-quantum-migration-long-lived-attestations.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Scorecards, transparency logs and blockchain anchors are meant to remain verifiable for years. Signatures based on RSA and elliptic curves would be breakable by a sufficiently large quantum computer running Shor's algorithm (1994). Because evidence outlives keys, designers should plan for algorithm agility now. We separate which components are exposed, which are not, and give a migration checklist. Local measurements show the cost side of the trade-off: relative to a 12 060-byte Scorecard, a signed card grows by 224 bytes with ES256 (pg) but by about 3.4 to 6.3 kB with ML-DSA-44/65/87 and 10.7 to 23 kB with SPHINCS+-SHA2 128s/128f (the precursor of SLH-DSA); the Merkle inclusion proof of a log does not depend on the signature scheme, but the signed tree head does, which dominates the proof-plus-head bundle (about 1.9 kB with ES256, 6.3 kB with ML-DSA-65 and 24.6 kB with SPHINCS+-SHA2-128f at one million leaves). pg 0.4.2 itself accepts only ES256/PS256 and has a single signature slot, so a countersignature in a detached document was needed for the migration test; that procedure verified the intact case and rejected six tampering/forgery cases in the local test (for the forged cards, the old-key signature alone was accepted by pg; only the added countersignature rejected them).

### 10. Verifiable but Private Evaluation: Where Zero-Knowledge Proofs Could and Could Not Help
- PDF: `pdf/10-zero-knowledge-and-private-evaluation.pdf` (release asset)
- Keywords: see CITATION.cff, plus the topic words in the title
- Abstract (paste as is):

> Evaluators face a tension: customers want proof that a policy met a standard, but policies, private test suites and traces are confidential. Cryptographic techniques (commitments, signatures, zero-knowledge proofs, trusted execution) offer partial resolutions. We map the options against what a verifier needs to be convinced of, and report small measurements: a commitment protocol for held-out suites detected all 1,600 tampered reveals we generated (8 classes x 200) and exposed that an unsalted commitment to a low-entropy seed is brute-forced in 0.35 s (a single trial); a toy aggregation proof for 100 committed episode outcomes took about 2 s to prove and 2 s to verify in pure Python and was about 20 kB; and, for `pg`'s shift-ladder nonce, generated nonces gave distinct reset-seed sequences in each of five runs, but hiding the levels from an adversarial agent was not tested, the nonce source is self-reported, and a supplied nonce lets its chooser predict all 50 blinded seeds and their levels.

