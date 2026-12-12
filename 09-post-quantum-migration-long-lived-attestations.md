# Post-Quantum Readiness for Long-Lived Attestations and Anchored Evidence

**Status:** Draft technology paper. It reasons about cryptographic risk; it does not claim any particular quantum timeline.

## Abstract
Scorecards, transparency logs and blockchain anchors are meant to remain verifiable for years. Signatures based on RSA and elliptic curves would be breakable by a sufficiently large quantum computer running Shor's algorithm (1994). Because evidence outlives keys, designers should plan for algorithm agility now. We separate which components are exposed, which are not, and give a migration checklist.

## 1. What is exposed
- **Public-key signatures (RSA, ECDSA, Ed25519):** vulnerable to Shor-type attacks. Affects signed scorecards, release signing, certificate chains, and blockchain transaction signatures.
- **Hash functions (SHA-256) and hash chains/Merkle trees:** only affected by Grover-style generic speed-ups (roughly halving effective security bits), so SHA-256 retains a margin. Hash-chained traces and Merkle logs are comparatively robust.
- **Symmetric encryption (AES-256):** adequate with 256-bit keys.

## 2. The "forge the past" problem
For attestations, the risk is not only future confidentiality but *retroactive forgery*: if a key is later recoverable, an attacker might sign a fabricated historical scorecard. Defences: timestamp anchoring (a trustworthy anchor shows the legitimate signature existed before the break), hash-based commitments, and re-signing/renewal of archives with new algorithms (cf. long-term archive timestamp renewal practice).

## 3. Standards
NIST finalised the first post-quantum standards in 2024: FIPS 203 (ML-KEM, key encapsulation), FIPS 204 (ML-DSA, lattice signatures) and FIPS 205 (SLH-DSA, stateless hash-based signatures). SLH-DSA's security rests only on hash functions, attractive for evidence systems despite larger signatures.

## 4. Migration checklist
1. Inventory every place a signature or public-key exchange is used.
2. Record the algorithm identifier in every signed object (algorithm agility).
3. Support dual/hybrid signatures (classical + PQ) during transition.
4. Anchor log heads so older signatures retain timestamp evidence.
5. Plan key rotation and archive re-signing schedules.
6. Watch dependencies: HSM/KMS support, signing-service libraries, blockchain wallet schemes.
7. Be honest in documentation: a quantum backend stub or "quantum-ready" label is not itself a security property.

## 5. Open issues
Signature size and performance on constrained robots; chain-level migration (Bitcoin's signature scheme is not under a single operator's control); how verifiers discover which algorithm applied at issue time.

## References
- Shor, P. W. (1994). Algorithms for quantum computation: discrete logarithms and factoring. FOCS.
- NIST (2024). FIPS 203, FIPS 204, FIPS 205: Post-quantum cryptography standards.
- Grover, L. K. (1996). A fast quantum mechanical algorithm for database search. STOC.
