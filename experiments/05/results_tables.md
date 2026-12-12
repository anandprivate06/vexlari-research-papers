## Proof anatomy (public example proof, opentimestamps-client examples/hello-world.txt.ots)
- proof file: 688 bytes; file-hash op OpSHA256(); 38 chained operations (single path, depth 38); attestations: ['BitcoinBlockHeaderAttestation(358391)']
- block header: 80 bytes; trusted block hash: 32 bytes; digest anchored: 32 bytes

## Verification matrix via `pg anchor verify` (3 repetitions; exit codes identical across reps: True)

| case | exit | status line / error | wall s median (min-max) |
|---|---|---|---|
| B1 digest only (no header) | 3 | anchor: UNVERIFIED (no block header supplied): the proof claims Bitcoin block height(s) [358391] (from the att | 0.32 (0.23-0.38) |
| B2 real header + trusted block hash | 0 | anchor: VERIFIED: digest 03ba204e50d126e4674c005e04d82e84c21366780af1f43bd54a37816b6ab340 is committed in the  | 0.32 (0.30-0.37) |
| B3 real header, no trusted block hash | 3 | anchor: UNVERIFIED (header not authenticated: pass the trusted block hash for height 358391 with --expected-bl | 0.32 (0.32-0.33) |
| B4 real header, WRONG trusted hash (1 bit off) | 1 | error: expected block hash 000000000000000003e892881a8cdcdc117c06d444057c98b6f04a9ee75a2318 does not match any | 0.37 (0.30-0.42) |
| B5 wrong digest | 1 | error: proof is for a different digest | 0.35 (0.31-0.36) |
| B6 header with one hex digit changed inside the merkle-root field | 1 | error: block header does not meet its proof-of-work target | 0.39 (0.30-0.40) |
| B7 forged easy-difficulty header (T6-23) | 1 | error: block header difficulty target is outside the Bitcoin mainnet range | 0.34 (0.32-0.43) |
| B8 pending-only proof | 3 | anchor: PENDING: only calendar attestations; not yet in Bitcoin. Upgrade the proof later (ots upgrade) and ver | 0.40 (0.30-0.42) |
| B9 proof truncated to half | 1 | error: malformed OpenTimestamps proof (TruncationError) | 0.33 (0.32-0.37) |
| B10 one bit flipped mid-proof | 1 | error: block header 000000000000000003e892881a8cdcdc117c06d444057c98b6f04a9ee75a2319 does not match any Bitcoi | 0.32 (0.31-0.36) |

## Single-bit-flip fuzz (identical in all 3 reps: True)
- real proof, 5504 flips (every bit): {'AnchorError': 5482, 'verified': 22}; unmodified control: verified
- the 22 flips still reported verified: bytes [603, 685, 686, 687] (proof length 688); all report the same trusted block hash and block time 2015-05-28 15:41:18+00:00; claimed heights seen: [96247, 292855, 342007, 350199, 354295, 357367]...
- pending-only proof, 800 flips: {'AnchorError': 611, 'pending': 189}
- 2000 random wrong digests against the real proof+header+trusted hash: {'AnchorError': 2000}
- in-process verify (success path): median 205 microseconds (141-271) over 9 batches of 200

## Evidence package size vs number of records N (computed from measured quantities)
| N | Merkle inclusion proof JSON bytes (median, exp. 02) | + .ots proof (bytes) | + header+trusted hash | total bytes | on-chain bytes per anchor |
|---|---|---|---|---|---|
| 10 | 326 | 688 | 80+32 | 1126 | 32 |
| 100 | 532 | 688 | 80+32 | 1332 | 32 |
| 1000 | 738 | 688 | 80+32 | 1538 | 32 |
| 10000 | 1012 | 688 | 80+32 | 1812 | 32 |
| 100000 | 1218 | 688 | 80+32 | 2018 | 32 |
