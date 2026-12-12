# Blockchain as a Notary, Not a Database: Token-Free Anchoring for Audit Evidence

**Anand Mishra**, HECOD Blockchain Inc. Correspondence: via issues at https://github.com/anandprivate06/vexlari-research-papers

**Status (12 Dec 2026):** Working draft with a small experimental section. What was run: (i) offline verification, with the open-source Proving Ground v0.4.2 (`pg anchor verify`, local, no network), of one public third-party OpenTimestamps proof (Bitcoin block 358391, 2015) and one constructed pending-only proof, covering a 10-case failure matrix (3 repetitions), exhaustive single-bit-flip fuzzing of the two proofs (5,504 and 800 flips) and 2,000 random wrong digests; (ii) a documented network experiment with a public OpenTimestamps calendar (3 submissions of random digests, one session) and a public block explorer (one block-header lookup); (iii) composition of evidence-package sizes from measured component sizes (Merkle-proof sizes from paper 02, experiments/02, and the size of a 2015 example OpenTimestamps proof; not an end-to-end verified package). The "offline" property of the verifier rests on its documentation and source inspection and was not enforced by a network namespace (`unshare` was not permitted on this machine). All on one machine (Linux 7.0.0-1020-azure, 8 vCPU, Python 3.12.3). What was **not** run: a complete create-then-confirm cycle (the three calendar proofs were still pending when last checked, about 16 minutes after submission, so no freshly created proof was verified against Bitcoin), a verification against our own Bitcoin node, measurements of transaction fees, confirmation latency or calendar availability over time, any alternative chain or layer-2 system, and any comparison with other timestamping services. Numbers below are for these inputs only. The original draft is kept at `experiments/05/original-05-20261212.md`.

## Abstract
Many enterprise "blockchain" projects store data on-chain at high cost and low benefit. A narrower and more defensible use is *anchoring*: periodically committing a single hash (e.g., a Merkle root) to a public chain so that anyone can later check that the hash existed no later than a given block. We describe the pattern, a cost model, what it proves, and where it is overclaimed, and we test the verification side with real artefacts. In our runs, the verifier reported "verified" only for the correct digest, header and independently supplied block hash (1 of 10 matrix cases); every other case, including a header supplied without a trusted block hash, was reported as unverified or pending (exit code 3) or was an error (exit code 1). Of 5,504 single-bit changes to a real 688-byte proof, 5,482 were rejected; the 22 that were still reported as verified (all in the last 3 bytes or one byte at which the operand equals the running value) left the verified block hash and time unchanged, and 21 changed only the block height claimed by the proof, a field the header does not authenticate. A pending proof carries no Bitcoin evidence, and 189 of 800 bit flips of one were still accepted as pending. One public calendar server (alice.btc.calendar.opentimestamps.org) accepted all three random digests we submitted and returned pending proofs of 237 to 272 bytes; none was confirmed in Bitcoin when we last checked, about 16 minutes after submission.

## 1. Pattern
1. Collect records (scorecards, logs, model artefacts) into an append-only Merkle tree.
2. Periodically compute the root.
3. Commit the root to a public chain, either by a transaction or via an aggregation service such as OpenTimestamps, which merges many digests into a Merkle tree and commits its tip in a single Bitcoin transaction (Todd, 2016).
4. Later, produce a Merkle inclusion proof plus the chain proof to show a record existed by time T.

Only 32 bytes per anchor are supplied by the operator; the data stays private. With an aggregation service the operator does not need to hold cryptocurrency or run a node *to create* a timestamp (Todd, 2016); *verifying* against Bitcoin, however, needs block data from a node or from a source the verifier chooses to trust (Section 6.4).

## 2. Cost and scalability
The data the operator publishes is O(1) per anchor regardless of record count (32 bytes), versus O(n) for storing records. The evidence a verifier needs grows only logarithmically in the number of records: a package composed from measured component sizes (Section 6.5: the Merkle inclusion proof from experiment 02 plus a 2015 example OpenTimestamps proof, block header and trusted hash; not an end-to-end verified package, and the OpenTimestamps proof is not for that Merkle root) would be 1,126 bytes for 10 records and 2,018 bytes for 100,000 records. We did **not** measure transaction fees, calendar capacity or confirmation latency, so no fee or latency figure is claimed. Confirmation is not instantaneous: a calendar returned a pending proof within about 1.2 seconds, but the calendar answered "Pending confirmation in Bitcoin blockchain" at submission and up to about 16 minutes later; we did not observe a confirmation and observed the proofs for only that long. Whether acceptable for audit (rather than real-time control) is a design judgement and depends on the confirmation latency in the deployment, which should be measured [VALIDATE]. Layer-2 or alternative chains might reduce fees but add trust assumptions about the layer's sequencer or validators; this is an argument, not something tested here [VALIDATE].

## 3. What anchoring proves
- **Proves:** this exact hash was committed no later than the block time; later alteration of the record would change the hash. In our verifier the stated bound is "existed by" the block time, and the verifier itself notes that it proves existence, not correctness.
- **Does not prove:** the record is true, complete, or honestly produced; that no *other* conflicting root was anchored elsewhere (equivocation) unless the log is also publicly consistency-checked; that the block is on the best Bitcoin chain, unless the verifier obtains the block hash from a trusted source (the tool we used does not check this itself).
This is the same lineage as Haber and Stornetta's (1991) time-stamping, which proposes linking time-stamp requests together and distributing trust so that no single time-stamping service must be believed; a public chain here plays the role of the widely witnessed, hard-to-rewrite record. (We did not re-read the 1991 text in full for this draft; the characterisation follows its title and the secondary descriptions we checked.) (Secondary sources report that Surety, the service Haber and Stornetta founded, published a weekly digest in the New York Times; we did not verify this against a primary source and do not rely on it.)

## 4. Common overclaims
"Immutable" (the chain is, your off-chain data is not); "decentralised trust" (verification still depends on tools and clients people actually use, and in our runs on a block hash obtained from a node or explorer); "verified" (hash existence is not validity). Claims should state the guarantee as a timestamp bound: "this digest existed no later than the Bitcoin block with hash H (time T), where H was obtained from source S".

## 5. Design guidance
- Keep data off-chain; anchor hashes only.
- Prefer a public chain with strong economic security for timestamp purposes; avoid creating a bespoke token. (Design argument; not tested.)
- Combine with a transparency log for consistency proofs and a public witness for equivocation detection (paper 02 measures the log side).
- Document how a third party verifies without contacting the operator, and which input they must obtain independently (the trusted block hash; Section 6.4).
- Distinguish "pending" from "anchored" in every report: a pending proof contains no Bitcoin evidence (Section 6.3).
- Report the block height only as a claim of the proof unless the verifier checks it against its own chain data.
- Plan for chain-cryptography changes (see paper 09 of this series).

## 6. Experimental results
All scripts, exact commands, raw outputs and sha256 sums are in `experiments/05/` (`results.md` is the index). The verifier is `pg anchor verify` from Proving Ground 0.4.2 (local, offline; inspection of its source shows no network imports; the tool documentation states it never fetches; this is not enforced by a network namespace, because `unshare` was not permitted on this machine, so the offline property rests on documentation and source inspection). Inputs: the example proof `hello-world.txt.ots` from the opentimestamps-client repository as bundled in the Proving Ground tests (public third-party artefact, anchored in Bitcoin block 358391), the header of that block (80 bytes), the block hash recorded in the use-case pack, and a constructed pending-only proof.

**6.1 Proof anatomy.** The real proof is 688 bytes: a SHA-256 file-hash operation, a single path of 38 operations (hash, append and prepend steps), and one attestation, `BitcoinBlockHeaderAttestation(358391)`. The verification inputs besides the proof are the digest (32 bytes), the 80-byte block header and a 32-byte trusted block hash.

**6.2 Failure matrix (3 repetitions; exit codes identical in all).**

| Case | Exit | Result |
|---|---|---|
| Digest only, no header | 3 | UNVERIFIED (no block header supplied); proof claims height 358391 |
| Real header and trusted block hash | 0 | VERIFIED (block time 2015-05-28T15:41:18Z) |
| Real header, no trusted block hash | 3 | UNVERIFIED (header not authenticated) |
| Real header, trusted hash with one bit changed | 1 | error: expected hash matches no supplied header |
| Wrong digest | 1 | error: proof is for a different digest |
| One hex digit changed in the header's Merkle-root field | 1 | error: header does not meet its proof-of-work target |
| Forged easy-difficulty header | 1 | error: difficulty target outside the mainnet range |
| Pending-only proof | 3 | PENDING |
| Proof truncated to half | 1 | error: malformed proof |
| One bit flipped mid-proof | 1 | error: header matches no attestation |

Wall time per CLI call was 0.2 to 0.4 s, essentially interpreter start-up (in-process verification took a median of 205 microseconds over 9 batches of 200).

**6.3 Fuzzing.** Flipping each of the 5,504 bits of the real proof in turn (with the correct digest, header and trusted hash): 5,482 produced an error and 22 were still reported verified (identical in three repetitions). All 22 report the same trusted block hash and the same block time. Twenty-one are in the last three bytes, which encode the block height of the attestation (the claimed height changed, e.g. to 96,247 or 882,679); the tool's documentation states that the height is not proven by the header. One flip (byte 603) turns an append into a prepend at a step where the running value equals the operand, which does not change the result. A **pending** proof (100 bytes) is different: 189 of 800 bit flips were still accepted as pending, 611 were rejected; a pending proof by itself offers no Bitcoin-based evidence. Against the real proof, header and trusted hash, 2,000 random 32-byte digests were all rejected (0 verified). These tests are about the parsing and checking of one proof; they are not a security proof of the format.

**6.4 What needs what.** The verifier needs, besides the proof and digest: an 80-byte block header, and a block hash from a source the verifier trusts; with only the first it reports UNVERIFIED (exit 3). To exercise this, we looked up block 358391 on a public explorer (blockstream.info; the request contained only the public block height): the returned hash equalled the hash recorded in the use-case pack and the returned header equalled the bundled header (byte for byte). The explorer therefore acted as the "trusted source" for this one block; we did not test our own full node. Creating a timestamp needs only a calendar server (no Bitcoin node); upgrading a pending proof to a Bitcoin proof needs the calendar to have committed the digest in a Bitcoin transaction, which is the step we could not complete within the session.

**6.5 Calendar submission (network; sent only random digests).** We submitted three SHA-256 digests of fresh random 32-byte values to `alice.btc.calendar.opentimestamps.org` (the request body was the 32-byte digest; every request is logged in `experiments/05/raw/e5_network_log.jsonl`). All three returned HTTP 200 in 0.6 to 1.2 s with 172 or 207 response bytes (proof files of 237 and 272 bytes), each with one pending attestation naming the calendar; `pg anchor verify` reported PENDING (exit 3) for all three. Requesting the upgrade immediately and at about 9, 15 and 16 minutes after submission returned HTTP 404 "Pending confirmation in Bitcoin blockchain" every time (12 requests; the last check was about 16 minutes after submission, so this says nothing about typical confirmation times). Combining the Merkle proof sizes of paper 02 with the size of the 2015 example proof gives the following composed (not end-to-end verified) package sizes; the OpenTimestamps proof in them is not for the Merkle root of those logs:

| Records N | Merkle inclusion proof (JSON, bytes) | OpenTimestamps proof (bytes) | Header + trusted hash | Total bytes | On-chain bytes supplied per anchor |
|---|---|---|---|---|---|
| 10 | 326 | 688 | 80 + 32 | 1,126 | 32 |
| 100 | 532 | 688 | 80 + 32 | 1,332 | 32 |
| 1,000 | 738 | 688 | 80 + 32 | 1,538 | 32 |
| 10,000 | 1,012 | 688 | 80 + 32 | 1,812 | 32 |
| 100,000 | 1,218 | 688 | 80 + 32 | 2,018 | 32 |

The 688 bytes is the size of one 2015 example proof (38 operations); the size of a current proof depends on the aggregation depth of the calendar and was not measured for a confirmed proof.

## 7. Validation programme
- **Done (this draft):** offline failure matrix, bit-flip and wrong-digest tests, explorer cross-check of one header, three pending calendar submissions.
- **To do [VALIDATE]:** (1) wait for confirmation of calendar proofs, upgrade them, verify with a header from a self-run Bitcoin node, and record latency and final proof size over many submissions and several calendars; (2) check behaviour when a calendar is unreachable or returns errors; (3) end-to-end test of anchoring a signed tree head and then verifying an inclusion proof plus anchor with a third party who has no operator access; (4) cost per anchor for an operator running its own calendar or transactions; (5) comparison with RFC 3161 timestamping authorities; (6) behaviour under a chain reorganisation.

## 8. Threats to validity
(a) One public example proof and one constructed pending proof: results on proof structure do not generalise to current proofs. (b) The verifier tested is a single implementation (the project's own, by the same author), with an independent library (python-opentimestamps) used only for parsing; no second independent verifier was run. (c) Trusted block hash and header for the one block were checked against one explorer; this is a convenience check, not an independent chain validation. (d) The network experiment is one session, one calendar, three submissions; availability, latency and fees over time are unknown. (e) Timing numbers come from one machine, and some runs overlapped with an unrelated CPU-heavy job, so only the order of magnitude is reported. (f) No red team and no adversary with the ability to mine or reorganise blocks. (g) The pattern is described for audit evidence; its legal or regulatory value is not examined and nothing here is a compliance or certification claim.

## 9. Data and code availability
Repository: https://github.com/anandprivate06/vexlari-research-papers, paths `experiments/05/` (scripts `e5_anchor.py`, `e5_network.py`, `stats.py`; raw outputs in `raw/`; tables in `results_tables.md`; index in `results.md`; sha256 sums in `SHA256SUMS`) and `experiments/02/` (Merkle proof sizes). Harness: Proving Ground 0.4.2, commit 55f11016e9aff6f36aef079158f059c5bc20f76d (https://github.com/anandprivate06/proving-ground). The example proof is third-party data from the opentimestamps-client repository (LGPL-3.0-or-later). Throwaway keys are not included. Traces and other large artefacts are not stored in git because of size; they are published as the release asset `evidence-traces-2026-12-12.tar.gz` of the repository https://github.com/anandprivate06/vexlari-research-papers (tag `evidence-traces-2026-12-12`, extract at repository root); `experiments/05/SHA256SUMS` lists them.

## Declarations

- **Author and affiliation.** Anand Mishra, HECOD Blockchain Inc. There are no other authors. The AI assistant named below is a tool and is not listed as an author.
- **Competing interests.** The author develops and owns VEXLARI Proving Ground, the system analysed in this paper, and is affiliated with HECOD Blockchain Inc. No external funding was received.
- **AI assistance.** Claude (Anthropic) was used to draft and revise the text, to write the analysis and experiment scripts and to run them, and to look up and check references. The author is responsible for the content and has reviewed it. Experiment outputs, scripts and commands are in the repository named under Data and code availability.
- **Ethics.** No human participants, personal data or real robots were involved. All experiments were run in simulation or on synthetic data on one cloud VM.
- **Licence.** Text: CC BY 4.0. Code: Apache-2.0. See `LICENSE-NOTICE.md`.

## References
- Haber, S., Stornetta, W. S. (1991). How to time-stamp a digital document. Journal of Cryptology 3(2), 99-111. doi:10.1007/BF00196791.
- Nakamoto, S. (2008). Bitcoin: A peer-to-peer electronic cash system. https://bitcoin.org/bitcoin.pdf.
- Todd, P. (2016). OpenTimestamps: Scalable, Trust-Minimized, Distributed Timestamping with Bitcoin. Blog post, 15 September 2016. https://petertodd.org/2016/opentimestamps-announcement. Project site: https://opentimestamps.org.
