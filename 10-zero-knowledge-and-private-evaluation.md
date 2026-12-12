# Verifiable but Private Evaluation: Where Zero-Knowledge Proofs Could and Could Not Help

**Status:** Draft exploratory/position paper. Zero-knowledge machine-learning proving is an active research area with significant cost limits; this paper makes no claim that it is practical for robot-scale evaluation today.

## Abstract
Evaluators face a tension: customers want proof that a policy met a standard, but policies, private test suites and traces are confidential. Cryptographic techniques (commitments, signatures, zero-knowledge proofs, trusted execution) offer partial resolutions. We map the options against what a verifier needs to be convinced of.

## 1. The tension
- Developers will not disclose weights or proprietary simulators.
- Evaluators keep held-out suites private to prevent overfitting.
- Third parties still want assurance the published score was computed correctly.
The reproducibility approach (re-run with hashed artefacts) fails when artefacts cannot be shared.

## 2. Options
| Technique | What it gives | Limits |
|---|---|---|
| Hash commitments | Binds a score to a hidden artefact; later selective reveal | No proof of computation |
| Signed scorecards by a trusted evaluator | Provenance | Trust in evaluator |
| Trusted execution environments (TEEs) with remote attestation | Evidence the code ran unmodified in an isolated enclave | Hardware vendor trust; side-channel history |
| Zero-knowledge proofs (Goldwasser, Micali, Rackoff, 1985; modern SNARK/STARK systems) | Prove "this computation on committed inputs yields this score" without revealing inputs | Proving cost; hard for large neural nets and stateful simulators |
| Multi-party evaluation / split custody | No single party sees all | Operational complexity |

## 3. Realistic scope for ZK
Proving *score aggregation* (given committed per-episode results, the tier and weighted score follow from the published rule, including the safety floor) is a small, deterministic circuit and is plausibly practical. Proving *simulation execution* or *neural policy inference* is far more expensive and is the research frontier. A staged path: (1) commit to per-episode results; (2) prove aggregation in ZK; (3) use TEEs for the run; (4) explore ZK for inference as the technology matures.

## 4. Trust assumptions to state explicitly
The proof guarantees correctness relative to committed inputs; it does not guarantee those inputs came from an honest run. Input integrity comes back to sandboxing, TEE attestation, and the hash-chained trace. Also state the setup assumptions (trusted setup versus transparent systems).

## 5. Research questions
How much overhead for proving the aggregation rule at realistic episode counts? Can selective disclosure let a verifier test a predicate ("no high-severity violations") without seeing the trace? How should private suites be rotated and later revealed to allow audit?

## References
- Goldwasser, S., Micali, S., Rackoff, C. (1985). The knowledge complexity of interactive proof-systems. STOC.
- Ben-Sasson, E. et al. (2014). Succinct non-interactive zero knowledge for a von Neumann architecture. USENIX Security.
