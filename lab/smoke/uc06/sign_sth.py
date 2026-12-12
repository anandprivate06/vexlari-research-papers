# sign_sth.py: self-sign a signed tree head (test fixture only; NOT a VEXLARI key).
# Usage: /path/to/venv/bin/python -I sign_sth.py <sth.json> <key.pem> <key_id>
# Needs the `cryptography` package (the pg [verify] extra) in the same interpreter as `provingground`.
import base64, json, sys
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from provingground.jcs import canonicalize

path, key_path, key_id = sys.argv[1:4]
sth = json.load(open(path))
sth.pop("signature", None)
key = serialization.load_pem_private_key(open(key_path, "rb").read(), password=None)
r, s = decode_dss_signature(key.sign(canonicalize(sth), ec.ECDSA(hashes.SHA256())))
raw = r.to_bytes(32, "big") + s.to_bytes(32, "big")
sth["signature"] = {"alg": "ES256", "key_id": key_id,
                    "value": base64.urlsafe_b64encode(raw).rstrip(b"=").decode()}
json.dump(sth, open(path, "w"), indent=2)
