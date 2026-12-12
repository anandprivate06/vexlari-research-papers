# Tamper-Evident AI and Robot Evaluation: Hash-Chained Traces, Transparency Logs and Public Witnesses

**Anand Mishra**, [affiliation to be confirmed by the author]. Correspondence: abhimishaar@yahoo.com

**Status (11 Dec 2026):** Complete working draft, ready for author review and venue formatting. The design (transparency log, daily witness, Bitcoin anchoring) is, per the vendor, being rolled out and is not live; the hosted log and the pinned VEXLARI keyset were not available (the keyset in the release is empty), so the empirical part measures only the *verification side* of Proving Ground v0.4.2 (hash-chained traces, signatures, Merkle-proof and timestamp-proof verifiers run on local fixtures). Original first draft kept at `~/research-backups/02-original-20261211.md`.

## Abstract
An evaluation score is only as trustworthy as the process that produced it. We present a layered design for making robot and agent evaluation results *tamper-evident*: (1) hash-chained per-run traces, (2) reproducibility manifests, (3) signed scorecards, (4) an append-only transparency log, (5) a periodically published witness of the log head, and (6) optional timestamp anchoring to a public blockchain. We state precisely what each layer does and does not prove. We then test the first layers empirically on the open-source harness (v0.4.2): after re-verifying 135 saved hash-chained traces (1.92 million lines in the 147 saved trace-like files), we apply 1,110 controlled mutations to copies of 10 of them. Every in-place edit, deletion, duplication or reordering was caught by the harness's own verifier (100 of 100 trials in each of eight classes). Truncation of the tail and a fully recomputed forgery were *not* caught by the chain alone (0 of 100 each) and were caught only when the verifier was given the original Scorecard (100 of 100); they were accepted again (0 of 100 caught) when the attacker also controlled an unsigned Scorecard. These are exactly the cases that the signature, the transparency log, the witness and the anchor are meant to cover; those layers could not be exercised end to end, because the hosted service is not live.

## 1. Threat model
Adversaries: (a) a developer editing a score or trace after the fact; (b) the evaluation operator quietly issuing different scorecards to different parties (equivocation); (c) retroactive deletion of unfavourable results; (d) key compromise. Out of scope: a malicious simulator, an agent that detects and games the test, and correctness of the safety rubric itself.

## 2. Layers
**Hash-chained traces.** Each event includes the hash of the previous event, as in the timestamping chains of Haber & Stornetta (1991). Editing any event invalidates all later hashes, *unless the editor recomputes them*: the hash rule uses no secret, so the chain alone gives integrity against accidental or naive change, not against a forger. It gives *integrity of a run record* relative to a head obtained elsewhere, not truth of its contents. (In the harness the rule is: hash = sha256 of the RFC 8785 canonical form of the message without its `hash` member; the first `prev_hash` is sha256 of a fixed prefix and the trace id; the chain head, message count, file sha256 and achieved SAI level are recorded in the Scorecard manifest.)

**Reproducibility manifest.** sha256 of agent, suite and environment, plus seed and container image digest. Lets a third party re-run and compare.

**Recomputable scores.** A verifier recomputes the scores from the data in the scorecard, so an *inconsistent* edit fails verification. A consistent one does not: Section 6.3 shows that, without a signature, a card whose summary and scoring were recomputed after the edit is accepted.

**Signed scorecards.** A signature binds the scorecard to an issuer key. It proves origin, not honesty; key custody (e.g., an HSM-backed vault) is the critical control.

**Transparency log.** An append-only Merkle log (Merkle, 1987; cf. Certificate Transparency, RFC 6962) lets anyone obtain inclusion and consistency proofs. This addresses deletion and equivocation: the operator cannot show two histories without that being detectable by someone comparing log heads.

**Witnessing.** Detectability needs someone to actually compare. Publishing the log head daily to an independent public location (e.g., a git repository) creates a cheap, auditable checkpoint.

**Blockchain timestamp anchoring.** Hashing the log head into a public chain (e.g., via OpenTimestamps to Bitcoin) gives a hard lower bound on *when* the head existed, independent of the operator. Only hashes are published; no token or payment is needed. It does not prove the head is honest.

## 3. What is and is not proven
- This trace was not edited after recording (and not truncated): Hash chain **plus** a head/count/hash that the verifier got from a source the editor does not control (signed card, log, witness, anchor)
- This score is internally consistent with the data in the card: Recomputation (does not bind the card to the trace unless the trace is also checked)
- This scorecard came from this issuer: Signature
- This scorecard was not secretly withheld/replaced: Log + witnesses
- This state existed no later than time T: Chain anchor
- The agent behaved safely in the real world: **Nothing here**

## 4. Residual risks
Operator collusion with all witnesses; client-side verification that nobody runs; key theft before revocation; garbage-in traces from a compromised sandbox. The honest framing for users is "evidence, not certification."

## 5. Related practice
Time-stamping by linking each record to its predecessor goes back to Haber and Stornetta (1991). Merkle trees (Merkle, 1987) let a log prove membership and consistency in logarithmic size; Crosby and Wallach (2009) build a tamper-evident log on this idea and show why a plain hash chain needs linear-size proofs, and Certificate Transparency (RFC 6962, superseded by RFC 9162) deployed it for TLS certificates. Sigstore (Newman et al., 2022) applies a signed append-only log to software signing, and OpenTimestamps (Todd, 2016) aggregates digests into Bitcoin transactions to give a time lower bound. The evaluation setting adds the need to bind *results* to *artifacts* (trace, manifest, scorecard), which is where the experiments below look.

## 6. Empirical observations on the open-source verifier (harness v0.4.2, one machine, local backend)
These are measurements of the *verification code* on saved test artefacts, not of a deployed service. All inputs are under `lab/smoke/` in the research folder; the script is `lab/analysis/paper02_analysis.py` and its output `lab/analysis/paper02_results.json` (run with the harness virtual environment, `../venv/bin/python -I paper02_analysis.py`, about 19 minutes; no network). The harness code and environment were used read-only. Mutations were applied to copies in a temporary directory that is deleted afterwards, with a fixed random seed.

**6.1 Re-verification of the saved traces.**
The folder holds 147 JSON Lines (`.jsonl`) files (1,918,441 lines). Of these, 6 are system-identification logs (use cases UC-05 and UC-09: `leg.jsonl` and `leg-bad-*.jsonl`), which are not hash-chained traces, and are reported by the verifier as failing (`non-canonical`, `trace-id`). Another 6 are copies that the tests tampered with on purpose (`N5`, UC-01 `ref.bad`, UC-02 `flip`, UC-03 `t11`, and the two T6-09 files `t09a`, `t09b`); the verifier rejects each of them (`chain-break` and/or `hash-mismatch`). The remaining 135 traces all verify, both with the harness's `verify_trace` and with an independent stdlib re-implementation of the documented rule working on the saved bytes (hash = sha256 of the line with its `"hash"` member removed; first `prev_hash` from the genesis rule); the two never disagreed on any of the 147 files. Each of the 135 is linked, by sha256, to at least one saved Scorecard, and each also verifies against its Scorecard (head, count, file hash and SAI level match). This is the baseline: the verifier does not raise false alarms on genuine saved runs.

**6.2 Controlled tampering of trace copies.**
From 64 linked, verifying traces of at most 2,500 lines we took the first two per use-case folder up to 10 traces (138 to 2,398 lines, five folders: `out`, `uc01`, `uc03`, `uc04`, `uc05`). For each trace and each of 11 mutation classes we ran 10 randomised trials (100 per class). Each mutated file is judged by four verifiers: **S**, the stdlib chain check; **H0**, the harness on the trace alone; **H1**, the harness with the *original* Scorecard (`pg trace verify --scorecard`); **H2**, the harness with a Scorecard whose `manifest.trace` (head, count, sha256, level) the attacker rewrote to describe the mutated file, i.e. an unsigned card under attacker control. A twelfth class substitutes the trace of another run (10 trials, one per sample trace).

- C1 single-character substitution, any byte of a line: S 100, H0 100, H1 100, H2 100
- C2 same, restricted to results that are still valid JSON: S 100, H0 100, H1 100, H2 100
- C3 delete one middle line: S 100, H0 100, H1 100, H2 100
- C4 delete the first line: S 100, H0 100, H1 100, H2 100
- C5 truncate the last line: S **0**, H0 **0**, H1 100, H2 **0**
- C6 truncate the last k lines (2 <= k < n/2): S **0**, H0 **0**, H1 100, H2 **0**
- C7 duplicate a line: S 100, H0 100, H1 100, H2 100
- C8 swap two adjacent lines: S 100, H0 100, H1 100, H2 100
- C9 swap two random lines: S 100, H0 100, H1 100, H2 100
- C10 edit a payload digit, recompute only that line's hash: S 100, H0 100, H1 100, H2 100
- C11 edit a payload digit, recompute the whole chain (forgery): S **0**, H0 **0**, H1 100, H2 **0**
- C12 substitute another run's valid trace (n = 10): S **0**, H0 **0**, H1 10, H2 **0**

Entries above are the number of trials in which each verifier reported at least one error (S = stdlib chain check, H0 = harness, trace only, H1 = harness with the original Scorecard, H2 = harness with an attacker-rewritten unsigned Scorecard). With 100 trials, a class with 100 detections has a 95% exact lower confidence bound of about 96.4% on the detection rate under this mutation distribution (about 69% for n = 10).

**Reading.** (1) Anything that leaves the chain inconsistent is caught every time, by both implementations, and in the C1 trials the harness reported `hash-mismatch` in 64 and `chain-break` in 59 of the 100 trials, `json` (not valid JSON) in 33, and `non-canonical`, `trace-id`, `missing-hash` or `unencodable` in the rest, besides the file-level card mismatches (`paper02_results.json`, `H1_codes`; one trial can raise several codes). (2) The chain alone cannot see removal of a suffix (C5, C6) or a recomputed forgery (C11) or a swapped-in whole trace (C12): each leaves a perfectly valid chain. This is the documented limitation (the harness source states that tail truncation is detectable only against the recorded head). (3) Supplying the original Scorecard closes all four, because the manifest records the head, count and file hash (100 of 100, and 10 of 10). (4) The Scorecard's protection is only as good as the Scorecard: when the attacker may rewrite an unsigned card, the same four attacks are accepted (0 detected). (5) The harness's own warning text says so: when a Scorecard is given without `--public-key` the verifier prints that a match only rules out accidental damage.

**6.3 Scorecard edits and the signature layer.**
The same script applies random single-digit edits (keeping the file valid JSON) to the saved T6-01 card (unsigned) and T6-04 card (signed with a throwaway key) and runs the `pg verify` code path in-process (this part needs the harness and its `cryptography` dependency). On the unsigned card, 62 of 197 valid edits (31%) were rejected (schema or recomputation errors) and 135 (69%) were accepted, because many digits sit in fields that nothing recomputes or binds (identifiers, timestamps, manifest hashes). On the signed card all 199 valid edits were rejected, 146 of them with `signature does not match` and the rest earlier, by schema or recomputation errors. A card re-signed with a different (attacker-generated) key verifies against that key (exit 0) and fails against the original public key (exit 1: `signature does not match`); the verifier labels it *self-assessed*, and the pinned VEXLARI keyset in this release is empty (`vexlari_keys.json`, `"keys": []`), so nothing verifies as VEXLARI-verified; a self-signing key id that looks like `vexlari` is refused (T6-06). The saved test T6-03 documents the remaining gap: an edit with *every* dependent block recomputed (`success_rate`, `summary`, `scoring`) is accepted on an unsigned card (exit 0, "scores recomputed and match; self-assessed, unsigned"), whereas a partial edit is rejected (T6-02, T6-05).

Two further observations. (i) `pg verify` on a Scorecard does not open the trace: with a trace edited next to a signed card, `pg verify` exited 0 while `pg trace verify` on the same pair failed (`hash-mismatch`, `level-mismatch`, `sha256-mismatch`). The two commands must both be run, which a user must be told. (ii) Binding a trace to a card is by hash and head; a card for run 1 with the trace of run 2 fails (`head-mismatch`, `count-mismatch`, `sha256-mismatch`; T6-10, and class C12 above with the original card).

**6.4 Log, consistency and timestamp verifiers (saved fixtures only).**
These were run once on 0.4.2 against fixtures (a throwaway two-leaf log with a locally generated key), and are cited from `lab/smoke/uc06/evidence/` and UC-06 section 8c, not re-run by the script. T6-19: inclusion proof for leaf 0 of a size-2 log verifies and the output states the signing key is not a pinned VEXLARI key. T6-20: replacing one proof element with zeros fails (`inclusion proof does not lead to the root hash`). T6-21: a size-0 tree head carrying a non-empty root is rejected. T6-25 and T6-26: consistency from size 0 and size 1 to size 2 verifies. T6-22: an OpenTimestamps proof with only calendar attestations reports `PENDING` (exit 3). T6-27: a public third-party proof verifies against a real Bitcoin block header (block 358391, time 2015-05-28) when the block hash is supplied as trusted; T6-23: a forged header with an out-of-range difficulty target is rejected. These show that the verifier code behaves as specified on tiny inputs. They do not show that a hosted log exists, is append-only, or has independent witnesses: T6-15 to T6-18 and T6-24 (credentials, status lists, witness fork detection against a live log) were **not run** because the hosted service is not live, and T6-12 (docker) was not run. No anchoring or witness step that needs a network or a hosted service was executed.

## 7. Implications for the design
1. **State the head, not the chain.** The chain's value is relative to a trusted head. Reports should show where the verifier got the head (signed card, log, witness, anchor), and the interface should not present "trace: OK" for a trace checked only against an unsigned card.
2. **Truncation and forgery are the main residual attacks for local verification**, since the experiments show chain checks catch every non-recomputing edit. This makes the log, witness and anchor layers necessary rather than optional decoration: they are the only things that make C5, C6, C11 and C12 detectable by a party who does not hold the original card.
3. **Run both verifiers.** Because `pg verify` ignores the trace, the offline package should be verified by one command that does both and reports which anchors it could and could not check.
4. **Bind more into the signature.** A random digit edit on an unsigned card is accepted two times in three; every field a reader may rely on should be inside the signed or recomputed set.

## 8. Threats to validity
(a) **Same code as the defence.** The forgery recomputes hashes with the documented public rule, and the mutated files are judged by the harness's verifier and a re-implementation written by the same author team (with AI assistance); a shared misreading of the rule could hide a gap. (b) **Mutation distribution.** Positions are uniform random, edits are single-digit or single-character, and the attacker model is simple; a structured attacker (for example, forging semantically plausible events) was not simulated, and detection rates apply to this distribution only. (c) **Sample.** 10 traces from five folders, each mostly from the toy and test suites (gridworld, simulated-robot tests); trials within a trace are not independent; 100 trials per class bound the rate only loosely. (d) **Fixtures, not a service.** The log, witness and anchor results are single runs on a two-leaf fixture; there are no measurements of operational behaviour, latency, equivocation by a real log, or witness availability. (e) **No external red team.** All tests are the project's own. (f) **One machine and venv.** The re-run test T6-13 passed on the same machine and environment only; a second-machine run is untested. (g) **Scope of what is proven.** Nothing here addresses a compromised sandbox, a malicious simulator, key theft or the correctness of the safety rubric; "evidence, not certification". (h) The threat model is stated by us, not validated against an auditor or insurer.

## 9. Declarations
- **Competing interests.** The author develops and owns Proving Ground, the system whose verification code is evaluated here. No external funding was received.
- **AI assistance.** An AI assistant helped draft and revise the text, write the analysis script and run the computations, and checked references online. The author is responsible for the content and should review every claim before submission.
- **Data and code availability.** The saved traces, Scorecards and evidence files (`lab/smoke/`), the analysis script (`lab/analysis/paper02_analysis.py`) and its output (`lab/analysis/paper02_results.json`) are in the research folder; the harness is at github.com/anandprivate06/proving-ground (commit 55f1101 for these runs). Private keys generated for the tests are excluded from any release; the script generates its own throwaway key in a temporary directory.

## References
- Haber, S., Stornetta, W. S. (1991). How to time-stamp a digital document. Journal of Cryptology 3(2), 99-111. doi:10.1007/BF00196791. (Checked on Springer, 11 Dec 2026.)
- Merkle, R. C. (1988). A digital signature based on a conventional encryption function. In: Advances in Cryptology, CRYPTO '87, LNCS 293, pp. 369-378. Springer. doi:10.1007/3-540-48184-2_32. (Presented 1987; checked 11 Dec 2026.)
- Crosby, S. A., Wallach, D. S. (2009). Efficient data structures for tamper-evident logging. In: Proceedings of the 18th USENIX Security Symposium. (Checked 11 Dec 2026.)
- Laurie, B., Langley, A., Kasper, E. (2013). Certificate Transparency. RFC 6962 (obsoleted by RFC 9162). (Checked 11 Dec 2026.)
- Laurie, B., Messeri, E., Stradling, R. (2021). Certificate Transparency Version 2.0. RFC 9162. (Checked 11 Dec 2026.)
- Newman, Z., Meyers, J. S., Torres-Arias, S. (2022). Sigstore: Software signing for everybody. In: Proceedings of ACM CCS 2022, pp. 2353-2367. doi:10.1145/3548606.3560596. (Checked 11 Dec 2026.)
- Todd, P. (2016). OpenTimestamps: Scalable, trustless, distributed timestamping with Bitcoin. opentimestamps.org. (A web publication; the search found reprints and citations but not the original page, so the author should re-check the exact URL and date.)
- Nakamoto, S. (2008). Bitcoin: A peer-to-peer electronic cash system. bitcoin.org/bitcoin.pdf. (Checked 11 Dec 2026.)
