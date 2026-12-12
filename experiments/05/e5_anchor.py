#!/usr/bin/env python3
"""Paper-05 experiments on OpenTimestamps proofs with pg 0.4.2 `pg anchor verify` (offline; no network).
Usage: lab/venv/bin/python -I e5_anchor.py <rep> > raw/e5_rep<rep>.json
 A  proof anatomy (public example proof from opentimestamps-client, bundled in pg tests): bytes, ops, attestations
 B  verification matrix through the CLI (exit code, status line, wall time)
 C  single-bit-flip fuzz of the .ots bytes (all bits) against the correct digest/header/trusted hash (in-process verify_anchor)
 D  random wrong digests (2000) against the real proof/header/trusted hash
"""
import hashlib, importlib, json, os, random, subprocess, sys, time
from collections import Counter
from provingground.trust.anchor import verify_anchor, parse_ots, AnchorError
rep = int(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(HERE, "work", "ots")
PG = os.path.join(HERE, "..", "..", "lab", "venv", "bin", "pg"); ENV = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin"}
rd = lambda n: open(os.path.join(O, n), "rb").read()
proof = rd("hello-world.txt.ots"); digest_hex = rd("hello-world.digest").decode().strip(); digest = bytes.fromhex(digest_hex)
header_hex = rd("block-358391.hex").decode().strip(); forged_hex = rd("forged-header.hex").decode().strip()
BH = "000000000000000003e892881a8cdcdc117c06d444057c98b6f04a9ee75a2319"   # block hash recorded in UC-06 T6-23/27 (independently confirmed by the Job-5 explorer lookup, see results.md)
out = {"rep": rep}

# A anatomy
ts = importlib.import_module("opentimestamps.core.timestamp"); ser = importlib.import_module("opentimestamps.core.serialize")
ctx = ser.BytesDeserializationContext(proof); dtf = ts.DetachedTimestampFile.deserialize(ctx)
ops = []
def walk(t, depth=0):
    for op, child in sorted(t.ops.items(), key=lambda kv: repr(kv[0])):
        ops.append({"depth": depth, "op": repr(op)[:60]}); walk(child, depth + 1)
    for a in t.attestations: ops.append({"depth": depth, "attestation": repr(a)[:100]})
walk(dtf.timestamp)
out["anatomy"] = {"proof_bytes": len(proof), "file_hash_op": repr(dtf.file_hash_op), "n_ops": sum(1 for x in ops if "op" in x),
                  "attestations": [x["attestation"] for x in ops if "attestation" in x], "max_depth": max(x["depth"] for x in ops), "ops": ops,
                  "pg_attestations": [a.to_dict() if hasattr(a, "to_dict") else repr(a) for a in parse_ots(proof, digest)]}
out["header_bytes"] = len(bytes.fromhex(header_hex)); out["trusted_hash_bytes"] = 32

# B matrix
flip = lambda h: h[:-2] + ("%02x" % (int(h[-2:], 16) ^ 1))
def cli(name, *a):
    t = time.perf_counter(); p = subprocess.run([PG, "anchor", "verify", *a], env=ENV, capture_output=True, text=True, timeout=120)
    return {"case": name, "rc": p.returncode, "wall_s": time.perf_counter() - t, "stdout": p.stdout.strip()[:160], "stderr": p.stderr.strip()[:160]}
tmp = os.path.join(O, "..", "tmp"); os.makedirs(tmp, exist_ok=True)
tr = os.path.join(tmp, "trunc.ots"); open(tr, "wb").write(proof[:len(proof) // 2])
bad = bytearray(proof); bad[len(bad) // 2] ^= 0x01; bp = os.path.join(tmp, "bitflip.ots"); open(bp, "wb").write(bytes(bad))
o = lambda n: os.path.join(O, n)
dig2 = hashlib.sha256(b"not the stamped file").hexdigest()
out["matrix"] = [
 cli("B1 digest only (no header)", o("hello-world.txt.ots"), "--digest", digest_hex),
 cli("B2 real header + trusted block hash", o("hello-world.txt.ots"), "--digest", digest_hex, "--header", header_hex, "--expected-block-hash", BH),
 cli("B3 real header, no trusted block hash", o("hello-world.txt.ots"), "--digest", digest_hex, "--header", header_hex),
 cli("B4 real header, WRONG trusted hash (1 bit off)", o("hello-world.txt.ots"), "--digest", digest_hex, "--header", header_hex, "--expected-block-hash", flip(BH)),
 cli("B5 wrong digest", o("hello-world.txt.ots"), "--digest", dig2, "--header", header_hex, "--expected-block-hash", BH),
 cli("B6 header with one hex digit changed inside the merkle-root field", o("hello-world.txt.ots"), "--digest", digest_hex, "--header", header_hex[:100] + ("0" if header_hex[100] != "0" else "1") + header_hex[101:], "--expected-block-hash", BH),
 cli("B7 forged easy-difficulty header (T6-23)", o("hello-world.txt.ots"), "--digest", digest_hex, "--header", forged_hex, "--expected-block-hash", BH),
 cli("B8 pending-only proof", o("pending.ots"), "--digest", rd("pending.digest").decode().strip()),
 cli("B9 proof truncated to half", tr, "--digest", digest_hex, "--header", header_hex, "--expected-block-hash", BH),
 cli("B10 one bit flipped mid-proof", bp, "--digest", digest_hex, "--header", header_hex, "--expected-block-hash", BH),
]
# C bit flips (in-process)
def classify(p):
    try: r = verify_anchor(p, digest, block_headers=[bytes.fromhex(header_hex)], expected_block_hashes=[BH]); return r.status
    except AnchorError as e: return "AnchorError"
    except Exception as e: return "exc:" + type(e).__name__
c = Counter(); t0 = time.perf_counter(); verified_flips = []
for i in range(len(proof)):
    for b in range(8):
        m = bytearray(proof); m[i] ^= 1 << b; st = classify(bytes(m)); c[st] += 1
        if st == "verified":
            r = verify_anchor(bytes(m), digest, block_headers=[bytes.fromhex(header_hex)], expected_block_hashes=[BH])
            verified_flips.append({"byte": i, "bit": b, "bytes_from_end": len(proof) - i, "claimed_height": r.height, "block_hash_is_trusted_hash": r.block_hash == BH, "block_time": str(r.block_time)})
out["bitflip_real_proof"] = {"trials": len(proof) * 8, "outcomes": dict(c), "seconds": time.perf_counter() - t0, "control_unmodified": classify(proof), "verified_flips": verified_flips}
pp = rd("pending.ots"); pd = bytes.fromhex(rd("pending.digest").decode().strip()); c2 = Counter()
for i in range(len(pp)):
    for b in range(8):
        m = bytearray(pp); m[i] ^= 1 << b
        try: c2[verify_anchor(bytes(m), pd).status] += 1
        except AnchorError: c2["AnchorError"] += 1
        except Exception as e: c2["exc:" + type(e).__name__] += 1
out["bitflip_pending_proof"] = {"trials": len(pp) * 8, "outcomes": dict(c2)}
# D random digests
rng = random.Random(500 + rep); c3 = Counter()
for _ in range(2000):
    d = rng.randbytes(32)
    try: c3[verify_anchor(proof, d, block_headers=[bytes.fromhex(header_hex)], expected_block_hashes=[BH]).status] += 1
    except AnchorError: c3["AnchorError"] += 1
    except Exception as e: c3["exc:" + type(e).__name__] += 1
out["random_wrong_digests"] = {"trials": 2000, "outcomes": dict(c3)}
# timing of in-process verify (success path)
ts_ = []
for _ in range(3):
    t = time.perf_counter()
    for _ in range(200): verify_anchor(proof, digest, block_headers=[bytes.fromhex(header_hex)], expected_block_hashes=[BH])
    ts_.append((time.perf_counter() - t) / 200 * 1e6)
out["inproc_verify_us_3batches"] = ts_
json.dump(out, sys.stdout, indent=1)
