# fixtures/uc06

- `unsigned/*.json`: the seven unsigned log/STH/proof JSON files for UC-06 T6-19..21, T6-25, T6-26 (hashes asserted against `hashlib` values in UC-06 §8a).
- `sign_sth.py`, `make_fixtures.sh`: create a throwaway P-256 key and `log-pub.pem`, then sign the four STHs (RFC 8785 canonical JSON, ES256, raw r||s base64url). Run with the venv interpreter that has `vexlari-proving-ground[verify]`.
- `gen_ots.py`: `--pending-only <out>` builds T6-22's pending proof (no repo checkout); `<repo-checkout> <out>` also builds T6-23/T6-27's forged-header and real-header fixtures (needs the `[anchor]` extra).
- `LEAF0.txt`: L0 hex for `--leaf-hash`.

Status: `bash -n` and `ast`/`py_compile` clean. An independent round-3/4 reviewer recomputed the Merkle values with `hashlib`, and read `sign_sth.py` against `verify_sth`/`verify_scorecard` and the T6-22/23/27 expectations against `tests/test_trust_anchor.py`, but **no script was executed** (`cryptography` and `opentimestamps` were not installed there). Every expected `pg` outcome is source-derived, not observed.
