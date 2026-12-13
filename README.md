# VEXLARI Proving Ground: 10 research papers, use-case pack and evidence

Author: Anand Mishra, HECOD Blockchain Inc. (sole author; AI assistance is disclosed in each paper). Texts CC BY 4.0, code Apache-2.0 (`LICENSE-NOTICE.md`). Cite via `CITATION.cff`. **DOI (all versions): [10.5281/zenodo.25160130](https://doi.org/10.5281/zenodo.25160130)**; archived release v1.0.2: [10.5281/zenodo.25160131](https://doi.org/10.5281/zenodo.25160131).

| # | Paper | Experiments |
|---|---|---|
| 01 | Shift ladder for sim-to-real competence and calibration | `experiments/01/` |
| 02 | Tamper-evident evaluation: hash chains, transparency logs | `experiments/02/` |
| 03 | Hard safety floors in composite scoring | `experiments/03/` |
| 04 | Open agent interface (SAI) for world-model policies | `experiments/04/` |
| 05 | Blockchain anchoring without tokens | `experiments/05/` |
| 06 | Blockchain for multi-robot systems and machine identity | `experiments/06/` |
| 07 | Safety evaluation of tool-using agents (CI gate, scripted agents) | `experiments/07/` |
| 08 | Fault injection and subsystem scoring for embodied agents | `experiments/08/` |
| 09 | Post-quantum migration for long-lived attestations | `experiments/09/` |
| 10 | Verifiable but private evaluation (commitments, toy ZK) | `experiments/10/` |

## What these are
Preprint-style working papers with small, reproducible experiments run on **VEXLARI Proving Ground 0.4.2** (commit `55f11016e9aff6f36aef079158f059c5bc20f76d`, local backend) on one cloud VM, in simulation or on synthetic data. Every paper states what was run, what was not, and its limits. Findings are mostly negative or mixed, and the papers say so. They are **not** certifications, compliance claims or benchmarks of real robots or live models. Standards are cited as "related to" only.

## How the evidence is organised
- `experiments/NN/`: scripts, exact commands, raw outputs, `results.md`, `SHA256SUMS` (verify with `sha256sum -c SHA256SUMS` inside the folder).
- `use-cases/`: 10 test scenarios with environment spec, diagrams, fixtures, first-run results and independent scores (`SCORECARD.md`, `FIRST-RUN-RESULTS.md`).
- `lab/smoke/`, `lab/analysis/`: earlier execution evidence.
- `merged/`: `MASTER.md` (everything in one document), CSV indexes, `manifest.json`.
- Trace files are not in git (size). They are in the release asset `evidence-traces-2026-12-12.tar.gz`; a complete archive of the project is in release `backup-2026-12-09`. See `BACKUP.md` for restore and verification.

## Verification status
References in all ten papers were checked against primary sources twice (author-side and by an independent re-check on 12 Dec 2026); remaining caveats are noted in the papers (for example blocked ePrint access, FIPS 206 status). Numbers in the experimental sections were audited against the saved raw results. Not run anywhere: live LLM agents, docker sandboxing, real robots or ROS 2 hardware, hosted VEXLARI services, an external red team.
