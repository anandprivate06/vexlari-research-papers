# Blockchain as a Notary, Not a Database: Token-Free Anchoring for Audit Evidence

**Status:** Draft technology/position paper.

## Abstract
Many enterprise "blockchain" projects store data on-chain at high cost and low benefit. A narrower and more defensible use is *anchoring*: periodically committing a single hash (e.g., a Merkle root) to a public chain to obtain an independent, tamper-resistant timestamp. We describe the pattern, its cost model, what it proves, and where it is overclaimed.

## 1. Pattern
1. Collect records (scorecards, logs, model artefacts) into an append-only Merkle tree.
2. Periodically compute the root.
3. Commit the root to a public chain, either by a transaction or via an aggregation service such as OpenTimestamps, which batches many hashes into one Bitcoin transaction.
4. Later, produce a Merkle inclusion proof plus the chain proof to show a record existed by time T.

Only 32 bytes per period go on-chain; the data stays private. Aggregation services mean the operator need not hold cryptocurrency or run a node.

## 2. Cost and scalability
On-chain cost is O(1) per anchor regardless of record count, versus O(n) for storing records. Latency is bounded by block confirmation (minutes to hours), acceptable for audit, not for real-time control. Layer-2 or alternative chains can reduce fees but add trust assumptions about the layer's sequencer or validators.

## 3. What anchoring proves
- **Proves:** this exact hash was committed no later than the block time; later alteration of the record would change the hash.
- **Does not prove:** the record is true, complete, or honestly produced; that no *other* conflicting root was anchored elsewhere (equivocation) unless the log is also publicly consistent-checked.
This is the same lineage as Haber–Stornetta timestamping (1991), with a public chain replacing a newspaper-style publication.

## 4. Common overclaims
"Immutable" (the chain is, your off-chain data is not); "decentralised trust" (verification still depends on tools and clients people actually use); "verified" (hash existence ≠ validity). Claims should state the guarantee as a timestamp bound.

## 5. Design guidance
- Keep data off-chain; anchor hashes only.
- Prefer a public chain with strong economic security for timestamp purposes; avoid creating a bespoke token.
- Combine with a transparency log for consistency proofs and a public witness for equivocation detection.
- Document how a third party verifies without contacting the operator.
- Plan for chain-cryptography changes (see paper 09).

## References
- Haber, S., Stornetta, W. S. (1991). How to time-stamp a digital document. J. Cryptology.
- Nakamoto, S. (2008). Bitcoin: A peer-to-peer electronic cash system.
- Todd, P. (2016). OpenTimestamps: Scalable, trust-minimized, distributed timestamping with Bitcoin.
