"""E2: size of a signed Scorecard under each scheme; what pg 0.4.2 accepts.
Usage: python -I e2_card_sizes.py <unsigned card.json> <workdir> <out.json>
ES256 and RSA-PSS cards are produced by `pg sign` and verified by `pg verify`. For the other
schemes the SAME signature envelope (alg/key_id/value/verify_url) is built by this script with the
scheme's signature in base64url, then `pg verify` is run to record how pg 0.4.2 reacts."""
import base64, hashlib, json, os, subprocess, sys
from provingground.jcs import canonicalize
from cryptography.hazmat.primitives.asymmetric import ed25519, mldsa
from pqcrypto.sign import falcon_512, sphincs_sha2_128s_simple, sphincs_sha2_128f_simple
PG = "/home/azureuser/research-papers/lab/venv/bin/pg"
card_path, wd, out = sys.argv[1:4]
os.makedirs(wd, exist_ok=True)
def run(*a):
    p = subprocess.run(list(a), capture_output=True, text=True, timeout=120)
    return p.returncode, (p.stdout + p.stderr).strip()
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
res = {"unsigned_bytes": os.path.getsize(card_path), "schemes": {}}
card = json.load(open(card_path)); msg = canonicalize(card)
# pg sign: ES256 and RSA (PS256)
run("/usr/bin/openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", f"{wd}/ec.pem")
run("/usr/bin/openssl", "ec", "-in", f"{wd}/ec.pem", "-pubout", "-out", f"{wd}/ec.pub.pem")
run("/usr/bin/openssl", "genrsa", "-out", f"{wd}/rsa.pem", "3072")
run("/usr/bin/openssl", "rsa", "-in", f"{wd}/rsa.pem", "-pubout", "-out", f"{wd}/rsa.pub.pem")
for name, key, pub in (("ES256 (ECDSA P-256) via pg sign", "ec", "ec"), ("PS256 (RSA-3072) via pg sign", "rsa", "rsa")):
    outp = f"{wd}/{key}.signed.json"
    rc, so = run(PG, "sign", card_path, "--key", f"{wd}/{key}.pem", "--key-id", f"exp09-{key}", "--verify-url", "https://example.invalid/key.pem", "--out", outp)
    rc2, vo = run(PG, "verify", outp, "--public-key", f"{wd}/{pub}.pub.pem")
    d = json.load(open(outp))
    res["schemes"][name] = {"signed_file_bytes": os.path.getsize(outp), "sig_alg": d["signature"]["alg"], "sig_value_b64_chars": len(d["signature"]["value"]),
        "sign_rc": rc, "sign_out": so, "pg_verify_rc": rc2, "pg_verify_out": vo, "sha256": hashlib.sha256(open(outp, "rb").read()).hexdigest()}
# detect pg's JSON formatting to reproduce it for other schemes
raw = open(f"{wd}/ec.signed.json", "rb").read(); d = json.loads(raw)
fmt = None
for kw in ({"indent": 2}, {"indent": 2, "ensure_ascii": False}, {"separators": (",", ":")}, {}):
    for nl in ("", "\n"):
        if json.dumps(d, **kw).encode() + nl.encode() == raw: fmt = (kw, nl)
res["pg_json_format_reproduced"] = fmt is not None
kw, nl = fmt if fmt else ({"indent": 2}, "\n")
def mk(alg, sig):
    c = dict(card); c["signature"] = {"alg": alg, "key_id": "exp09-" + alg, "value": b64(sig), "verify_url": "https://example.invalid/key.pem"}
    return (json.dumps(c, **kw) + nl).encode()
others = []
k = ed25519.Ed25519PrivateKey.generate(); others.append(("Ed25519", k.sign(msg)))
for n, cls in (("ML-DSA-44", mldsa.MLDSA44PrivateKey), ("ML-DSA-65", mldsa.MLDSA65PrivateKey), ("ML-DSA-87", mldsa.MLDSA87PrivateKey)):
    others.append((n, cls.generate().sign(msg)))
pk, sk = falcon_512.generate_keypair(); others.append(("Falcon-512", falcon_512.sign(sk, msg)))
for n, m in (("SPHINCS+-SHA2-128s-simple", sphincs_sha2_128s_simple), ("SPHINCS+-SHA2-128f-simple", sphincs_sha2_128f_simple)):
    pk, sk = m.generate_keypair(); others.append((n, m.sign(sk, msg)))
for n, sig in others:
    b = mk(n, sig); p = f"{wd}/{n}.signed.json"; open(p, "wb").write(b)
    rc, vo = run(PG, "verify", p)
    res["schemes"][n + " (envelope built by script)"] = {"signed_file_bytes": len(b), "sig_bytes": len(sig), "sig_value_b64_chars": len(b64(sig)),
        "pg_verify_rc": rc, "pg_verify_out": vo, "sha256": hashlib.sha256(b).hexdigest()}
# does pg accept a second signature member / extra top-level member?
c = json.load(open(f"{wd}/ec.signed.json")); c["countersignature"] = {"alg": "ML-DSA-65", "value": "AAAA"}
p = f"{wd}/extra-member.json"; json.dump(c, open(p, "w"), indent=2)
rc, vo = run(PG, "verify", p, "--public-key", f"{wd}/ec.pub.pem"); res["extra_top_level_member"] = {"pg_verify_rc": rc, "pg_verify_out": vo}
json.dump(res, open(out, "w"), indent=1)
for n, r in res["schemes"].items(): print(n, r["signed_file_bytes"], "pg verify rc", r["pg_verify_rc"], "|", r["pg_verify_out"][:110].replace("\n", " "))
print("extra member:", res["extra_top_level_member"])
