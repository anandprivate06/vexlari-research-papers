"""E1: key/signature sizes and keygen/sign/verify time per scheme (in-process, single thread).
Usage: python -I e1_primitives.py <card.json> <out.json> [name|name|...]
Message signed = RFC 8785 canonical bytes of the Scorecard without its signature member
(the signing input pg uses). Timing: REPS repetitions, each = mean per-op time over a batch."""
import json, sys, time, platform, os
from provingground.jcs import canonicalize
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa, padding
from cryptography.hazmat.primitives.asymmetric import mldsa
from pqcrypto.sign import falcon_512, sphincs_sha2_128s_simple, sphincs_sha2_128f_simple, sphincs_sha2_192s_simple, sphincs_sha2_256f_simple

card = json.load(open(sys.argv[1]))
card.pop("signature", None)
MSG = canonicalize(card)
REPS = 5
PUB = serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
RAW = serialization.Encoding.Raw, serialization.PublicFormat.Raw

def ecdsa():
    def gen(): return ec.generate_private_key(ec.SECP256R1())
    def pub(k): return k.public_key().public_bytes(*PUB)
    def sign(k): return k.sign(MSG, ec.ECDSA(hashes.SHA256()))
    def ver(k, s): k.public_key().verify(s, MSG, ec.ECDSA(hashes.SHA256()))
    return gen, pub, sign, ver
def rsa_pss(bits):
    def gen(): return rsa.generate_private_key(65537, bits)
    def pub(k): return k.public_key().public_bytes(*PUB)
    pad = lambda: padding.PSS(padding.MGF1(hashes.SHA256()), 32)
    def sign(k): return k.sign(MSG, pad(), hashes.SHA256())
    def ver(k, s): k.public_key().verify(s, MSG, pad(), hashes.SHA256())
    return gen, pub, sign, ver
def ed():
    def gen(): return ed25519.Ed25519PrivateKey.generate()
    def pub(k): return k.public_key().public_bytes(*RAW)
    def sign(k): return k.sign(MSG)
    def ver(k, s): k.public_key().verify(s, MSG)
    return gen, pub, sign, ver
def mld(cls):
    def gen(): return cls.generate()
    def pub(k): return k.public_key().public_bytes_raw()
    def sign(k): return k.sign(MSG)
    def ver(k, s): k.public_key().verify(s, MSG)
    return gen, pub, sign, ver
def pqc(m):
    def gen(): return m.generate_keypair()
    def pub(k): return k[0]
    def sign(k): return m.sign(k[1], MSG)
    def ver(k, s):
        if not m.verify(k[0], MSG, s): raise ValueError("verify failed")
    return gen, pub, sign, ver

# name, factory, n_keygen, n_sign, n_verify, note
SCHEMES = [
 ("ECDSA-P256-SHA256", ecdsa(), 100, 200, 200, "cryptography (OpenSSL); DER-encoded SPKI public key, DER signature"),
 ("RSA-3072-PSS-SHA256", rsa_pss(3072), 3, 50, 200, "cryptography; DER SPKI"),
 ("Ed25519", ed(), 200, 200, 200, "cryptography; raw 32-byte key"),
 ("ML-DSA-44", mld(mldsa.MLDSA44PrivateKey), 100, 100, 200, "cryptography 51.0.1 (FIPS 204 name); raw public key"),
 ("ML-DSA-65", mld(mldsa.MLDSA65PrivateKey), 100, 100, 200, "cryptography 51.0.1"),
 ("ML-DSA-87", mld(mldsa.MLDSA87PrivateKey), 100, 100, 200, "cryptography 51.0.1"),
 ("Falcon-512", pqc(falcon_512), 20, 100, 200, "pqcrypto 0.3.4 (PQClean); not a published FIPS in this experiment"),
 ("SPHINCS+-SHA2-128s-simple", pqc(sphincs_sha2_128s_simple), 2, 2, 100, "pqcrypto 0.3.4 (PQClean round-3.1 SPHINCS+; precursor of SLH-DSA, not bit-compatible with FIPS 205)"),
 ("SPHINCS+-SHA2-128f-simple", pqc(sphincs_sha2_128f_simple), 5, 10, 100, "same library"),
 ("SPHINCS+-SHA2-192s-simple", pqc(sphincs_sha2_192s_simple), 1, 1, 100, "same library"),
 ("SPHINCS+-SHA2-256f-simple", pqc(sphincs_sha2_256f_simple), 3, 5, 100, "same library"),
]
def timeit(fn, n):
    """returns (wall per-op list, cpu per-op list); cpu = time.process_time (user+sys of this process).
    The host is shared and heavily loaded, so CPU time is the primary figure; wall is kept as raw data."""
    w, c = [], []
    for _ in range(REPS):
        t, tc = time.perf_counter(), time.process_time()
        for _ in range(n): fn()
        w.append((time.perf_counter() - t) / n); c.append((time.process_time() - tc) / n)
    return w, c
res = {"loadavg_start": open("/proc/loadavg").read().strip(), "message_bytes": len(MSG), "reps": REPS, "python": platform.python_version(), "cpu_count": os.cpu_count(), "schemes": {}}
ONLY = sys.argv[3].split("|") if len(sys.argv) > 3 else None   # optional name filter (|-separated exact names) to keep each run under 300 s on the loaded host
for name, (gen, pub, sign, ver), ng, ns, nv, note in SCHEMES:
    if ONLY and name not in ONLY: continue
    k = gen(); sig = sign(k); ver(k, sig)
    sizes = [len(sign(k)) for _ in range(min(ns, 20))]
    r = {"note": note, "pubkey_bytes": len(pub(k)), "sig_bytes_min": min(sizes), "sig_bytes_max": max(sizes), "n_keygen": ng, "n_sign": ns, "n_verify": nv,
         }
    for key, fn, n in (("keygen", gen, ng), ("sign", lambda: sign(k), ns), ("verify", lambda: ver(k, sig), nv)):
        r[key + "_wall_s"], r[key + "_cpu_s"] = timeit(fn, n)
    res["schemes"][name] = r
    print(name, r["pubkey_bytes"], r["sig_bytes_min"], r["sig_bytes_max"], flush=True)
res["loadavg_end"] = open("/proc/loadavg").read().strip()
json.dump(res, open(sys.argv[2], "w"), indent=1)
