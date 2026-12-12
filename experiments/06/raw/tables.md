## E1 fleet identities (self-signed Scorecards, P-256 key per identity)

| N | keygen CPU ms/key | sign CPU ms med [min-max] (pg self_sign, in-process) | verify CPU ms/call (3 rep-medians) | verified own key | cross-key rejected | tampered rejected | signed card bytes | CLI sample verify wall s med [min-max] (n=30) | CLI sample verify CPU s med [min-max] |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.097 | 0.920 [0.689-17.988] | 0.278 [0.273-0.429] | 10/10 | 10/10 | 10/10 | 12298 | 0.283 [0.215-0.357] | 0.273 [0.214-0.322] |
| 100 | 0.022 | 0.967 [0.607-22.629] | 0.389 [0.295-0.448] | 100/100 | 100/100 | 100/100 | 12298 | 0.210 [0.198-0.297] | 0.209 [0.198-0.268] |
| 1000 | 0.011 | 0.599 [0.555-17.167] | 0.276 [0.274-0.282] | 1000/1000 | 1000/1000 | 1000/1000 | 12298 | 0.215 [0.195-0.246] | 0.214 [0.194-0.237] |

Key-id spoof test (N=1000 run): {'verified_with_claimed_identity_key(robot-0000)': 'rejected: signature does not match', 'verified_with_actual_signer_key(robot-0001)': 'accepted, key_id reported=robot-0000'}

Look-alike key id `vexlari-robot-0`: {'rc': 1, 'out': "error: self-signing key ids may not contain 'vexlari' (or a look-alike of it)"}

CLI sample sign rc: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]; verify rc: [0]

## E2 identity registry log

| N | path hashes min-max | inclusion proof JSON bytes (mid) | all leaves verified in-process | in-process verify CPU us median | CLI inclusion wall s med [min-max] (9 runs) | consistency N->N+1: hashes / JSON bytes / rc | revoke-entry inclusion rc |
|---|---|---|---|---|---|---|---|
| 10 | 2-4 | 354 | 10/10 | 3.6 | 0.26 [0.24-0.29] | 3 / 288 / 0 | 0 |
| 100 | 4-7 | 572 | 100/100 | 7.2 | 0.21 [0.20-0.72] | 4 / 362 / 0 | 0 |
| 1000 | 8-10 | 790 | 1000/1000 | 6.1 | 0.21 [0.21-0.24] | 7 / 580 / 0 | 0 |

Failure matrix (identical outcome at N=10, 100, 1000; shown for N=1000), `pg log verify-inclusion`:

| Case | exit code | message |
|---|---|---|
| tampered path[0] | 1 | error: inclusion proof does not lead to the root hash |
| path truncated | 1 | error: inclusion proof is too short |
| path extended | 1 | error: inclusion proof is too long |
| wrong leaf_index | 1 | error: inclusion proof does not lead to the root hash |
| wrong leaf hash (unregistered robot) | 1 | error: inclusion proof does not lead to the root hash |
| proof tree_size != STH tree_size | 1 | error: proof is for tree size 1001, the STH is for 1000 |
| STH checked with another operator key | 1 | error: STH signature does not verify: signature does not match |
| STH root edited, signature kept | 1 | error: STH signature does not verify: signature does not match |
| STH tree_size edited, signature kept | 1 | error: STH signature does not verify: signature does not match |

Stale head replay (N=1000): {'old_sth_still_verifies_registration_rc': 0, 'out': 'inclusion: OK: leaf d59da8b2e409378ba1bb1cb906010e98d4bdc3244597c95f6fce68764e476211 is entry 500 of', 'note': 'pg checks signature and Merkle path only; it does not know a later revoke entry exists'}

Fork (N=1000): {'fork_sth_verifies_alone_rc': 0, 'same_size_different_root_rc': 1, 'same_size_out': 'error: equal tree sizes with different root hashes', 'honest_consistency_proof_against_fork_rc': 1, 'against_fork_out': 'error: consistency proof does not lead to the second root hash'}

## E3 credentials (test issuer, pg 0.4.2 verifier code, in-process)

| N | credential JWS bytes | issue CPU us (median) | verify+status CPU ms/call (3 rep-medians) | revoked (10%) classified correctly | payload-tamper rejected | wrong-scorecard replay rejected | stale list accepts revoked | status list JWS bytes (none / ~10% revoked) |
|---|---|---|---|---|---|---|---|---|
| 10 | 1478 | 68.8 | 0.666 [0.590-0.944] | 10/10 | 10/10 | 10/10 | 1/1 | 900 / 903 |
| 100 | 1479 | 61.2 | 0.774 [0.764-0.783] | 100/100 | 100/100 | 100/100 | 10/10 | 900 / 920 |
| 1000 | 1480 | 40.1 | 0.870 [0.830-0.881] | 1000/1000 | 200/200 | 1000/1000 | 100/100 | 900 / 1082 |

Status list capacity 131072 bits; random 50% revoked list: 29978 bytes (JWS).

- status_list_past_validUntil: rejected: credential has expired (validUntil has passed)
- status_list_without_validUntil: rejected: status list credential must have validUntil (freshness)
- no_status_list_supplied: {'verify_returned': True, 'status_checked': False}
- default_pinned_keyset: rejected: kid 'did:web:proving.vexlari.tech#exp06-issuer-1' is not a pinned VEXLARI key (0 pinned in this rele
- wrong_issuer_key_same_kid: rejected: signature does not verify against did:web:proving.vexlari.tech#exp06-issuer-1: signature does not ma
- expired_credential: rejected: credential has expired (validUntil has passed)
- cli_default_keyset: {'rc': 1, 'out': "error: kid 'did:web:proving.vexlari.tech#exp06-issuer-1' is not a pinned VEXLARI key (0 pinned in this release)"}

## E4 verification cost against control-loop periods (derived from E1-E3 numbers, N=1000 runs; this VM, one core, CPU time, no robot hardware, no ledger)

| Operation | CPU ms | share of a 1 kHz period (1 ms) | share of a 100 Hz period (10 ms) | share of a 10 Hz period (100 ms) |
|---|---|---|---|---|
| ES256 signature verify of a signed Scorecard (pg verify_scorecard) | 0.2760 | 27.6% | 2.76% | 0.276% |
| Merkle inclusion path verify, N=1000 (pg) | 0.0061 | 0.6% | 0.06% | 0.006% |
| vc+jwt verify + status list check (pg) | 0.8698 | 87.0% | 8.70% | 0.870% |
