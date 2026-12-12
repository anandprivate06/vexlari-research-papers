#!/usr/bin/env python3
"""Paper-05 documented NETWORK experiment (the only one with network calls).  Run: lab/venv/bin/python -I e5_network.py submit|recheck
Sends ONLY:
  (1) to alice.btc.calendar.opentimestamps.org: POST /digest with a 32-byte SHA-256 digest of 32 fresh random bytes (nothing derived from any user data), and later GET /timestamp/<commitment-hex>;
  (2) to blockstream.info: GET /api/block-height/358391 and GET /api/block/<hash>/header (public Bitcoin chain data).
Every request line, header and body is written to raw/e5_network_log.jsonl.
"""
import hashlib, json, os, secrets, subprocess, sys, time, urllib.request, urllib.error
from opentimestamps.core.timestamp import Timestamp, DetachedTimestampFile
from opentimestamps.core.op import OpSHA256
from opentimestamps.core.serialize import BytesDeserializationContext, BytesSerializationContext
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "raw"); W = os.path.join(HERE, "work", "net"); os.makedirs(W, exist_ok=True)
CAL = "https://alice.btc.calendar.opentimestamps.org"; UA = "research-experiment/1.0"
LOG = open(os.path.join(RAW, "e5_network_log.jsonl"), "a")
PG = os.path.join(HERE, "..", "..", "lab", "venv", "bin", "pg")
def http(method, url, body=None, headers=None):
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": UA, **(headers or {})})
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r: data, code = r.read(), r.status
    except urllib.error.HTTPError as e: data, code = e.read(), e.code
    dt = time.perf_counter() - t
    LOG.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "method": method, "url": url, "sent_body_hex": body.hex() if body else None, "sent_headers": {"User-Agent": UA, **(headers or {})},
                          "status": code, "resp_bytes": len(data), "resp_head": data[:200].decode("latin1"), "seconds": dt}) + "\n"); LOG.flush()
    return code, data, dt
mode = sys.argv[1]
if mode == "submit":
    # explorer lookups
    c, h, _ = http("GET", "https://blockstream.info/api/block-height/358391"); bh = h.decode().strip()
    c2, hdr, _ = http("GET", f"https://blockstream.info/api/block/{bh}/header")
    fx = open(os.path.join(HERE, "work", "ots", "block-358391.hex")).read().strip()
    json.dump({"explorer_block_hash": bh, "explorer_header_equals_fixture": hdr.decode().strip() == fx, "hash_equals_UC06_expected": bh == "000000000000000003e892881a8cdcdc117c06d444057c98b6f04a9ee75a2319"}, open(os.path.join(RAW, "e5_explorer.json"), "w"), indent=1)
    subs = []
    for k in range(3):
        digest = hashlib.sha256(secrets.token_bytes(32)).digest()
        code, data, dt = http("POST", CAL + "/digest", digest, {"Accept": "application/vnd.opentimestamps.v1", "Content-Type": "application/x-www-form-urlencoded"})
        ts = Timestamp.deserialize(BytesDeserializationContext(data), digest)
        atts = [(m.hex(), repr(a)) for m, a in ts.all_attestations()]
        ctx = BytesSerializationContext(); DetachedTimestampFile(OpSHA256(), ts).serialize(ctx); proof = bytes(ctx.getbytes())
        p = os.path.join(W, f"cal{k}.ots"); open(p, "wb").write(proof); open(os.path.join(W, f"cal{k}.digest"), "w").write(digest.hex() + "\n")
        v = subprocess.run([PG, "anchor", "verify", p, "--digest", digest.hex()], env={"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
        # immediate upgrade check
        m, a = next(iter(ts.all_attestations()))
        code2, d2, dt2 = http("GET", CAL + "/timestamp/" + m.hex(), headers={"Accept": "application/vnd.opentimestamps.v1"})
        subs.append({"k": k, "digest": digest.hex(), "post_status": code, "post_seconds": dt, "response_bytes": len(data), "proof_file_bytes": len(proof), "attestations": atts,
                     "pg_rc": v.returncode, "pg_stdout": v.stdout.strip()[:200], "immediate_upgrade_status": code2, "immediate_upgrade_body": d2[:120].decode("latin1"), "commitment": m.hex()})
    json.dump(subs, open(os.path.join(RAW, "e5_calendar_submit.json"), "w"), indent=1)
else:
    res = []
    for k in range(3):
        s = json.load(open(os.path.join(RAW, "e5_calendar_submit.json")))[k]
        code, d, dt = http("GET", CAL + "/timestamp/" + s["commitment"], headers={"Accept": "application/vnd.opentimestamps.v1"})
        res.append({"k": k, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": code, "bytes": len(d), "body_head": d[:120].decode("latin1")})
    json.dump(res, open(os.path.join(RAW, f"e5_calendar_recheck_{int(time.time())}.json"), "w"), indent=1)
