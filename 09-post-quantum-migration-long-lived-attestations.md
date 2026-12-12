# Post-Quantum Readiness for Long-Lived Attestations and Anchored Evidence

**Anand Mishra**, HECOD Blockchain Inc. Correspondence: via issues at https://github.com/anandprivate06/vexlari-research-papers

**Status:** Draft technology paper with a local, software-only measurement component (12 December 2026). It reasons about cryptographic risk and does not claim any particular quantum timeline. What was run: size and timing measurements of classical and post-quantum signature schemes from PyPI libraries; signed-Scorecard and transparency-log size measurements; and a scripted re-signing (countersignature) procedure test, all using VEXLARI Proving Ground (pg) 0.4.2 (local backend) where pg supports the scheme. Machine: one shared Azure VM, 8 vCPU AMD EPYC 9V45, Linux 7.0.0-1020-azure, Python 3.12.3, `cryptography` 51.0.1 (OpenSSL 4.1.1), `pqcrypto` 0.3.4, `SLH-DSA` 0.2.5. Timings are CPU time of the measuring process, 5 repetitions (each the mean over a batch), median and range; the host was shared (load average about 7 to 12 on the reported timing run). **Not run:** any quantum computer or quantum-attack simulation (no claim about attack feasibility or timing); any hardware (HSM/KMS, secure elements, constrained robot CPUs); any blockchain or on-chain signature migration; any trusted-timestamp or anchoring service (so the "forge the past" defence is argued, not tested); interoperability or conformance testing of any library against NIST test vectors; ML-KEM (key encapsulation) was not examined. Every reference was checked on 12 December 2026 (see References).

## Abstract
Scorecards, transparency logs and blockchain anchors are meant to remain verifiable for years. Signatures based on RSA and elliptic curves would be breakable by a sufficiently large quantum computer running Shor's algorithm (1994). Because evidence outlives keys, designers should plan for algorithm agility now. We separate which components are exposed, which are not, and give a migration checklist. Local measurements show the cost side of the trade-off: relative to a 12 060-byte Scorecard, a signed card grows by 224 bytes with ES256 (pg) but by about 3.4 to 6.3 kB with ML-DSA-44/65/87 and 10.7 to 23 kB with SPHINCS+-SHA2 128s/128f (the precursor of SLH-DSA); the Merkle inclusion proof of a log does not depend on the signature scheme, but the signed tree head does, which dominates the proof-plus-head bundle (about 1.9 kB with ES256, 6.3 kB with ML-DSA-65 and 24.6 kB with SPHINCS+-SHA2-128f at one million leaves). pg 0.4.2 itself accepts only ES256/PS256 and has a single signature slot, so a countersignature in a detached document was needed for the migration test; that procedure verified the intact case and rejected six tampering/forgery cases in the local test (for the forged cards, the old-key signature alone was accepted by pg; only the added countersignature rejected them).

## 1. What is exposed
- **Public-key signatures (RSA, ECDSA, Ed25519):** vulnerable to Shor-type attacks (Shor, 1994) on factoring and discrete logarithms. Affects signed scorecards, release signing, certificate chains, and blockchain transaction signatures.
- **Hash functions (SHA-256) and hash chains/Merkle trees:** generic quantum search (Grover, 1996) gives at most a quadratic speed-up against preimage search, roughly halving effective security bits in that setting, so SHA-256 is generally expected to retain a margin; collision-finding and real-world cost estimates are more subtle **[VALIDATE]**. Hash-chained traces and Merkle logs are comparatively robust. Section 5 (E3) shows the log's proof structure uses only SHA-256 and so is independent of the signature scheme.
- **Symmetric encryption (AES-256):** generally considered adequate with 256-bit keys **[VALIDATE]**; not examined here.

## 2. The "forge the past" problem
For attestations, the risk is not only future confidentiality but *retroactive forgery*: if a key is later recoverable, an attacker might sign a fabricated historical scorecard. Defences: timestamp anchoring (a trustworthy anchor shows the legitimate signature existed before the break), hash-based commitments, and re-signing/renewal of archives with new algorithms (cf. the long-term archive timestamp renewal practice of the Evidence Record Syntax, RFC 4998, which builds on time-stamping per RFC 3161). In this paper only the cryptographic mechanics of re-signing are tested (E4); no time-stamping service was used, so the temporal part of the defence is not evaluated.

## 3. Standards
NIST published its first three post-quantum standards on 13 August 2024: FIPS 203 (ML-KEM, module-lattice key encapsulation), FIPS 204 (ML-DSA, module-lattice digital signatures) and FIPS 205 (SLH-DSA, stateless hash-based signatures, based on SPHINCS+). SLH-DSA's security rests on hash-function properties rather than lattice assumptions, which is attractive for evidence systems despite larger signatures (Section 5). Stateful hash-based schemes are separate (RFC 8554 LMS, RFC 8391 XMSS; NIST SP 800-208) and require state management that is awkward for distributed signers **[VALIDATE]**. Falcon, whose NIST standard is to be FN-DSA (FIPS 206), is included in the measurements only as a size/speed data point. Status check on 12 December 2026: the NIST post-quantum project page (https://csrc.nist.gov/projects/post-quantum-cryptography, page dated 10 December 2026) lists only FIPS 203, 204 and 205 as published standards and describes Falcon standardization as underway; the FIPS list (https://csrc.nist.gov/publications/fips) shows no FIPS 206; and the drafts-open-for-comment page (https://csrc.nist.gov/publications/drafts-open-for-comment) lists no FIPS 206 or FN-DSA draft. NIST slides from September 2025 (https://csrc.nist.gov/csrc/media/presentations/2025/fips-206-fn-dsa-(falcon)/images-media/fips_206-perlner_2.1.pdf) described the draft as written and awaiting approval. We did not search the Federal Register directly. On these sources neither a draft nor a final FIPS 206 was public on that date, and this paper treats FN-DSA as unpublished. This paper is related to these standards; it makes no claim of compliance or certification with any of them, and the libraries used were not conformance-tested here.

## 4. Migration checklist
1. Inventory every place a signature or public-key exchange is used.
2. Record the algorithm identifier in every signed object (algorithm agility). *Observed (E2): pg 0.4.2 records `signature.alg` but its schema accepts only ES256, PS256 and RS256 and rejects any other value.*
3. Support dual/hybrid signatures (classical + PQ) during transition. *Observed (E2): pg 0.4.2 allows one signature member and rejects additional top-level members, so a dual signature needs a schema change or a detached countersignature (E4).*
4. Anchor log heads so older signatures retain timestamp evidence (not tested here).
5. Plan key rotation and archive re-signing schedules. *E4 gives the local cost of countersigning 50 copies of one card.*
6. Watch dependencies: HSM/KMS support, signing-service libraries, blockchain wallet schemes (not tested).
7. Be honest in documentation: a quantum backend stub or "quantum-ready" label is not itself a security property.

## 5. Experimental results
All scripts, raw outputs, exact commands and checksums are in `experiments/09/` (see Data and code availability). Runs used `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 <venv python> -I <script> ...` in scratch directories; packages were installed from PyPI into an experiment-owned virtual environment only. The base object is a Scorecard v1 (12 060 bytes unsigned; 7 073 bytes of RFC 8785 canonical JSON, which is the signing input pg uses) from an earlier `gridworld-demo` run.

**E1: key and signature sizes, and keygen/sign/verify time.** In-process, single thread, message = the 7 073-byte canonical card; CPU ms per operation, median [min-max] over 5 repetitions. ECDSA signature size is the DER form (pg and JWS use the 64-byte raw form).

| Scheme (library) | public key B | signature B | keygen ms | sign ms | verify ms |
|---|---|---|---|---|---|
| ECDSA P-256 / SHA-256 (cryptography) | 91 (DER SPKI) | 70-72 | 0.015 [0.015-0.015] | 0.029 [0.028-0.029] | 0.075 [0.069-0.076] |
| RSA-3072 PSS (cryptography) | 422 | 384 | 147.8 [73.9-214.3] | 0.853 [0.846-0.874] | 0.066 [0.065-0.068] |
| Ed25519 (cryptography) | 32 | 64 | 0.035 [0.032-0.036] | 0.052 [0.049-0.054] | 0.122 [0.118-0.122] |
| ML-DSA-44 (cryptography) | 1312 | 2420 | 0.046 [0.045-0.046] | 0.156 [0.147-0.175] | 0.059 [0.057-0.060] |
| ML-DSA-65 (cryptography) | 1952 | 3309 | 0.093 [0.091-0.094] | 0.267 [0.245-0.279] | 0.076 [0.069-0.077] |
| ML-DSA-87 (cryptography) | 2592 | 4627 | 0.103 [0.098-0.105] | 0.261 [0.241-0.302] | 0.103 [0.097-0.107] |
| Falcon-512 (pqcrypto/PQClean) | 897 | 651-660 | 15.06 [14.52-16.63] | 4.553 [4.410-4.802] | 0.080 [0.078-0.085] |
| SPHINCS+-SHA2-128s-simple (pqcrypto) | 32 | 7856 | 91.9 [87.9-93.0] | 686.3 [644.1-707.2] | 0.665 [0.620-0.719] |
| SPHINCS+-SHA2-128f-simple (pqcrypto) | 32 | 17088 | 1.449 [1.420-1.465] | 31.70 [28.86-33.44] | 1.866 [1.732-1.911] |
| SPHINCS+-SHA2-192s-simple (pqcrypto) | 48 | 16224 | 129.9 [118.6-140.0] | 1163 [911-1261] | 0.775 [0.740-0.869] |
| SPHINCS+-SHA2-256f-simple (pqcrypto) | 64 | 49856 | 5.097 [3.635-5.326] | 85.20 [76.67-100.9] | 2.594 [2.235-2.713] |

Notes: `pqcrypto` wraps PQClean's round-3.1 SPHINCS+ ("simple" variants), which is the precursor of, and not bit-compatible with, FIPS 205 SLH-DSA; E5 cross-checks sizes against the FIPS 205-based pure-Python `slh-dsa` package: SLH-DSA-SHA2-128s gives a 7 856-byte signature and SLH-DSA-SHA2-128f 17 088 bytes (public keys 32 bytes), equal to the SPHINCS+ figures above; its timings are not comparable and are not reported as results. `cryptography` 51.0.1 provides ML-DSA through OpenSSL 4.1.1; it offers no SLH-DSA. `liboqs-python` was not installed (it downloads and builds liboqs from source at first use, which needs network access beyond PyPI). A first full run on the same host under much higher load (load average 36 to 65) is kept in `experiments/09/raw/run1_high_load/`; sizes are identical, and its timings are higher and noisier. Timings are single-thread CPU time on a server-class core, not constrained-robot hardware; the constant-time or side-channel properties of the libraries were not examined.

**E2: signed Scorecard size and what pg 0.4.2 accepts.** The unsigned card is 12 060 bytes. ES256 and PS256 cards were produced with `pg sign` and verified with `pg verify` (exit 0). For the other schemes the same envelope (`alg`, `key_id`, base64url `value`, `verify_url`) was built by the script on the unsigned card, so overhead includes small differences from pg's own recomputed `scoring` block (compare ES256 +224 B from pg with Ed25519 +230 B from the script).

| Scheme | signed file bytes | overhead vs unsigned | `pg verify` |
|---|---|---|---|
| ES256 (ECDSA P-256) via `pg sign` | 12 284 | +224 | valid (exit 0) |
| PS256 (RSA-3072) via `pg sign` | 12 711 | +651 | valid (exit 0) |
| Ed25519 | 12 290 | +230 | rejected: alg not one of ES256, PS256, RS256 |
| ML-DSA-44 | 15 435 | +3 375 | rejected (same reason) |
| ML-DSA-65 | 16 620 | +4 560 | rejected |
| ML-DSA-87 | 18 378 | +6 318 | rejected |
| Falcon-512 | 13 082 | +1 022 | rejected |
| SPHINCS+-SHA2-128s | 22 715 | +10 655 | rejected |
| SPHINCS+-SHA2-128f | 35 024 | +22 964 | rejected |

A card with an additional top-level `countersignature` member is rejected (`Additional properties are not allowed`). Both are schema-level behaviours of this alpha release, not statements about the quality of the design: they show that migration needs a verifier change, not only a new signer.

**E3: effect on a transparency-log inclusion proof.** Real RFC 6962-style trees (SHA-256, 0x00/0x01 domain separation) of N = 1, 10, 10^2, 10^3, 10^4, 10^5 and 10^6 leaves were built; proofs were cross-checked against pg's reference implementation for N up to 1000 and verified with `pg log verify-inclusion` for every N (mid and last leaf, 3 repetitions, exit 0 every time for ES256 and PS256 signed heads; a zeroed path element was rejected, exit 1).

| N | path hashes | proof bytes (binary) | proof JSON bytes | Merkle recompute CPU (us) |
|---|---|---|---|---|
| 1 | 0 | 0 | 63 | 0.6 |
| 10 | 4 | 128 | 354 | 4.0 |
| 10^3 | 10 | 320 | 790 | 9.0 |
| 10^6 | 20 | 640 | 1 516 | 12.1 |

The proof depends only on N (it is a list of SHA-256 hashes) and not on the signature scheme. The signed tree head (STH) does. Proof-plus-STH JSON bundle (STH of the same format, signature base64url, mid leaf):

| Scheme | signature B | STH JSON B | bundle B, N = 1 | N = 10^3 | N = 10^6 |
|---|---|---|---|---|---|
| ES256 (raw r\|\|s) | 64 | 407 | 464 | 1 194 | 1 923 |
| PS256 (RSA-3072) | 384 | 833 | 890 | 1 620 | 2 349 |
| Ed25519 | 64 | 409 | 466 | 1 196 | 1 925 |
| ML-DSA-44 | 2 420 | 3 552 | 3 609 | 4 339 | 5 068 |
| ML-DSA-65 | 3 309 | 4 737 | 4 794 | 5 524 | 6 253 |
| ML-DSA-87 | 4 627 | 6 495 | 6 552 | 7 282 | 8 011 |
| Falcon-512 | 652 | 1 196 | 1 258 | 1 985 | 2 712 |
| SPHINCS+-SHA2-128s | 7 856 | 10 809 | 10 866 | 11 596 | 12 325 |
| SPHINCS+-SHA2-128f | 17 088 | 23 118 | 23 175 | 23 905 | 24 634 |

At a million leaves the proof is 640 bytes of hashes while the head signature is 3.3 kB (ML-DSA-65) or 17.1 kB (SPHINCS+-SHA2-128f), so the signature, not the Merkle path, dominates the bundle. Only the ES256 and PS256 heads could be verified by pg 0.4.2 (`pg log` accepts these two algorithms only); the other signatures were created but not verified through pg. CLI verification took 0.2 to 0.3 s per process, dominated by interpreter start-up (`experiments/09/raw/tables.md`).

**E4: re-signing / migration procedure.** Procedure tested: (1) sign the card with ES256 via `pg sign`; (2) verify it with `pg verify`; (3) create a detached countersignature document binding SHA-256 of the RFC 8785 canonical JSON of the old signed card (old signature included) and signed with ML-DSA-65 (second run: SPHINCS+-SHA2-128f); (4) verify both: old with pg, new with the script (pg cannot verify these algorithms). Results (old-signature check by `pg verify`, new check by the script). The E4 run signed the card afresh, giving a 12 285-byte signed card against 12 284 bytes in E2; the one-byte difference is the ECDSA DER signature length varying between signings (raw/e2_card_sizes.json and raw/e4_migration.json), not a different card:

| Case | old (pg) | new check |
|---|---|---|
| A intact card + ML-DSA-65 countersignature | valid | valid |
| A2 intact card + SPHINCS+-128f countersignature | valid | valid |
| B card edited after signing | rejected (exit 1) | rejected (subject hash mismatch) |
| C countersignature checked with an unrelated ML-DSA key | valid | rejected |
| D countersignature subject hash edited | valid | rejected |
| E countersignature metadata edited | valid | rejected |
| F1 forged card (non-scored field edited), re-signed with the "compromised" old key, genuine countersignature replayed | **valid** | rejected (subject hash mismatch) |
| F2 same forged card plus an attacker-made countersignature (own ML-DSA key, correct subject hash) | **valid** | rejected (signature invalid) |

Cases F1 and F2 simulate loss of the old private key by an attacker who holds it (not a quantum attack): pg accepts the forgery on the old key alone, which is the "forge the past" exposure of Section 2; the countersignature stops the forgery only to the extent that the genuine new key is uncompromised and the verifier requires it. It carries no time evidence, so it does not by itself show the countersignature predates a compromise. Cost: countersigning 50 copies of the card took 0.030 s of CPU total with ML-DSA-65 (4 675 bytes of JSON each) and 1.285 s with SPHINCS+-SHA2-128f (23 065 bytes each); verifying 50 took 0.019 s and 0.074 s. For the 50 copies this adds about 234 kB (ML-DSA-65) or 1.15 MB (SPHINCS+-128f) to an archive; these figures describe the same card repeated and so say nothing about per-card variation.

**What the results support.** Within this scope: PQ signature material is 1 to 2 orders of magnitude larger than ES256 (and about 120 to 780 times larger for the SPHINCS+ variants tested), ML-DSA signing and verification are fast on a server core, SPHINCS+ signing is slow for the "s" variants (0.7 to 1.2 s here) but its verification takes 0.7 to 2.6 ms, Merkle proofs are scheme-independent, and re-signing by countersignature is mechanically straightforward but requires verifier support that pg 0.4.2 does not have. They do not support any statement about when classical signatures will fail, about constrained devices, or about conformance of the libraries.

## 6. Open issues and validation programme
Open issues: signature size and performance on constrained robots; chain-level migration (Bitcoin's signature scheme is not under a single operator's control); how verifiers discover which algorithm applied at issue time. Remaining validation work, in order: (1) measure on representative constrained hardware and through an HSM/KMS **[VALIDATE]**; (2) run NIST ACVP or known-answer tests against the libraries before any production use **[VALIDATE]**; (3) combine the countersignature procedure with an RFC 3161 time-stamp or an anchored log head and test the "signature existed before the break" argument end to end; (4) evaluate hybrid (dual) signature encodings in the Scorecard schema; (5) test FIPS 205-conformant SLH-DSA implementations in C for timing; (6) repeat timings on an unshared host with more repetitions.

## 7. Threats to validity
- **Scope:** local, single-host, software-only; no quantum computer, no hardware, no timestamping or blockchain. Nothing here estimates attack timelines.
- **Libraries:** SPHINCS+ via PQClean round-3.1 is not FIPS 205 SLH-DSA; Falcon-512 is not a FIPS standard as far as the sources checked on 12 December 2026 show (Section 3); `cryptography`'s ML-DSA was used as shipped, not conformance-tested. Random-looking sizes (Falcon, ECDSA DER) vary by a few bytes.
- **Timing:** shared VM; CPU time reported, 5 repetitions, ranges shown; cache/SMT contention and frequency effects uncontrolled; one core type; first run under heavier load kept for transparency. SPHINCS+ "s" variants used few operations per repetition (1 to 2) because of their cost.
- **Envelope construction:** non-ES256/PS256 signed cards were built by a script using pg's envelope layout, not by pg, so +/- a few bytes of scoring-block differences are possible (see E2).
- **Migration test:** detached countersignature format is invented for the experiment; test cases are those written by the author; forgery cases model key compromise, not a quantum attacker, and test no timestamping.
- **Single base object:** one Scorecard (12 kB); real archives may differ.
- **Literature:** statements about Grover and AES rely on general knowledge and are labelled **[VALIDATE]** where not cited.

## 8. Data and code availability
Repository: https://github.com/anandprivate06/vexlari-research-papers, folder `experiments/09/` (scripts, raw JSON and stdout, `results.md`, `SHA256SUMS`, `requirements-freeze.txt` with pinned versions). Raw artefacts and traces are not stored in git: they are in the release asset `evidence-traces-2026-12-12.tar.gz` (tag `evidence-traces-2026-12-12`, extract at the repository root) of https://github.com/anandprivate06/vexlari-research-papers. Experiment virtual environments and scratch directories are not stored; recreate the environment from `requirements-freeze.txt`. Harness: VEXLARI Proving Ground 0.4.2, repository commit `55f11016e9aff6f36aef079158f059c5bc20f76d`. Base Scorecard sha256 `dd8f5188e952459763f2e6daf81d24f265d3f6f98f352988b788d0d2da61b196`. Re-running needs PyPI access for the pinned packages (cryptography 51.0.1, pqcrypto 0.3.4, SLH-DSA 0.2.5, vexlari-proving-ground 0.4.2) and no other network use.

## Declarations

- **Author and affiliation.** Anand Mishra, HECOD Blockchain Inc. There are no other authors. The AI assistant named below is a tool and is not listed as an author.
- **Competing interests.** The author develops and owns VEXLARI Proving Ground, the system analysed in this paper, and is affiliated with HECOD Blockchain Inc. No external funding was received.
- **AI assistance.** Claude (Anthropic) was used to draft and revise the text, to write the analysis and experiment scripts and to run them, and to look up and check references. The author is responsible for the content and has reviewed it. Experiment outputs, scripts and commands are in the repository named under Data and code availability.
- **Ethics.** No human participants, personal data or real robots were involved. All experiments were run in simulation or on synthetic data on one cloud VM.
- **Licence.** Text: CC BY 4.0. Code: Apache-2.0. See `LICENSE-NOTICE.md`.

## References
Each entry was checked on 12 December 2026 against the source indicated.
- Shor, P. W. (1994). Algorithms for quantum computation: discrete logarithms and factoring. Proceedings 35th Annual Symposium on Foundations of Computer Science (FOCS), pp. 124-134. doi:10.1109/SFCS.1994.365700. (The journal version is Shor, SIAM J. Computing 26(5), 1484-1509, 1997, doi:10.1137/S0097539795293172, titled "Polynomial-time algorithms for prime factorization and discrete logarithms on a quantum computer".)
- Grover, L. K. (1996). A fast quantum mechanical algorithm for database search. Proceedings of the 28th Annual ACM Symposium on Theory of Computing (STOC '96), pp. 212-219. doi:10.1145/237814.237866
- NIST (2024). FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard. 13 August 2024. doi:10.6028/NIST.FIPS.203; https://csrc.nist.gov/pubs/fips/203/final (NIST's page carries a note dated 17 November 2025 that an issue in the standard will be corrected in a later revision; check the current text before implementing)
- NIST (2024). FIPS 204, Module-Lattice-Based Digital Signature Standard. 13 August 2024. doi:10.6028/NIST.FIPS.204; https://csrc.nist.gov/pubs/fips/204/final
- NIST (2024). FIPS 205, Stateless Hash-Based Digital Signature Standard. 13 August 2024. doi:10.6028/NIST.FIPS.205; https://csrc.nist.gov/pubs/fips/205/final
- Gondrom, T., Brandner, R., Pordesch, U. (2007). Evidence Record Syntax (ERS). RFC 4998, August 2007. https://www.rfc-editor.org/rfc/rfc4998
- Adams, C., Cain, P., Pinkas, D., Zuccherato, R. (2001). Internet X.509 Public Key Infrastructure Time-Stamp Protocol (TSP). RFC 3161, August 2001 (updated by RFC 5816). https://www.rfc-editor.org/rfc/rfc3161
- McGrew, D., Curcio, M., Fluhrer, S. (2019). Leighton-Micali Hash-Based Signatures. RFC 8554, April 2019. https://www.rfc-editor.org/rfc/rfc8554
- Huelsing, A., Butin, D., Gazdag, S., Rijneveld, J., Mohaisen, A. (2018). XMSS: eXtended Merkle Signature Scheme. RFC 8391, May 2018. https://www.rfc-editor.org/rfc/rfc8391
- Cooper, D., Apon, D., Dang, Q., Davidson, M., Dworkin, M., Miller, C. (2020). Recommendation for Stateful Hash-Based Signature Schemes. NIST SP 800-208, October 2020. https://csrc.nist.gov/pubs/sp/800/208/final
- Laurie, B., Messeri, E., Stradling, R. (2021). Certificate Transparency Version 2.0. RFC 9162 (Experimental; obsoletes RFC 6962), the log format exercised in E3 (related only; no compliance claim). https://www.rfc-editor.org/rfc/rfc9162
