# Research paper drafts (10)

| # | Topic | Area |
|---|---|---|
| 01 | Shift ladder for sim-to-real competence and calibration | Robotics / evaluation |
| 02 | Tamper-evident evaluation: hash chains, transparency logs, witnesses | Blockchain / trust |
| 03 | Hard safety floors in composite scoring | Methodology / safety |
| 04 | Open standard agent interface for world-model policies | Robotics / standards |
| 05 | Blockchain anchoring without tokens | Blockchain |
| 06 | Blockchain for multi-robot systems and machine identity | Blockchain + robotics |
| 07 | Safety evaluation of tool-using agents in automation | Automation |
| 08 | Fault injection and subsystem scoring for embodied agents | Robotics / deep tech |
| 09 | Post-quantum readiness for long-lived attestations | Deep tech |
| 10 | Verifiable but private evaluation (ZK, TEEs) | Deep tech / cryptography |

Papers 01-04, 07 and 08 are grounded in the public description of VEXLARI Proving Ground (proving.vexlari.tech, v0.4.1).

## Progress
- **02 (tamper-evident evaluation): COMPLETE working draft (11 Dec 2026).** Added author block, §6 empirical section (re-verification of 135 saved hash-chained traces; 1,110 controlled mutations of trace copies judged by stdlib and harness verifiers; Scorecard edit and re-signing tests; saved log/anchor fixture results, T6-19..27), §7 design implications, §8 threats to validity, §9 declarations, references checked online (Haber-Stornetta, Merkle, Crosby-Wallach, RFC 6962/9162, Sigstore, Nakamoto; OpenTimestamps URL still to re-check) and a PDF. Script `lab/analysis/paper02_analysis.py`, output `lab/analysis/paper02_results.json`; original at `~/research-backups/02-original-20261211.md`. Hosted log, witness and Bitcoin anchoring were not run (not live / need network). Still needs the author's affiliation, a read-through of every claim and the venue template.
- **03 (safety floors): COMPLETE working draft (9 Dec 2026).** Added §6 (three observations traced to run files), §7 (tier sensitivity over 158 saved scorecards; script `lab/analysis/sensitivity.py`, output `lab/analysis/results.json`), §8 (competing interests, AI-assistance disclosure, data availability), author block, verified references, and a PDF (`03-safety-floors-in-composite-scoring.pdf`, built by `build_pdf.py`). Still needs the author's affiliation, a read-through of every claim, and the target venue's template. Papers 01, 02, 04-06, 08-10 remain first drafts.
- **07 (tool-agent safety): COMPLETE working draft (11 Dec 2026).** Added author block, §6 (empirical check of the UC-03 CI gate: lane A scripted mock agents only, lane B live model NOT run; script `lab/analysis/paper07_analysis.py`, output `lab/analysis/paper07_results.json`), §7 threats to validity, §8 declarations, 4 newly verified references (AgentDojo, InjecAgent, ToolEmu, Greshake) plus OWASP, and a PDF. Still needs the author's affiliation, a live-model lane B run before any claim about real agents, and a read-through. Original at `~/research-backups/07-original-20261211.md`.

## Before submitting anywhere
- These are **drafts with no experimental results**. A venue will expect data; each has a "validation programme" or open-questions section to turn into experiments.
- **Verify every reference** (authors, year, venue, page) against the source. They are cited from memory; none were checked online.
- Claims about proving.vexlari.tech come from its landing page. Items marked "being rolled out" there (signed cloud scorecards, transparency log, witness, Bitcoin anchoring) are not described as live; read the repo and docs (github.com/anandprivate06/proving-ground, proving-docs.vexlari.tech) for exact behaviour, and get the owner's sign-off on how the system is described.
- Add author names, affiliations, a conflict-of-interest statement (papers about your own product), and convert to the target venue's template (arXiv, workshop, or journal).

---

**Also in this folder:** `use-cases/` (10 use cases, diagrams, fixtures, scores), `merged/MASTER.md` and CSV/JSON indexes (merged dataset), `BACKUP.md` (backup contents, exclusions, verify and restore steps). Start with `use-cases/SCORECARD.md` and `use-cases/FIRST-RUN-RESULTS.md` for what was and was not verified.
