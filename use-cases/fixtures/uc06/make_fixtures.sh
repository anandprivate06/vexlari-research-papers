#!/usr/bin/env bash
# Build the signed UC-06 log fixtures in ./build (throwaway test key; never a VEXLARI key).
# Usage: PY=/path/to/venv/bin/python ./make_fixtures.sh      (PY must import cryptography + provingground)
set -euo pipefail
PY="${PY:?set PY to the venv interpreter that has vexlari-proving-ground[verify] installed}"
here="$(cd "$(dirname "$0")" && pwd)"; out="$here/build"; mkdir -p "$out"
[ -f "$out/my-key.pem" ] || openssl ecparam -name prime256v1 -genkey -noout -out "$out/my-key.pem"
openssl ec -in "$out/my-key.pem" -pubout -out "$out/log-pub.pem" 2>/dev/null
cp "$here"/unsigned/*.json "$out/"
for f in sth old0 old0-bad old1; do "$PY" -I "$here/sign_sth.py" "$out/$f.json" "$out/my-key.pem" test-log-1; done
cp "$here/LEAF0.txt" "$out/"
echo "built $out: sth old0 old0-bad old1 (signed), inc cons-0-2 cons-1-2 (unsigned proofs), log-pub.pem, LEAF0.txt"
echo "T6-19: pg log verify-inclusion --sth $out/sth.json --proof $out/inc.json --leaf-hash \$(cat $out/LEAF0.txt) --public-key $out/log-pub.pem"
