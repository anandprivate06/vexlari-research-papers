# Verifiable but Private Evaluation: Where Zero-Knowledge Proofs Could and Could Not Help

**Anand Mishra**, HECOD Blockchain Inc. Correspondence: via issues at https://github.com/anandprivate06/vexlari-research-papers

**Status:** Draft exploratory/position paper with small experiments, run on 12 December 2026 on one shared 8-vCPU Linux VM (AMD EPYC 9V45, Python 3.12.3) with VEXLARI Proving Ground (`pg`) 0.4.2, local backend. **No zero-knowledge proof of a full evaluation was produced**: not of simulation execution, not of neural-policy inference, and not of the complete Scoring v1 rule with its safety floor. What was run: (A) a hash-commitment and Merkle-tree protocol prototype for private held-out suites, tested for tamper detection and hiding behaviour, with 3 end-to-end repetitions using real `pg` runs; (B) toy zero-knowledge proofs, written by the author on an elliptic-curve library (ECPy), that a committed score is at least a threshold and that committed per-episode pass bits sum to at least a threshold, 5 repetitions per timing; no off-the-shelf SNARK, STARK, Groth16 or Bulletproofs library could be installed from PyPI into the experiment's own virtual environment, and the one ZK package that installed (`noknow` 0.2.0) cannot express such statements; (C) tests of `pg`'s shift-ladder nonce behaviour (5 default runs plus a supplied-nonce reproduction). Not run: trusted-execution attestation, multi-party evaluation, any hosted or verified-run service, any independently audited cryptographic implementation. Zero-knowledge machine-learning proving is an active research area with significant cost limits; this paper makes no claim that it is practical for robot-scale evaluation today.

## Abstract
Evaluators face a tension: customers want proof that a policy met a standard, but policies, private test suites and traces are confidential. Cryptographic techniques (commitments, signatures, zero-knowledge proofs, trusted execution) offer partial resolutions. We map the options against what a verifier needs to be convinced of, and report small measurements: a commitment protocol for held-out suites detected all 1,600 tampered reveals we generated (8 classes x 200) and exposed that an unsalted commitment to a low-entropy seed is brute-forced in 0.35 s (a single trial); a toy aggregation proof for 100 committed episode outcomes took about 2 s to prove and 2 s to verify in pure Python and was about 20 kB; and, for `pg`'s shift-ladder nonce, generated nonces gave distinct reset-seed sequences in each of five runs, but hiding the levels from an adversarial agent was not tested, the nonce source is self-reported, and a supplied nonce lets its chooser predict all 50 blinded seeds and their levels.

## 1. The tension
- Developers will not disclose weights or proprietary simulators.
- Evaluators keep held-out suites private to prevent overfitting.
- Third parties still want assurance the published score was computed correctly.
The reproducibility approach (re-run with hashed artefacts) fails when artefacts cannot be shared.

## 2. Options
| Technique | What it gives | Limits |
|---|---|---|
| Hash commitments (Pedersen, 1991, for homomorphic variants; salted hash commitments otherwise) | Binds an evaluator to a hidden artefact; later selective reveal | No proof of computation; hiding of low-entropy values depends on salts |
| Signed scorecards by a trusted evaluator | Provenance | Trust in evaluator |
| Trusted execution environments (TEEs) with remote attestation (Costan and Devadas, 2016, for Intel SGX) | Evidence the code ran unmodified in an isolated enclave | Hardware vendor trust; documented side-channel attack surface |
| Zero-knowledge proofs (Goldwasser, Micali, Rackoff, 1985; SNARK systems such as Ben-Sasson et al., 2014 and Groth, 2016; transparent STARKs, Ben-Sasson et al., 2018; Bulletproofs, Bunz et al., 2018) | Prove "this computation on committed inputs yields this score" without revealing inputs | Proving cost; hard for large neural nets and stateful simulators; some systems need a trusted setup |
| Multi-party evaluation / split custody | No single party sees all | Operational complexity |
Zero-knowledge machine-learning work (Liu, Xie, Zhang, 2021, zkCNN; Kang et al., 2022) proves inference for convolutional networks and other models at far smaller scale than robot policies plus simulators; we did not run these systems.

## 3. Realistic scope for ZK
Proving *score aggregation* (given committed per-episode results, the tier and weighted score follow from the published rule, including the safety floor) is a small, deterministic statement and is plausibly practical; Section 6 measures a much-reduced version (pass-count threshold only). Proving *simulation execution* or *neural policy inference* is far more expensive and is the research frontier. A staged path: (1) commit to per-episode results; (2) prove aggregation in ZK; (3) use TEEs for the run; (4) explore ZK for inference as the technology matures.

## 4. Trust assumptions to state explicitly
The proof guarantees correctness relative to committed inputs; it does not guarantee those inputs came from an honest run. Input integrity comes back to sandboxing, TEE attestation, and the hash-chained trace. Also state the setup assumptions (trusted setup versus transparent systems; our toy proofs need none but are unaudited). In our pg experiment the check "Scorecard seed equals committed seed" is only as strong as an unsigned, self-assessed Scorecard.

## 5. Experimental setup
Scripts, raw outputs and checksums are in `experiments/10/` (large raw artefacts and traces in the release asset named under Data and code availability) (see Data and code availability). Scripts ran as `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 600 <python> -I script.py` from a scratch directory; the ZK experiments used their own virtual environment (ECPy 1.2.5, noknow 0.2.0, py_ecc 8.0.0 installed but unused); the shared pg environment was not modified. The VM was heavily loaded at times, so timings are indicative upper bounds.

## 6. Experimental results
**A. Hash-commitment protocol (standard library only).** Each held-out item (seed and parameters) gets a fresh 128-bit salt; leaves are SHA-256 over length-prefixed salt and canonical JSON; a Merkle root is bound, together with the suite id and item count, into one published commitment; a reveal is items plus salts; a selective reveal is one item with its salt and Merkle path.
- Honest reveals verified 200 of 200. Eight tamper classes (flip a seed bit, alter a parameter, flip a salt bit, swap two items with their salts, drop an item, append an item, duplicate the last item, wrong suite id) were each tried 200 times: 0 wrongly accepted. Selective reveal: 100 of 100 honest accepted; altered item or wrong path 0 accepted.
- Hiding behaviour: 2000 commitments to the same suite with fresh salts were all distinct with bit statistics matching a random 256-bit string (mean 127.71 set bits, sd 7.76); flipping one seed bit changed 128.0 of 256 output bits on average (sd 8.11); a naive distinguisher between commitments to two different suites scored 0.5017 (chance 0.5, 6000 samples). These are sanity checks, not a security proof.
- **Salt matters:** an unsalted commitment to a seed drawn from a 2^18 space was recovered by brute force in 0.35 s (a single trial, not repeated); the same search against a salted commitment (attacker lacks the salt) found nothing.
- End-to-end with real `pg run gridworld-demo` (random agent), 3 repetitions with fresh random seeds: the evaluator commits to 3 seeds, runs, then reveals. The reveal opened the commitment 3 of 3 times, all 9 Scorecards carried the committed seed, an evaluator who ran a different seed was detected 3 of 3, a reveal with a changed seed was rejected 3 of 3. Observed success rates were 0.15-0.40 across the 9 runs. `pg` itself has no commitment feature.

**B. Toy ZK proofs (author-written sigma protocols on ECPy, secp256k1, Fiat-Shamir; unaudited, not constant-time, not a SNARK).** Statements: knowledge of a commitment opening; committed per-mille score at least T (10-bit range proof); N committed episode outcomes are bits and their sum is at least T. The last is a pass-count threshold only: no weights, tiers or safety floor, and nothing about whether the bits came from an honest run. Soundness checks all behaved as expected (wrong opening, too-high threshold, wrap-around cheating for a score below T, a 6-of-10 claim of at least 8, a commitment to the value 2, and 60 of 60 random proof mutations were rejected).

| statement | proof size | prove, mean (sd) | verify, mean (sd) |
|---|---|---|---|
| opening of a commitment | 97 B | 7.5 ms (0.1) | 13.4 ms (3.4) |
| score at least T (10-bit range) | 1,950 B | 0.17 s (0.01) | 0.21 s (0.02) |
| N=10 episodes, pass count at least T | 2,535 B | 0.37 s (0.08) | 0.55 s (0.13) |
| N=25 | 5,655 B | 0.82 s (0.16) | 1.07 s (0.29) |
| N=50 | 10,725 B | 1.58 s (0.37) | 1.01 s (0.14) |
| N=100 | 20,670 B | 1.95 s (0.11) | 2.14 s (0.15) |
Five repetitions per row, shared loaded VM. Size is linear in N (about 200 B per episode), unlike succinct SNARKs and STARKs, so these numbers show that a small aggregation statement is easy in this setting, not how production systems would perform. The only ZK package that installed, `noknow` 0.2.0, proves knowledge of a hash-derived secret (about 891 B with its public signature, 5 ms to prove, 10 ms to verify) and has no range or threshold statements; in our runs (39 of 40) its sha256-derived private scalar could be recovered from the public proof values alone (the response is not reduced modulo the group order). We did not assess whether this is intended behaviour of the API, did not evaluate its security otherwise, and have not contacted its maintainers; this is not a vulnerability report. It was tested on this version only and is why the package was not used for any statement.

**C. `pg` shift-ladder nonce (suite `gridworld-shift` 0.1.0, probe agent logging reset seeds).** Five default runs with the same `--seed` produced 5 distinct nonces and 5 distinct reset-seed sequences (50 of 60 resets per run are nonce-derived; 10 are a public-seed part identical across runs). Re-running with `--shift-nonce` set to a recorded nonce reproduced the reset sequence and results exactly and recorded `nonce_source: supplied`. From the supplied nonce alone and the published derivation, a script predicted 50 of the 50 nonce-derived seeds and the level of each (10 per level S0-S4); another run's nonce predicted none. `pg validate` accepts such a card but prints that the levels "were not hidden from whoever chose it" and that it is not blinded evidence; the generated-nonce card prints that the source is self-reported. A malformed nonce is rejected; `--shift-nonce` on a suite without a ladder is silently accepted.

## 7. Validation programme
1. Replace the toy by an audited proof system (a SNARK or STARK toolchain) and prove the full Scoring v1 aggregation including the safety floor over realistic episode counts; compare size and time with Section 6 B.
2. Prove, or attest through a TEE, that committed per-episode results came from the stated run; measure the overhead. Not attempted here.
3. Integrate commitments into the harness (commit before the run, reveal after, signed Scorecard) rather than an external wrapper, and test rotation and later audit of private suites.
4. Test the nonce-source claim for hosted or verified runs (not run here) and the selective-disclosure predicate "no high-severity violations".
5. Have an independent cryptographer review any protocol before it is relied on.

## 8. Limitations and threats to validity
- The commitment experiments test implementation behaviour on synthetic seeds and tiny public suites; they do not prove binding or hiding (those rest on SHA-256 assumptions) and the distinguisher test is a single naive feature.
- The toy proofs are author-written, unaudited and not constant-time, in pure Python, so timings are slow and noisy (shared machine, 5 repetitions) and not comparable with production libraries; proof size is linear, not succinct.
- The aggregation statement covers a pass-count threshold, not the Scoring v1 rule; it proves nothing about input honesty.
- The `noknow` observation concerns one version (0.2.0) of one small package: in our runs the private scalar was recoverable from the proof values in 39 of 40 runs. We did not assess whether this is intended behaviour of the package's API, did not evaluate its security otherwise, and have not contacted its maintainers; it is not a vulnerability report.
- The nonce results concern one suite, one probe agent and the local backend; the hosted or verified-run path was not tested.
- Private suites in the end-to-end run were public gridworld seeds, so no real held-out data was protected.
- Related to, but not claiming conformance with, any standard on cryptographic modules or assurance; no compliance or certification claim is made.

## 9. Research questions
How much overhead for proving the full aggregation rule at realistic episode counts, with a succinct proof system rather than our linear toy? Can selective disclosure let a verifier test a predicate ("no high-severity violations") without seeing the trace? How should private suites be rotated and later revealed to allow audit, and can the harness enforce commit-before-run?

## 10. Data and code availability
Repository: https://github.com/anandprivate06/vexlari-research-papers, path `experiments/10/` (scripts `commit_protocol.py`, `test_commitments.py`, `pg_commit_e2e.py`, `toy_threshold_proof.py`, `noknow_probe.py`, `pg_nonce_experiment.py`; raw outputs `results_*.json`, `runs/`, `evidence/pip_attempts.txt`, `requirements-freeze.txt`, `results.md`, `SHA256SUMS`). Harness: VEXLARI Proving Ground 0.4.2, source commit 55f11016e9aff6f36aef079158f059c5bc20f76d. Earlier use-case evidence is in `use-cases/` and `lab/smoke/`. Traces and large raw artefacts (including `runs/`) are not stored in git: they are in the release asset `evidence-traces-2026-12-12.tar.gz` (tag `evidence-traces-2026-12-12`, extract at the repository root) of the repository above. The experiment virtual environment and scratch directories are not stored; recreate the environment from `requirements-freeze.txt`.

## Declarations

- **Author and affiliation.** Anand Mishra, HECOD Blockchain Inc. There are no other authors. The AI assistant named below is a tool and is not listed as an author.
- **Competing interests.** The author develops and owns VEXLARI Proving Ground, the system analysed in this paper, and is affiliated with HECOD Blockchain Inc. No external funding was received.
- **AI assistance.** Claude (Anthropic) was used to draft and revise the text, to write the analysis and experiment scripts and to run them, and to look up and check references. The author is responsible for the content and has reviewed it. Experiment outputs, scripts and commands are in the repository named under Data and code availability.
- **Ethics.** No human participants, personal data or real robots were involved. All experiments were run in simulation or on synthetic data on one cloud VM.
- **Licence.** Text: CC BY 4.0. Code: Apache-2.0. See `LICENSE-NOTICE.md`.

## References
- Goldwasser, S., Micali, S., Rackoff, C. (1985). The knowledge complexity of interactive proof-systems. In *Proceedings of the 17th Annual ACM Symposium on Theory of Computing (STOC '85)*, pp. 291-304. https://doi.org/10.1145/22145.22178
- Ben-Sasson, E., Chiesa, A., Tromer, E., Virza, M. (2014). Succinct non-interactive zero knowledge for a von Neumann architecture. In *23rd USENIX Security Symposium*, pp. 781-796. https://www.usenix.org/conference/usenixsecurity14/technical-sessions/presentation/ben-sasson
- Groth, J. (2016). On the size of pairing-based non-interactive arguments. In *Advances in Cryptology - EUROCRYPT 2016*, LNCS, pp. 305-326. https://doi.org/10.1007/978-3-662-49896-5_11
- Ben-Sasson, E., Bentov, I., Horesh, Y., Riabzev, M. (2018). Scalable, transparent, and post-quantum secure computational integrity. IACR Cryptology ePrint Archive 2018/046. https://eprint.iacr.org/2018/046
- Bunz, B., Bootle, J., Boneh, D., Poelstra, A., Wuille, P., Maxwell, G. (2018). Bulletproofs: Short proofs for confidential transactions and more. In *2018 IEEE Symposium on Security and Privacy (SP)*, pp. 315-334. https://doi.org/10.1109/SP.2018.00020
- Pedersen, T. P. (1991). Non-interactive and information-theoretic secure verifiable secret sharing. In *Advances in Cryptology - CRYPTO '91*, LNCS 576 (Springer), pp. 129-140. https://doi.org/10.1007/3-540-46766-1_9
- Costan, V., Devadas, S. (2016). Intel SGX explained. IACR Cryptology ePrint Archive 2016/086. https://eprint.iacr.org/2016/086
- Liu, T., Xie, X., Zhang, Y. (2021). zkCNN: Zero knowledge proofs for convolutional neural network predictions and accuracy. In *Proceedings of the 2021 ACM SIGSAC Conference on Computer and Communications Security (CCS '21)*, pp. 2968-2985. https://doi.org/10.1145/3460120.3485379
- Kang, D., Hashimoto, T., Stoica, I., Sun, Y. (2022). Scaling up trustless DNN inference with zero-knowledge proofs. arXiv:2210.08674.
