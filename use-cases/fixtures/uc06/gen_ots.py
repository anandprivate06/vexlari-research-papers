# gen_ots.py: build the T6-22 (pending) and T6-23 (forged low-difficulty header) fixtures.
# Needs the pg [anchor] extra (opentimestamps). T6-22 (pending proof) needs NO repo checkout;
# T6-23/T6-27 additionally need a checkout of the upstream repo (static
# tests/fixtures/trust/hello-world.txt(.ots) and block-358391.hex). Helpers mirror
# tests/test_trust_anchor.py (_pending, _forged_easy_header); not executed by the author.
# Usage: /path/to/venv/bin/python -I gen_ots.py --pending-only <out-dir>          (T6-22 only)
#        /path/to/venv/bin/python -I gen_ots.py <repo-checkout-dir> <out-dir>     (T6-22, T6-23, T6-27)
import hashlib, struct, sys
from pathlib import Path
from opentimestamps.core.notary import PendingAttestation
from opentimestamps.core.op import OpSHA256
from opentimestamps.core.serialize import BytesSerializationContext
from opentimestamps.core.timestamp import DetachedTimestampFile, Timestamp
from provingground.trust.anchor import parse_ots

if len(sys.argv) == 3 and sys.argv[1] == "--pending-only":
    pending_only, repo, out = True, None, Path(sys.argv[2])
elif len(sys.argv) == 3:
    pending_only, repo, out = False, Path(sys.argv[1]), Path(sys.argv[2])
else:
    raise SystemExit(__doc__ or "usage: gen_ots.py (--pending-only <out-dir> | <repo-checkout-dir> <out-dir>)")
out.mkdir(parents=True, exist_ok=True)

# T6-22: pending-only proof over the digest SHA-256("sth root")
digest = hashlib.sha256(b"sth root").digest()
ts = Timestamp(digest); ts.attestations.add(PendingAttestation("https://calendar.example"))
ctx = BytesSerializationContext(); DetachedTimestampFile(OpSHA256(), ts).serialize(ctx)
(out / "pending.ots").write_bytes(bytes(ctx.getbytes())); (out / "pending.digest").write_text(digest.hex() + "\n")

if pending_only:
    print("wrote pending.ots and pending.digest to", out)
    raise SystemExit(0)
fx = repo / "tests" / "fixtures" / "trust"

# T6-23: real proof (Bitcoin block 358391) + forged header with attacker-chosen easy nBits
proof = (fx / "hello-world.txt.ots").read_bytes()
real_digest = hashlib.sha256((fx / "hello-world.txt").read_bytes()).digest()
commitment = next(a for a in parse_ots(proof, real_digest) if a.kind == "bitcoin").commitment
for nonce in range(10**6):
    h = (struct.pack("<I", 1) + bytes(32) + commitment + struct.pack("<III", 1700000000, 0x207FFFFF, nonce))
    if int.from_bytes(hashlib.sha256(hashlib.sha256(h).digest()).digest(), "little") <= (0x7FFFFF << (8 * (0x20 - 3))):
        break
else:
    raise SystemExit("no nonce found")
(out / "forged-header.hex").write_text(h.hex() + "\n")
(out / "hello-world.txt.ots").write_bytes(proof); (out / "hello-world.digest").write_text(real_digest.hex() + "\n")
(out / "block-358391.hex").write_text((fx / "block-358391.hex").read_text())
print("wrote pending.ots, forged-header.hex, hello-world.txt.ots (+ .digest files, block-358391.hex) to", out)
