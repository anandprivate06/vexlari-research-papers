#!/usr/bin/env python3
"""Tests for commit_protocol.py: correctness, binding (tamper detection), hiding behaviour. Repeated trials with a fixed RNG seed
for the test-case generation (salts themselves come from secrets, so commitments differ run to run). Output: results_commitments.json"""
import json, random, sys, time, hashlib, math, statistics as st, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commit_protocol as cp
rng = random.Random(20261212)
OUT = {}
def suite(n=None):
    n = n or rng.randint(3, 12)
    return [{"seed": rng.randrange(2**31), "params": {"episodes": rng.randint(5, 20), "wind": round(rng.random(), 3)}} for _ in range(n)]
SID = "heldout-suite-v1"
TRIALS = 200

# T1 correctness
ok = 0
for _ in range(TRIALS):
    it = suite(); c, s = cp.commit(SID, it); ok += cp.verify_reveal(c, SID, it, s)
OUT["T1_honest_reveal_verifies"] = {"trials": TRIALS, "verified": ok}

# T2 tamper / binding: each mutation class, TRIALS each; count how many were (wrongly) accepted
def mut_seed(it, s): it = json.loads(json.dumps(it)); i = rng.randrange(len(it)); it[i]["seed"] ^= 1 << rng.randrange(31); return it, s
def mut_param(it, s): it = json.loads(json.dumps(it)); i = rng.randrange(len(it)); it[i]["params"]["wind"] += 0.001; return it, s
def mut_salt(it, s): s = list(s); i = rng.randrange(len(s)); b = bytearray(s[i]); b[0] ^= 1; s[i] = bytes(b); return it, s
def mut_order(it, s):
    it, s = list(it), list(s)
    while True:
        i, j = rng.sample(range(len(it)), 2)
        if it[i] != it[j]: break
    it[i], it[j] = it[j], it[i]; s[i], s[j] = s[j], s[i]; return it, s
def mut_drop(it, s): i = rng.randrange(len(it)); return it[:i] + it[i+1:], s[:i] + s[i+1:]
def mut_add(it, s): return it + [{"seed": 1, "params": {"episodes": 5, "wind": 0.0}}], s + [b"\x00" * 16]
def mut_dup_last(it, s): return it + [it[-1]], s + [s[-1]]  # odd-length Merkle duplication ambiguity check
def mut_suite_id(it, s): return it, s
res = {}
for name, f in [("flip_one_seed_bit", mut_seed), ("alter_one_param", mut_param), ("flip_one_salt_bit", mut_salt),
                ("swap_two_items_with_salts", mut_order), ("drop_item", mut_drop), ("append_item", mut_add),
                ("duplicate_last_item", mut_dup_last)]:
    acc = 0; n = 0
    for _ in range(TRIALS):
        it = suite(); c, s = cp.commit(SID, it)
        if name == "swap_two_items_with_salts" and len({json.dumps(x, sort_keys=True) for x in it}) < 2: continue
        it2, s2 = f(it, s); n += 1; acc += cp.verify_reveal(c, SID, it2, s2)
    res[name] = {"trials": n, "wrongly_accepted": acc}
acc = 0
for _ in range(TRIALS):
    it = suite(); c, s = cp.commit(SID, it); acc += cp.verify_reveal(c, SID + "x", it, s)
res["wrong_suite_id"] = {"trials": TRIALS, "wrongly_accepted": acc}
OUT["T2_tamper_detection"] = res

# T3 selective reveal via Merkle path
okc = bad_leaf = bad_idx = 0; N3 = 100
for _ in range(N3):
    it = suite(rng.randint(2, 40)); c, s = cp.commit(SID, it)
    leaves = [cp.leaf(a, b) for a, b in zip(s, it)]
    i = rng.randrange(len(it)); p = cp.merkle_path(leaves, i)
    okc += cp.verify_single(c, SID, len(it), it[i], s[i], p)
    it2 = json.loads(json.dumps(it[i])); it2["seed"] ^= 1
    bad_leaf += cp.verify_single(c, SID, len(it), it2, s[i], p)
    j = (i + 1) % len(it)
    if it[j] != it[i]: bad_idx += cp.verify_single(c, SID, len(it), it[j], s[j], p)
OUT["T3_selective_reveal"] = {"trials": N3, "honest_verified": okc, "altered_item_accepted": bad_leaf, "other_item_with_wrong_path_accepted": bad_idx}

# T4 hiding behaviour
# 4a distinctness + bit balance + avalanche
it = suite(8); cs = [cp.commit(SID, it)[0] for _ in range(2000)]
bits = [sum(bin(b).count("1") for b in c) for c in cs]
OUT["T4a_same_suite_fresh_salts"] = {"commitments": len(cs), "distinct": len(set(cs)), "mean_set_bits_of_256": round(st.mean(bits), 2), "sd": round(st.stdev(bits), 2), "expected_mean": 128, "expected_sd": 8.0}
fl = []
for _ in range(500):
    it = suite(6); c, s = cp.commit(SID, it); it2 = json.loads(json.dumps(it)); it2[0]["seed"] ^= 1
    c2, _ = cp.commit(SID, it2, s)
    fl.append(sum(bin(a ^ b).count("1") for a, b in zip(c, c2)))
OUT["T4a_avalanche_one_seed_bit_flipped_same_salts"] = {"trials": 500, "mean_flipped_bits_of_256": round(st.mean(fl), 2), "sd": round(st.stdev(fl), 2)}
# 4b distinguisher: commitments to suite A vs suite B with fresh salts; naive distinguisher = parity of popcount(first 8 bytes) compared with threshold
A, B = suite(8), suite(8)
def feat(c): return sum(bin(x).count("1") for x in c[:8])
fa = [feat(cp.commit(SID, A)[0]) for _ in range(3000)]; fb = [feat(cp.commit(SID, B)[0]) for _ in range(3000)]
thr = st.median(fa + fb)
guess_correct = sum(1 for x in fa if x > thr) + sum(1 for x in fb if x <= thr)
acc = guess_correct / 6000
OUT["T4b_naive_distinguisher_A_vs_B"] = {"samples_each": 3000, "accuracy": round(acc, 4), "chance": 0.5, "approx_95pct_halfwidth_if_random": round(1.96 * math.sqrt(0.25 / 6000), 4), "note": "one naive feature; this does not prove hiding"}
# 4c low-entropy item, unsalted vs salted
SPACE = 2**18; secret_seed = rng.randrange(SPACE)
def unsalted(x): return hashlib.sha256(cp.canon({"seed": x})).digest()
target = unsalted(secret_seed)
t0 = time.perf_counter(); found = None
for x in range(SPACE):
    if unsalted(x) == target: found = x; break
t_unsalted = time.perf_counter() - t0
c_salted, s_salted = cp.commit(SID, [{"seed": secret_seed}])
t0 = time.perf_counter(); hit = None
for x in range(SPACE):
    c2, _ = cp.commit(SID, [{"seed": x}], [b"\x00" * 16])  # attacker does not know the salt; tries a guessed one
    if c2 == c_salted: hit = x; break
t_salted = time.perf_counter() - t0
OUT["T4c_low_entropy_brute_force"] = {"seed_space": SPACE, "unsalted_recovered": found == secret_seed, "unsalted_seconds": round(t_unsalted, 3),
    "salted_recovered_with_wrong_salt_guess": hit is not None, "salted_seconds": round(t_salted, 3),
    "note": "salted case only shows that a guessed salt fails; it is not a security proof (128-bit random salt)"}
json.dump(OUT, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results_commitments.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
