# Use-case pack: independent review scores

Scores come from fresh reviewers who read each file against `00-test-environment-and-rubric.md`, checked claims against the upstream repo docs and source and against the saved evidence from the execution runs, and could not edit. The author did not score. Seven review rounds were run; this is the **latest independent score per file**, and the last two rounds were run on the post-execution files.

**Execution status:** the scenarios that can run on a single Linux VM with the local backend were executed on `pg` 0.4.2 (see `FIRST-RUN-RESULTS.md`). R3 (testability) and R4 (environment fit) are limited only by the portions never executed: docker lanes, UC-03 lane B (live model), real ROS 2 or hardware, the hosted VEXLARI service, a real `pip install` of the UC-10 variants, and human review records. Those are labelled as not run in each file.

| UC | R1 | R2 | R3 | R4 | R5 | R6 | Status |
|---|---|---|---|---|---|---|---|
| 01 Humanoid release gate | 10 | 9 | 9 | 9 | 9 | 9 | all ≥ 9 (last review); polish applied after |
| 02 Warehouse vendor selection | 10 | 9 | 9 | 9 | 9 | 9 | all ≥ 9 (last review); polish applied after |
| 03 Tool-agent CI gate | 10 | 9 | 9 | 9 | 9 | 10 | all ≥ 9 (last review) |
| 04 S5 pilot, ROS 2 bridge | 10 | 9 | 9 | 9 | 9 | 10 | all ≥ 9 (last review) |
| 05 Recert regression gate | 10 | 9 | 9 | 9 | 9 | 9 | all ≥ 9 (last review); polish applied after |
| 06 Auditor / insurer trust layer | 10 | 9 | 9 | 9 | 9 | 9 | all ≥ 9 (last review) |
| 07 India scenario pack | 10 | 9 | 9 | 9 | 9 | 10 | all ≥ 9 (last review) |
| 08 Fault injection / redundancy | 10 | 9 | 9 | 9 | 9 | 9 | all ≥ 9 (second independent review, after R4/R5 fixes); minor wording fixes applied after |
| 09 Real-to-sim and sysid | 10 | 9 | 9 | 9 | 9 | 9 | all ≥ 9 (last review); evidence-name polish applied after |
| 10 Domain outline suites | 10 | 9 | 9 | 9 | 9 | 9 | all ≥ 9 (last review); evidence-name polish applied after |

**Summary:** all 10 files have an all-≥ 9 independent score (UC-08 via a second review after its R4/R5 fixes). "Polish applied after" means non-scoring wording or evidence-name fixes the reviewers listed as optional.

## What a 9 does and does not mean
- It means the document is complete, matches upstream docs and source, has concrete fixtures and pass rules, records what was actually observed, and says what is unvalidated.
- It does **not** certify the product. Observations come from one machine and mostly one seed; they show the evaluation pipeline behaves as documented, not benchmark values.
- Cells scored 9 rather than 10 on R3/R4 reflect the portions not executed (above).
- The 65 Mermaid blocks were checked by script and by reading and were **never rendered**.
- Some evidence filenames cited in tables are logical names; split or differently named files are mapped in each use case's observed-results section. A few cited names (for example TC-01-01, or T6-12) are not saved because the test was docker-blocked or the output lives in the cards.
- Where the author's earlier predictions were wrong, execution corrected them (examples: UC-06 T6-07 procedure, UC-05 `pg recert` exit code on regression, UC-02 `container_image` absent on local cards, UC-01 raw agent exceptions abort the run). See `FIRST-RUN-RESULTS.md`.
- `diagrams/00-overview-diagrams.md` does not carry a score matrix; this file is the single place for scores.
