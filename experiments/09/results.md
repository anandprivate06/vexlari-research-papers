# Experiments for paper 09 (post-quantum readiness of long-lived attestations)

Run date: 2026-12-12. Machine: Azure VM, 8 vCPU AMD EPYC 9V45 (2 threads/core), 31 GB RAM, Linux 7.0.0-1020-azure, Python 3.12.3. The host is shared and was loaded (see `loadavg_*` fields in each raw JSON; E1 rerun load average 7 to 12; E2 to E4 about 13 to 21 at start). Timings are CPU time of the measuring process unless stated; wall time is kept in the raw JSON.
Packages (own venv `experiments/09/venv`, not committed; pins in `requirements-freeze.txt`): cryptography 51.0.1 (OpenSSL 4.1.1), pqcrypto 0.3.4, SLH-DSA 0.2.5, vexlari-proving-ground 0.4.2 (library only for RFC 8785 canonicalisation and log code). CLI used: `/home/azureuser/research-papers/lab/venv/bin/pg` 0.4.2 (shared venv, executed only). Harness repo commit: 55f11016e9aff6f36aef079158f059c5bc20f76d. Base card: `scratch/sc.json` (copy of `lab/smoke/uc06b/sc.json`), sha256 dd8f5188e952459763f2e6daf81d24f265d3f6f98f352988b788d0d2da61b196.
liboqs-python: downloaded wheel only; not installed or used (it builds liboqs from source at first use, needing network beyond PyPI). `pqcrypto` 1.0.0 contains no signature modules; 0.3.4 was used (PQClean, SPHINCS+ round-3.1, Falcon, ML-DSA).

## Commands (all from `experiments/09/scratch`, prefix `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300`)
```
../scripts/run_e1.sh                                   # three groups: python -I e1_primitives.py sc.json ../raw/e1_primitives_g{1,2,3}.json "<scheme names>"
python -I ../scripts/stats.py "../raw/e1_primitives_g*.json" ../raw/e1_table.md
python -I ../scripts/e2_card_sizes.py sc.json ./e2work ../raw/e2_card_sizes.json
python -I ../scripts/e3_log_bundle.py ./e3work_<N> ../raw/e3_log_bundle_N<N>.json <N list>     # lists: 1,10,100 | 1000,10000 | 100000 | 1000000
python -I ../scripts/e4_migration.py sc.json ./e4work ../raw/e4_migration.json
python -I ../scripts/e5_slhdsa_size_check.py ../raw/e5_slhdsa.json sha2_128f,sha2_128s
python -I ../scripts/tables09.py ../raw ../raw/tables.md
```
Python is `experiments/09/venv/bin/python`. `raw/run1_high_load/` holds the first E1 run (host load average 36 to 65; same sizes, noisier timings); the first-ever attempt (`e1_primitives.firstrun_wallclock_only.json`) used wall-clock timing and was superseded. An earlier E1 attempt exceeded the 300 s limit under load and was split into three groups; E4's first run had a weak case F2 (a verifier that always returned false), which was replaced by an attacker-made countersignature and rerun; only the corrected run is kept.

## Results
E1 table (rerun, CPU ms): `raw/e1_table.md`. E2, E3, E4 tables: `raw/tables.md`. Summary numbers are quoted in the paper, Section 5.
E1 (median CPU ms, sign / verify, message 7 073 B): ECDSA-P256 0.029 / 0.075; Ed25519 0.052 / 0.122; RSA-3072-PSS 0.853 / 0.066; ML-DSA-44 0.156 / 0.059; ML-DSA-65 0.267 / 0.076; ML-DSA-87 0.261 / 0.103; Falcon-512 4.553 / 0.080; SPHINCS+-SHA2-128s 686.3 / 0.665; -128f 31.70 / 1.866; -192s 1163 / 0.775; -256f 85.20 / 2.594. Sizes (pubkey B / signature B): ECDSA 91 / 70-72, RSA-3072 422 / 384, Ed25519 32 / 64, ML-DSA-44 1312 / 2420, -65 1952 / 3309, -87 2592 / 4627, Falcon-512 897 / 651-660, SPHINCS+ 128s 32 / 7856, 128f 32 / 17088, 192s 48 / 16224, 256f 64 / 49856.
E2: signed card 12 284 B (ES256, pg), 12 711 B (PS256, pg); constructed envelopes 12 290 (Ed25519) to 35 024 (SPHINCS+-128f) B; pg 0.4.2 rejects every algorithm other than ES256/PS256/RS256 and an additional `countersignature` member.
E3: proof 0/4/10/20 hashes at N = 1/10/10^3/10^6; STH+proof bundle at 10^6 leaves 1 923 B (ES256) ... 24 634 B (SPHINCS+-128f); `pg log verify-inclusion` exit 0 for all N with ES256 and PS256 heads, exit 1 for tampered path.
E4 signed card 12 285 B vs 12 284 B in E2: E4 signed afresh; ECDSA DER signature length varies by a byte between signings.

E4: 8 cases as expected (`as_expected` true for all, see `raw/e4_migration.json`); old key alone accepts forged card (pg exit 0), countersignature rejects it.
E5: SLH-DSA-SHA2-128s sig 7 856 B, 128f 17 088 B (FIPS 205-based pure-Python package), matching PQClean SPHINCS+ sizes.

## Not run / limits
No quantum computer or attack simulation; no HSM, KMS, embedded or robot hardware; no timestamping service or blockchain; no NIST known-answer/ACVP conformance testing; no ML-KEM; SPHINCS+ in E1 is not FIPS 205 SLH-DSA; non-ES256/PS256 signatures cannot be verified by pg 0.4.2 and were verified by the scripts; shared noisy host.


Artefact location: raw artefacts and traces are not stored in git; they are in the release asset `evidence-traces-2026-12-12.tar.gz` (tag `evidence-traces-2026-12-12`, extract at repository root) of https://github.com/anandprivate06/vexlari-research-papers. Venvs and scratch are not stored; recreate from `requirements-freeze.txt`.
