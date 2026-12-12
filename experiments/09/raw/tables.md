## E2 signed card size (unsigned card = 12060 bytes)

| Scheme | signed file bytes | overhead vs unsigned | pg 0.4.2 `verify` |
|---|---|---|---|
| ES256 (ECDSA P-256) via pg sign | 12284 | +224 | rc 0: valid |
| PS256 (RSA-3072) via pg sign | 12711 | +651 | rc 0: valid |
| Ed25519 (envelope built by script) | 12290 | +230 | rc 1: invalid Scorecard: 'Ed25519' is not one of ['ES256', 'PS256', 'RS256'] |
| ML-DSA-44 (envelope built by script) | 15435 | +3375 | rc 1: invalid Scorecard: 'ML-DSA-44' is not one of ['ES256', 'PS256', 'RS256'] |
| ML-DSA-65 (envelope built by script) | 16620 | +4560 | rc 1: invalid Scorecard: 'ML-DSA-65' is not one of ['ES256', 'PS256', 'RS256'] |
| ML-DSA-87 (envelope built by script) | 18378 | +6318 | rc 1: invalid Scorecard: 'ML-DSA-87' is not one of ['ES256', 'PS256', 'RS256'] |
| Falcon-512 (envelope built by script) | 13082 | +1022 | rc 1: invalid Scorecard: 'Falcon-512' is not one of ['ES256', 'PS256', 'RS256'] |
| SPHINCS+-SHA2-128s-simple (envelope built by script) | 22715 | +10655 | rc 1: invalid Scorecard: 'SPHINCS+-SHA2-128s-simple' is not one of ['ES256', 'PS256', 'RS256'] |
| SPHINCS+-SHA2-128f-simple (envelope built by script) | 35024 | +22964 | rc 1: invalid Scorecard: 'SPHINCS+-SHA2-128f-simple' is not one of ['ES256', 'PS256', 'RS256'] |

Extra top-level member (second signature slot): rc 1: error: invalid Scorecard: Additional properties are not allowed ('countersignature' was unexpected)

## E3 inclusion proof and signed-tree-head size

| N | leaf | path hashes | proof bytes (binary) | proof JSON bytes | merkle recompute CPU us med [min-max] |
|---|---|---|---|---|---|
| 1 | mid | 0 | 0 | 63 | 0.6 [0.6-0.7] |
| 10 | mid | 4 | 128 | 354 | 4.0 [3.8-4.2] |
| 100 | mid | 7 | 224 | 572 | 7.1 [6.1-7.2] |
| 1000 | mid | 10 | 320 | 790 | 9.0 [8.0-9.2] |
| 10000 | mid | 14 | 448 | 1080 | 7.6 [7.3-7.7] |
| 100000 | mid | 17 | 544 | 1298 | 8.2 [8.2-8.5] |
| 1000000 | mid | 20 | 640 | 1516 | 12.1 [10.6-15.9] |

STH JSON bytes and (STH+proof) bundle JSON bytes, leaf = mid:

| Scheme | sig bytes | STH JSON bytes (N=1000000) | bundle bytes N=1 | N=1000 | N=1000000 |
|---|---|---|---|---|---|
| ES256 | 64 | 407 | 464 | 1194 | 1923 |
| PS256 (RSA-3072) | 384 | 833 | 890 | 1620 | 2349 |
| Ed25519 | 64 | 409 | 466 | 1196 | 1925 |
| ML-DSA-44 | 2420 | 3552 | 3609 | 4339 | 5068 |
| ML-DSA-65 | 3309 | 4737 | 4794 | 5524 | 6253 |
| ML-DSA-87 | 4627 | 6495 | 6552 | 7282 | 8011 |
| Falcon-512 | 652 | 1196 | 1258 | 1985 | 2712 |
| SPHINCS+-SHA2-128s | 7856 | 10809 | 10866 | 11596 | 12325 |
| SPHINCS+-SHA2-128f | 17088 | 23118 | 23175 | 23905 | 24634 |

`pg log verify-inclusion` (process wall/CPU, 3 reps, includes interpreter start-up):

| N | leaf | alg | exit codes | wall s med [min-max] | CPU s med [min-max] |
|---|---|---|---|---|---|
| 1 | last | ES256 | [0, 0, 0] | 0.47 [0.46-0.69] | 0.35 [0.33-0.36] |
| 1 | last | PS256 | [0, 0, 0] | 0.59 [0.50-0.72] | 0.35 [0.34-0.35] |
| 1 | mid | ES256 | [0, 0, 0] | 0.45 [0.44-0.52] | 0.33 [0.33-0.36] |
| 1 | mid | PS256 | [0, 0, 0] | 0.43 [0.40-0.62] | 0.35 [0.34-0.36] |
| 1 | tamper-control (N=1: wrong leaf hash) | ES256 | [1] | - | - |
| 10 | last | ES256 | [0, 0, 0] | 0.56 [0.39-0.61] | 0.34 [0.33-0.36] |
| 10 | last | PS256 | [0, 0, 0] | 0.35 [0.35-0.38] | 0.31 [0.31-0.32] |
| 10 | mid | ES256 | [0, 0, 0] | 0.83 [0.42-0.90] | 0.36 [0.33-0.40] |
| 10 | mid | PS256 | [0, 0, 0] | 0.59 [0.45-0.63] | 0.35 [0.32-0.35] |
| 10 | tamper-control (path[0] zeroed) | ES256 | [1] | - | - |
| 100 | last | ES256 | [0, 0, 0] | 0.65 [0.55-0.78] | 0.38 [0.37-0.40] |
| 100 | last | PS256 | [0, 0, 0] | 0.35 [0.33-0.70] | 0.32 [0.31-0.38] |
| 100 | mid | ES256 | [0, 0, 0] | 0.38 [0.36-0.43] | 0.33 [0.33-0.33] |
| 100 | mid | PS256 | [0, 0, 0] | 0.43 [0.37-0.48] | 0.34 [0.32-0.35] |
| 100 | tamper-control (path[0] zeroed) | ES256 | [1] | - | - |
| 1000 | last | ES256 | [0, 0, 0] | 0.38 [0.28-0.39] | 0.33 [0.27-0.35] |
| 1000 | last | PS256 | [0, 0, 0] | 0.39 [0.28-0.48] | 0.34 [0.28-0.34] |
| 1000 | mid | ES256 | [0, 0, 0] | 0.35 [0.33-0.35] | 0.33 [0.31-0.35] |
| 1000 | mid | PS256 | [0, 0, 0] | 0.25 [0.24-0.33] | 0.25 [0.24-0.29] |
| 1000 | tamper-control (path[0] zeroed) | ES256 | [1] | - | - |
| 10000 | last | ES256 | [0, 0, 0] | 0.22 [0.22-0.22] | 0.22 [0.22-0.22] |
| 10000 | last | PS256 | [0, 0, 0] | 0.22 [0.21-0.23] | 0.22 [0.21-0.23] |
| 10000 | mid | ES256 | [0, 0, 0] | 0.21 [0.21-0.23] | 0.21 [0.21-0.23] |
| 10000 | mid | PS256 | [0, 0, 0] | 0.23 [0.22-0.26] | 0.22 [0.22-0.25] |
| 10000 | tamper-control (path[0] zeroed) | ES256 | [1] | - | - |
| 100000 | last | ES256 | [0, 0, 0] | 0.28 [0.24-0.34] | 0.28 [0.24-0.32] |
| 100000 | last | PS256 | [0, 0, 0] | 0.28 [0.25-0.29] | 0.28 [0.25-0.29] |
| 100000 | mid | ES256 | [0, 0, 0] | 0.30 [0.29-0.31] | 0.28 [0.28-0.30] |
| 100000 | mid | PS256 | [0, 0, 0] | 0.31 [0.27-0.32] | 0.31 [0.26-0.31] |
| 100000 | tamper-control (path[0] zeroed) | ES256 | [1] | - | - |
| 1000000 | last | ES256 | [0, 0, 0] | 0.29 [0.23-0.29] | 0.28 [0.23-0.28] |
| 1000000 | last | PS256 | [0, 0, 0] | 0.29 [0.26-0.31] | 0.26 [0.25-0.29] |
| 1000000 | mid | ES256 | [0, 0, 0] | 0.23 [0.22-0.30] | 0.23 [0.22-0.28] |
| 1000000 | mid | PS256 | [0, 0, 0] | 0.24 [0.23-0.29] | 0.23 [0.23-0.27] |
| 1000000 | tamper-control (path[0] zeroed) | ES256 | [1] | - | - |

## E4 migration test matrix

| Case | old (pg verify) rc | new check | reason | as expected |
|---|---|---|---|---|
| A intact card + ML-DSA-65 countersig | 0 | True | ok | True |
| A2 intact card + SPHINCS+-128f countersig | 0 | True | ok | True |
| B card tampered after signing (result edited) | 1 | False | subject hash mismatch | True |
| C countersig verified with an unrelated ML-DSA key | 0 | False | signature invalid | True |
| D countersig subject hash edited | 0 | False | subject hash mismatch | True |
| E countersig metadata edited (created) | 0 | False | signature invalid | True |
| F1 forged card re-signed with the (compromised) OLD key, legit countersig replayed | 0 | False | subject hash mismatch | True |
| F2 forged card + attacker-made countersig (own ML-DSA key, correct subject hash) | 0 | False | signature invalid | True |

Sizes: {'signed_card_bytes': 12285, 'countersig_mldsa65_json_bytes': 4675, 'countersig_sphincs128f_json_bytes': 23065, 'mldsa65_pubkey_bytes': 1952, 'sphincs128f_pubkey_bytes': 32}

Bulk (50 countersignatures of the same card, one process; CPU seconds total):

| Scheme | sign CPU s | verify CPU s | all verified | countersig JSON bytes |
|---|---|---|---|---|
| ML-DSA-65 | 0.030 | 0.019 | True | 4675 |
| SPHINCS+-SHA2-128f | 1.285 | 0.074 | True | 23065 |
