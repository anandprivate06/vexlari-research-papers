"""06-E3: credential issue / verify / revoke / tamper / replay with pg 0.4.2 verifier code (vc+jwt, Bitstring Status List).
Usage: python -I e3_credentials.py <workdir> <out.json> <N>
The issuer here is a TEST issuer written for this experiment (own P-256 key, passed to the verifier as an explicit keyset via
the library API, as the upstream tests do). It uses the VEXLARI issuer DID string only because the profile requires it; no VEXLARI key is used or
claimed. The CLI is also run with the default pinned keyset (empty in 0.4.2) to record that nothing verifies there.
These are Scorecard credentials (the only credential type pg 0.4.2 verifies), used here as stand-ins for per-machine attestations."""
import base64, hashlib, json, os, random, statistics as st, sys, time
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from provingground.jcs import canonicalize
from provingground.trust import PinnedKey
from provingground.trust import vc
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
wd, out, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(wd, exist_ok=True)
res = {"N": N, "loadavg_start": loadavg()}
NOW = datetime(2026, 12, 5, tzinfo=timezone.utc); LATER = datetime(2026, 12, 11, tzinfo=timezone.utc)
URL = "https://issuer.invalid/credentials/status/1"   # status list id (never fetched)
key = ec.generate_private_key(ec.SECP256R1()); KID = "exp06-issuer-1"
pem = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
KS = {KID: PinnedKey(KID, "ES256", pem, purposes=frozenset({"scorecard", "credential"}))}
def sign(data):
    r, s = decode_dss_signature(key.sign(data, ec.ECDSA(hashes.SHA256()))); return r.to_bytes(32, "big") + s.to_bytes(32, "big")
def jws(payload, header=None):
    h = header or {"alg": "ES256", "typ": "vc+jwt", "kid": f"{vc.ISSUER_DID}#{KID}"}
    si = f"{b64(json.dumps(h).encode())}.{b64(json.dumps(payload).encode())}"; return f"{si}.{b64(sign(si.encode()))}"
def scorecard(i):
    return {"schema_version": "1.0.0", "scorecard_id": "sc_" + f"{i:026d}", "created_at": "2026-12-01T00:00:00Z",
            "manifest": {"agent_hash": hashlib.sha256(b"robot-%d" % i).hexdigest(), "suite_hash": "b" * 64},
            "suite": {"name": "gridworld-demo", "version": "1.0.0"}, "scoring": {"assessment": "self-assessed", "tier_claim": 1},
            "signature": {"alg": "ES256", "key_id": "x", "value": "AA"}}
def cred(sc, idx):
    return {"@context": ["https://www.w3.org/ns/credentials/v2"], "id": f"urn:uuid:00000000-0000-4000-8000-{idx:012d}", "type": ["VerifiableCredential", "ProvingGroundScorecardCredential"],
            "issuer": vc.ISSUER_DID, "validFrom": "2026-12-01T00:00:00Z",
            "credentialSubject": {"type": "ProvingGroundScorecard", "scorecard": {"id": sc["scorecard_id"], "sha256": vc.scorecard_digest(sc), "canonicalization": "RFC8785", "createdAt": sc["created_at"]},
                                  "agentHash": sc["manifest"]["agent_hash"], "suite": {"name": "gridworld-demo", "version": "1.0.0", "hash": "b" * 64}, "tier": 1, "assessment": "self-assessed"},
            "credentialStatus": {"type": "BitstringStatusListEntry", "statusPurpose": "revocation", "statusListIndex": str(idx), "statusListCredential": URL}}
def status_list(revoked, valid_until="2026-12-10T00:00:00Z", size_bytes=16 * 1024):
    bits = bytearray(size_bytes)
    for i in revoked: bits[i // 8] |= 0x80 >> (i % 8)
    return jws({"@context": ["https://www.w3.org/ns/credentials/v2"], "id": URL, "type": ["VerifiableCredential", "BitstringStatusListCredential"], "issuer": vc.ISSUER_DID,
                "validFrom": "2026-12-01T00:00:00Z", "validUntil": valid_until,
                "credentialSubject": {"id": URL + "#list", "type": "BitstringStatusList", "statusPurpose": "revocation", "encodedList": vc.encode_status_list(bytes(bits))}})
cpu = time.process_time
SC = [scorecard(i) for i in range(N)]
toks, tis = [], []
for i in range(N):
    t = cpu(); toks.append(jws(cred(SC[i], i))); tis.append(cpu() - t)
res["issue_cpu_s_median"] = st.median(tis); res["credential_jws_bytes_median"] = int(st.median(len(t) for t in toks))
rng = random.Random(20261212); revoked = set(rng.sample(range(N), max(1, N // 10)))
sl0 = status_list(set()); sl1 = status_list(revoked)
res["status_list_jws_bytes"] = {"no_revocations": len(sl0), f"{len(revoked)}_revoked_of_{N}": len(sl1), "list_capacity_bits": 16 * 1024 * 8}
big = status_list(set(random.Random(7).sample(range(16 * 1024 * 8), 16 * 1024 * 4))); res["status_list_jws_bytes"]["random_50pct_of_capacity_revoked"] = len(big)
def verify(i, sl_tokens, now=NOW, sc=True, tok=None):
    return vc.verify_credential(tok or toks[i], keyset=KS, scorecard=SC[i] if sc else None, status_list_tokens=sl_tokens, now=now)
# 1. all valid, list with no revocations (3 reps of per-call CPU)
reps = []
for _ in range(3):
    ts, okc = [], 0
    for i in range(N):
        t = cpu(); r = verify(i, [sl0]); ts.append(cpu() - t); okc += r.status_checked
    reps.append(st.median(ts))
res["verify_all_unrevoked"] = {"verified_and_status_checked": okc, "of": N, "per_call_cpu_s_rep_medians": reps}
# 2. after revocation: exactly the revoked set must fail with CredentialRevoked
wrong, kinds = 0, {}
for i in range(N):
    try: verify(i, [sl1]); got = "ok"
    except vc.CredentialRevoked: got = "revoked"
    except vc.CredentialError as e: got = "error:" + str(e)[:60]
    kinds[got] = kinds.get(got, 0) + 1; wrong += (got == "revoked") != (i in revoked)
res["after_revocation"] = {"revoked_count": len(revoked), "outcomes": kinds, "misclassified": wrong}
# 3. tamper: edit tier in the payload, keep signature
fails = {"CredentialError": 0, "accepted": 0}
for i in range(min(N, 200)):
    h, p, s = toks[i].split("."); pl = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))); pl["credentialSubject"]["tier"] = 3
    t2 = f"{h}.{b64(json.dumps(pl).encode())}.{s}"
    try: verify(i, [sl0], tok=t2); fails["accepted"] += 1
    except vc.CredentialError: fails["CredentialError"] += 1
res["tamper_payload_tier"] = dict(fails, sample=min(N, 200))
# 4. replay: credential of robot i presented with the Scorecard of robot (i+1)
fails = {"rejected": 0, "accepted": 0}
for i in range(N):
    try: vc.verify_credential(toks[i], keyset=KS, scorecard=SC[(i + 1) % N], status_list_tokens=[sl0], now=NOW); fails["accepted"] += 1
    except vc.CredentialError: fails["rejected"] += 1
res["replay_credential_with_other_robots_scorecard"] = dict(fails, of=N) if N > 1 else "n/a"
# 5. stale status list replay: robots revoked in sl1 look valid under sl0 (older list, still inside validUntil)
stale = sum(1 for i in revoked if verify(i, [sl0]).status_checked)
res["stale_status_list_replay"] = {"revoked_robots": len(revoked), "accepted_as_not_revoked_with_old_list_inside_validUntil": stale}
# 6. status list freshness: list past validUntil
try: verify(0, [sl1], now=LATER); r = "accepted"
except vc.CredentialError as e: r = "rejected: " + str(e)[:80]
res["status_list_past_validUntil"] = r
# 7. status list without validUntil / not checked
bits = vc.encode_status_list(bytes(16 * 1024)); nov = jws({"@context": ["https://www.w3.org/ns/credentials/v2"], "id": URL, "type": ["VerifiableCredential", "BitstringStatusListCredential"], "issuer": vc.ISSUER_DID, "validFrom": "2026-12-01T00:00:00Z", "credentialSubject": {"id": URL + "#list", "type": "BitstringStatusList", "statusPurpose": "revocation", "encodedList": bits}})
try: verify(0, [nov]); r = "accepted"
except vc.CredentialError as e: r = "rejected: " + str(e)[:80]
res["status_list_without_validUntil"] = r
r0 = verify(0, []); res["no_status_list_supplied"] = {"verify_returned": True, "status_checked": r0.status_checked}
# 8. unknown issuer key (default empty keyset) and wrong key
try: vc.verify_credential(toks[0], now=NOW); r = "accepted"
except vc.CredentialError as e: r = "rejected: " + str(e)[:100]
res["default_pinned_keyset"] = r
other = ec.generate_private_key(ec.SECP256R1()); KS2 = {KID: PinnedKey(KID, "ES256", other.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo), purposes=frozenset({"credential"}))}
try: vc.verify_credential(toks[0], keyset=KS2, now=NOW); r = "accepted"
except vc.CredentialError as e: r = "rejected: " + str(e)[:100]
res["wrong_issuer_key_same_kid"] = r
# 9. expired credential
ex = cred(SC[0], 0); ex["validUntil"] = "2026-12-02T00:00:00Z"
try: vc.verify_credential(jws(ex), keyset=KS, now=NOW); r = "accepted"
except vc.CredentialError as e: r = "rejected: " + str(e)[:80]
res["expired_credential"] = r
# 10. CLI with the default pinned keyset on credential 0
open(f"{wd}/cred0.jwt", "w").write(toks[0]); open(f"{wd}/sl0.jwt", "w").write(sl0); json.dump(SC[0], open(f"{wd}/sc0.json", "w"))
rc, o, w, c = run_cli(PG, "cred", "verify", f"{wd}/cred0.jwt", "--scorecard", f"{wd}/sc0.json", "--status-list", f"{wd}/sl0.jwt", "--json")
res["cli_default_keyset"] = {"rc": rc, "out": o[:300]}
res["loadavg_end"] = loadavg(); json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1))
