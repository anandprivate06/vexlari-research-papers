#!/usr/bin/env python3
"""Hash-commitment protocol prototype for private held-out evaluation suites (paper 10, experiment A).
Standard library only. NOT a zero-knowledge proof: it binds an evaluator to a held-out suite before evaluation
and lets a verifier check the reveal afterwards.

Scheme: each held-out item (seed, params) gets a fresh 128-bit salt; leaf_i = SHA256(0x00 || len-prefixed(salt_i, canonical_json(item_i)));
Merkle root over leaves (odd node promoted by duplication); published commitment = SHA256(0x02 || suite_id || n || root).
Reveal = (items, salts); verifier recomputes. Selective reveal of one item = (item, salt, Merkle path).
"""
import hashlib, json, os, secrets, struct, sys

def H(tag: bytes, *parts: bytes) -> bytes:
    h = hashlib.sha256(tag)
    for p in parts:
        h.update(struct.pack(">I", len(p))); h.update(p)
    return h.digest()

def canon(o) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()

def leaf(salt: bytes, item) -> bytes:
    return H(b"\x00", salt, canon(item))

def merkle_root(leaves):
    lvl = list(leaves)
    if not lvl: raise ValueError("empty suite")
    while len(lvl) > 1:
        if len(lvl) % 2: lvl.append(lvl[-1])
        lvl = [H(b"\x01", lvl[i], lvl[i + 1]) for i in range(0, len(lvl), 2)]
    return lvl[0]

def merkle_path(leaves, idx):
    lvl = list(leaves); path = []
    while len(lvl) > 1:
        if len(lvl) % 2: lvl.append(lvl[-1])
        sib = idx ^ 1
        path.append((sib < idx, lvl[sib]))  # (sibling_is_left, hash)
        lvl = [H(b"\x01", lvl[i], lvl[i + 1]) for i in range(0, len(lvl), 2)]
        idx //= 2
    return path

def root_from_path(lf, path):
    cur = lf
    for left, sib in path:
        cur = H(b"\x01", sib, cur) if left else H(b"\x01", cur, sib)
    return cur

def commit(suite_id: str, items, salts=None):
    salts = salts or [secrets.token_bytes(16) for _ in items]
    leaves = [leaf(s, it) for s, it in zip(salts, items)]
    root = merkle_root(leaves)
    c = H(b"\x02", suite_id.encode(), struct.pack(">I", len(items)), root)
    return c, salts

def verify_reveal(c: bytes, suite_id: str, items, salts) -> bool:
    if len(items) != len(salts) or not items: return False
    try:
        c2, _ = commit(suite_id, items, salts)
    except Exception:
        return False
    return secrets.compare_digest(c, c2)

def verify_single(c: bytes, suite_id: str, n: int, item, salt, path) -> bool:
    root = root_from_path(leaf(salt, item), path)
    return secrets.compare_digest(c, H(b"\x02", suite_id.encode(), struct.pack(">I", n), root))
