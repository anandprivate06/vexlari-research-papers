# fixtures/uc06

- `unsigned/*.json`: the seven unsigned log/STH/proof JSON files for UC-06 T6-19..21, T6-25, T6-26 (hashes asserted against `hashlib` values in UC-06 §8a).
- `sign_sth.py`, `make_fixtures.sh`: create a throwaway P-256 key and `log-pub.pem`, then sign the four STHs (RFC 8785 canonical JSON, ES256, raw r||s base64url). Run with the venv interpreter that has `vexlari-proving-ground[verify]`.
- `gen_ots.py`: `--pending-only <out>` builds T6-22's pending proof (no repo checkout); `<repo-checkout> <out>` also builds T6-23/T6-27's forged-header and real-header fixtures (needs the `[anchor]` extra).
- `LEAF0.txt`: L0 hex for `--leaf-hash`.

Status: `make_fixtures.sh`, `sign_sth.py` and `gen_ots.py` were **run on pg 0.4.2** (local venv with the `verify` and `anchor` extras) after being read, and the resulting `pg log`/`pg anchor` outcomes are recorded in UC-06 §8c (T6-19..23, T6-25..27). The Merkle values were also recomputed with `hashlib` by an independent reviewer. Not covered: the hosted-service tests (T6-15..18, T6-24) and docker (T6-12).
