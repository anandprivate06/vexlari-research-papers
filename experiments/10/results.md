# Experiments for paper 10 (verifiable but private evaluation) - results

**No zero-knowledge proof of an actual evaluation (simulation, policy inference or the Scoring v1 rule) was produced.** What was run: (A) a hash-commitment/Merkle protocol prototype with tamper and hiding tests, including an end-to-end use with real `pg` runs; (B) toy zero-knowledge proofs of "committed score >= threshold" and "committed per-episode pass bits sum to >= threshold", built by the author on an elliptic-curve library (not a SNARK/STARK, not audited), plus a probe of the one PyPI "ZK" package that installed; (C) pg 0.4.2 shift-ladder nonce behaviour. Everything uses synthetic data or tiny public suites.

## Environment
Python 3.12.3, Ubuntu 24.04, AMD EPYC 9V45 (8 vCPU shared, load average 30-145 during part of the work: timings are indicative upper bounds). pg 0.4.2 local backend (clone at commit 55f11016e9aff6f36aef079158f059c5bc20f76d). Own venv `venv/` (not stored; recreate from `requirements-freeze.txt`): ECPy 1.2.5, noknow 0.2.0, py_ecc 8.0.0 (installed, not used). Scripts were run as `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 600 <python> -I scripts/<name>.py` from `/tmp`.
Install attempts for proof libraries are in `evidence/pip_attempts.txt`: `bulletproofs`, `pysnark`, `python-bulletproofs`, `bulletproof`, `zkp-lib` not available on PyPI; `zksk` and `pybulletproofs` failed to build. No Groth16/Bulletproofs/STARK library could be installed.

## A. Hash-commitment protocol (`scripts/commit_protocol.py`, tests `scripts/test_commitments.py`, output `results_commitments.json`)
Scheme: per held-out item (seed, params) a fresh 128-bit salt; leaf = SHA-256 over length-prefixed (salt, canonical JSON); Merkle root; published commitment = SHA-256(suite id, number of items, root). Reveal = items + salts; selective reveal = item + salt + Merkle path. Python standard library only. This is a binding/hiding commitment, **not** a proof of computation.
Test generation RNG is seeded (20261212); salts come from `secrets`, so commitment values differ per run.

| test | trials | result |
|---|---|---|
| honest reveal verifies | 200 | 200 accepted |
| tamper: flip 1 seed bit / alter 1 param / flip 1 salt bit / swap two items with their salts / drop an item / append an item / duplicate last item / wrong suite id | 200 each (swap: 200 with distinct items) | 0 wrongly accepted in every class |
| selective reveal via Merkle path (suites of 2-40 items) | 100 | 100 honest accepted; altered item 0 accepted; other item with wrong path 0 accepted |
| hiding 1: same suite committed 2000 times with fresh salts | 2000 | 2000 distinct; mean set bits 127.71 of 256 (sd 7.76; expected 128, 8.0) |
| avalanche: flip 1 seed bit, same salts | 500 | mean flipped output bits 128.0 (sd 8.11) |
| hiding 2: naive distinguisher (popcount of first 8 bytes) between commitments to two different suites | 3000 each | accuracy 0.5017 (chance 0.5; about +-0.013 at 95 % if random). One naive feature only; this is not a hiding proof |
| low-entropy item, 2^18 seed space | 1 | **unsalted** SHA-256 commitment: seed recovered by brute force in 0.35 s (single trial); with a random salt unknown to the attacker the same search finds nothing (a wrong-salt guess fails; no security proof) |

Take-away: tamper detection and hiding behave as expected for SHA-256 commitments; hiding for small seed spaces depends entirely on the salt, which any real protocol must require.

### A2. End-to-end with real pg runs (`scripts/pg_commit_e2e.py`, `results_commit_e2e.json`, `runs/commit_e2e_*`)
3 repetitions with fresh random held-out seeds: evaluator commits to 3 seeds, then `pg run gridworld-demo --agent examples/random_agent.py --seed S` for each, then reveals. The verifier checks that the reveal opens the commitment and that each Scorecard's `manifest.seed` equals the committed seed. Results: reveal opens commitment 3/3; Scorecard seeds match committed seeds 9/9; an evaluator who ran a different seed for one item was detected 3/3 by the seed check; a reveal with a changed seed was rejected 3/3. Success rates observed (gridworld-demo, random agent, 20 episodes): 0.15-0.40 across the 9 runs, e.g. rep 1: 0.30, 0.25, 0.25. pg itself has no commitment feature; this is an external wrapper, and the check "card seed = committed seed" is only as trustworthy as the Scorecard (self-assessed, unsigned here).

## B. Toy zero-knowledge proofs (`scripts/toy_threshold_proof.py`, output `results_zk_toy.json`)
Group arithmetic from ECPy (secp256k1). The protocol (Pedersen commitments, Fiat-Shamir Schnorr/CDS sigma protocols, bit-decomposition range proof) was written by the author for this experiment; it is a toy, unaudited, not constant-time. No trusted setup is needed in this construction (hash-derived second generator).
Statements: S1 knowledge of the opening of a commitment; S2 committed score (per-mille integer) >= T via a 10-bit range proof on C - T*G; S3 N committed episode outcomes are bits and their sum >= T (N bit proofs, homomorphic sum, range proof on sum - T). **S3 proves only a pass-count threshold; it does not implement weights, tiers or the Scoring v1 safety floor, and says nothing about whether the committed bits came from an honest run.**

Correctness/soundness tests (all as expected): honest S1, S2 accepted; wrong opening rejected; a threshold above the committed value rejected; a cheating prover (score 500, threshold 700) using the wrap-around bits of the negative difference rejected; 60 random single-field mutations of an S2 proof, 60 rejected; S3 with 6 of 10 passing but claiming >= 8 using wrap-around rejected; a commitment to value 2 does not pass the bit proof.

Size and time (5 repetitions per cell; mean (sd) seconds; wall-clock on a loaded shared VM; a single scalar multiplication in ECPy takes 4.6 ms (sd 1.6 ms, 50 reps)):
| statement | proof bytes | prove | verify |
|---|---|---|---|
| S1 opening | 97 | 0.0075 (0.0001) | 0.0134 (0.0034) |
| S2 score >= T (10-bit range) | 1950 | 0.168 (0.015) | 0.208 (0.019) |
| S3 N=10 episodes | 2535 | 0.373 (0.082) | 0.549 (0.130) |
| S3 N=25 | 5655 | 0.821 (0.159) | 1.070 (0.293) |
| S3 N=50 | 10725 | 1.584 (0.373) | 1.009 (0.137) |
| S3 N=100 | 20670 | 1.946 (0.114) | 2.137 (0.149) |
Proof size grows linearly in N (about 200 bytes per episode); a succinct SNARK/STARK would not, which is the reason these numbers show feasibility of the small aggregation statement only, not a comparison to production systems. Timing noise (e.g. N=50 prove > verify) reflects machine load.

### B2. PyPI package `noknow` 0.2.0 (`scripts/noknow_probe.py`, `results_noknow.json`)
Schnorr-style proof of knowledge of a hash-derived secret; no range or threshold statements, so it cannot prove "score >= T". 40 runs: honest verify 40/40 accepted; a wrong claim string rejected; proof + signature about 891 bytes; prove 5.2 ms (sd 2.4), verify 9.6 ms (sd 3.5). In 39 of 40 runs the sha256-derived private scalar was recoverable from the public proof values alone (the response is computed over the integers without reduction modulo the group order and with a random nonce of only field size, so response // challenge returns the key up to a small offset). This was tested only on version 0.2.0; it is reported as the reason the package was not used for statements. We did not assess whether this is intended behaviour of the package's API, did not evaluate its security otherwise, and have not contacted its maintainers; it is not a vulnerability report and not a claim about other libraries.

## C. pg shift-ladder nonce (`scripts/pg_nonce_experiment.py`, `results_nonce.json`, `runs/nonce_*`)
Suite `gridworld-shift` 0.1.0, probe agent that logs every reset seed. Five default runs with identical `--seed 1`: 5 distinct nonces, 5 distinct reset-seed sequences (60 resets per run: 50 ladder episodes with nonce-derived seeds and 10 that are identical across runs, i.e. a public-seed part, overlap 10), `nonce_source: generated`, success 1.0 in all 5.
Re-run with `--shift-nonce` set to run 1's recorded nonce: recorded `nonce_source: supplied`; reset-seed sequence identical to run 1; results identical (ignoring ids, time, latency, hardware). Using only the supplied nonce and the formula in `provingground/runner.py` (`_agent_seed`), the script predicted 50 of the 60 seeds the agent received, 10 per level S0-S4, i.e. whoever chose the nonce can map each ladder seed to its level; a different run's nonce predicted 0. `pg validate` prints for the supplied-nonce card: "the levels were not hidden from whoever chose it; use it to reproduce a run, not as blinded evidence" (exit 0, card valid), and for a generated-nonce card a note that the source is self-reported. A malformed nonce (`ABC`) is rejected (exit 1, "32 lower-case hex characters"); `--shift-nonce` on a non-ladder suite is silently accepted (exit 0).
So pg's blinding is a commit-free design: a fresh per-run secret nonce that is recorded after the run, and the trust statement for the nonce source is limited to hosted/verified runs (not tested here).

## Not done
No ZK proof of simulation or neural policy inference; no proof of the Scoring v1 rule including safety floor; no SNARK/STARK/Groth16/Bulletproofs library benchmark (none installed); no TEE/attestation experiment (no hardware); no MPC; no hosted-service (verified-run) test; commitments were not integrated into pg and the Scorecard seed check is unsigned. Timings on a loaded shared VM, 5 repetitions.

## Files
`scripts/`, `runs/`, `results_*.json`, `evidence/pip_attempts.txt`, `requirements-freeze.txt`, `SHA256SUMS`.

Artefact location: traces and large raw artefacts are not in git; they are in the release asset `evidence-traces-2026-12-12.tar.gz` (tag `evidence-traces-2026-12-12`, extract at repository root) of https://github.com/anandprivate06/vexlari-research-papers.
