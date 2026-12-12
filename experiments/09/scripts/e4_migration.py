"""E4: re-signing / migration procedure. Usage: python -I e4_migration.py <unsigned card> <workdir> <out.json>
Old scheme: ES256 via `pg sign` / `pg verify` (pg 0.4.2). New scheme: countersignature in a SEPARATE detached
document (pg's Scorecard schema has a single `signature` member; see E2), made with ML-DSA-65 and, separately,
SPHINCS+-SHA2-128f (round-3.1 SPHINCS+, not final FIPS 205). The countersignature covers
SHA-256(RFC 8785 canonical JSON of the OLD signed card, signature included). New-scheme verification is done by
this script (pg 0.4.2 cannot verify these algorithms). No trusted timestamp is involved: this tests the
cryptographic procedure only, not 'forge the past' time evidence."""
import hashlib, json, os, sys, time, copy
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from provingground.jcs import canonicalize
from cryptography.hazmat.primitives.asymmetric import mldsa
from pqcrypto.sign import sphincs_sha2_128f_simple as sph
card_path, wd, out = sys.argv[1:4]; os.makedirs(wd, exist_ok=True)
res = {"loadavg_start": loadavg(), "cases": [], "bulk": {}}
sh = lambda b: hashlib.sha256(b).hexdigest()
run_cli("/usr/bin/openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", f"{wd}/old.pem")
run_cli("/usr/bin/openssl", "ec", "-in", f"{wd}/old.pem", "-pubout", "-out", f"{wd}/old.pub.pem")
def pg_sign(src, dst): return run_cli(PG, "sign", src, "--key", f"{wd}/old.pem", "--key-id", "exp09-old", "--verify-url", "https://example.invalid/old.pem", "--out", dst)
def pg_verify(p): rc, o, w, c = run_cli(PG, "verify", p, "--public-key", f"{wd}/old.pub.pem"); return rc, o
# new keys
mk = mldsa.MLDSA65PrivateKey.generate(); mk2 = mldsa.MLDSA65PrivateKey.generate()   # mk2 = unrelated key (wrong-key case)
spk, ssk = sph.generate_keypair()
def countersign(signed_bytes_doc, alg, signer):
    subj = hashlib.sha256(canonicalize(signed_bytes_doc)).hexdigest()
    d = {"format": "exp09-countersig/1", "subject_sha256": subj, "subject_alg": signed_bytes_doc["signature"]["alg"],
         "alg": alg, "key_id": "exp09-new-" + alg, "created": "2026-12-12T00:00:00Z"}
    d["signature"] = b64(signer(canonicalize(d))); return d
def check_counter(card, cs, verifier):
    """new-scheme verification: (1) subject hash matches the card as presented, (2) signature valid. returns (ok, reason)"""
    if cs.get("format") != "exp09-countersig/1": return False, "bad format"
    if hashlib.sha256(canonicalize(card)).hexdigest() != cs.get("subject_sha256"): return False, "subject hash mismatch"
    body = {k: v for k, v in cs.items() if k != "signature"}
    try:
        from cryptography.exceptions import InvalidSignature
        pad = cs["signature"] + "=" * (-len(cs["signature"]) % 4); sig = base64.urlsafe_b64decode(pad)
        ok = verifier(canonicalize(body), sig)
    except Exception as e: return False, "verify error " + type(e).__name__
    return (True, "ok") if ok else (False, "signature invalid")
def v_mldsa(pubkey):
    def f(m, s):
        from cryptography.exceptions import InvalidSignature
        try: pubkey.verify(s, m); return True
        except InvalidSignature: return False
    return f
v_ml = v_mldsa(mk.public_key()); v_ml_wrong = v_mldsa(mk2.public_key()); v_sph = lambda m, s: sph.verify(spk, m, s)
# case 0: sign with old scheme and verify
signed = f"{wd}/card.signed.json"; rc, o, _, _ = pg_sign(card_path, signed); assert rc == 0, o
S = json.load(open(signed))
cs_ml = countersign(S, "ML-DSA-65", mk.sign); cs_sph = countersign(S, "SPHINCS+-SHA2-128f", lambda m: sph.sign(ssk, m))
json.dump(cs_ml, open(f"{wd}/countersig-mldsa65.json", "w"), indent=2); json.dump(cs_sph, open(f"{wd}/countersig-sphincs128f.json", "w"), indent=2)
res["sizes"] = {"signed_card_bytes": os.path.getsize(signed), "countersig_mldsa65_json_bytes": os.path.getsize(f"{wd}/countersig-mldsa65.json"),
                "countersig_sphincs128f_json_bytes": os.path.getsize(f"{wd}/countersig-sphincs128f.json"), "mldsa65_pubkey_bytes": 1952, "sphincs128f_pubkey_bytes": len(spk)}
def case(name, card_obj, cs, verifier, expect_old, expect_new, note=""):
    p = f"{wd}/case-{len(res['cases'])}.json"; json.dump(card_obj, open(p, "w"), indent=2)
    rc, o = pg_verify(p); ok, why = check_counter(card_obj, cs, verifier)
    res["cases"].append({"case": name, "old_pg_verify_rc": rc, "old_pg_out": o[:200], "new_ok": ok, "new_reason": why, "expected_old_ok": expect_old, "expected_new_ok": expect_new,
                         "as_expected": (rc == 0) == expect_old and ok == expect_new, "note": note})
    print(name, rc, ok, why, flush=True)
case("A intact card + ML-DSA-65 countersig", S, cs_ml, v_ml, True, True)
case("A2 intact card + SPHINCS+-128f countersig", S, cs_sph, v_sph, True, True)
T = copy.deepcopy(S); T["results"][0]["success_rate"] = 0.0 if T["results"][0].get("success_rate") != 0.0 else 1.0
case("B card tampered after signing (result edited)", T, cs_ml, v_ml, False, False)
case("C countersig verified with an unrelated ML-DSA key", S, cs_ml, v_ml_wrong, True, False)
bad = dict(cs_ml); bad["subject_sha256"] = "0" * 64
case("D countersig subject hash edited", S, bad, v_ml, True, False)
bad2 = dict(cs_ml); bad2["created"] = "2025-01-01T00:00:00Z"
case("E countersig metadata edited (created)", S, bad2, v_ml, True, False)
# F: simulated old-key compromise. Attacker holds old.pem and re-signs an edited card (only a non-scored field edited so pg recomputation still matches)
F = {k: v for k, v in json.load(open(card_path)).items() if k != "signature"}
F["created_at"] = "2020-01-01T00:00:00Z"; fp = f"{wd}/forged.unsigned.json"; json.dump(F, open(fp, "w"), indent=2)
rc, o, _, _ = pg_sign(fp, f"{wd}/forged.signed.json"); FS = json.load(open(f"{wd}/forged.signed.json"))
case("F1 forged card re-signed with the (compromised) OLD key, legit countersig replayed", FS, cs_ml, v_ml, True, False,
     "pg accepts the forgery on the old key alone (expected); countersig bound to the genuine card hash rejects it")
fake = countersign(FS, "ML-DSA-65", mk2.sign)   # attacker builds a countersig with the right subject hash but signs with their own ML-DSA key
case("F2 forged card + attacker-made countersig (own ML-DSA key, correct subject hash)", FS, fake, v_ml, True, False,
     "attacker lacks the genuine new private key; verifier checks against the genuine new public key")
# bulk: countersign M copies, measure CPU time and bytes
for M in (50,):
    for nm, signer in (("ML-DSA-65", mk.sign), ("SPHINCS+-SHA2-128f", lambda m: sph.sign(ssk, m))):
        t = time.process_time(); tw = time.perf_counter(); outs = [countersign(S, nm, signer) for _ in range(M)]
        cpu = time.process_time() - t; wall = time.perf_counter() - tw
        v = {"ML-DSA-65": v_ml, "SPHINCS+-SHA2-128f": v_sph}[nm]
        t = time.process_time(); oks = [check_counter(S, c, v)[0] for c in outs]; vcpu = time.process_time() - t
        res["bulk"][nm] = {"M": M, "sign_cpu_s_total": cpu, "sign_wall_s_total": wall, "verify_cpu_s_total": vcpu, "all_verified": all(oks), "countersig_json_bytes_each": len(json.dumps(outs[0], indent=2).encode())}
res["loadavg_end"] = loadavg()
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res["bulk"], indent=1))
