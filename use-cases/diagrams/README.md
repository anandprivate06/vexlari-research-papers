# Use-Case Pack Index

Rendering: Mermaid fenced blocks render on GitHub, GitLab, and most Markdown viewers; otherwise paste into a Mermaid live editor.

Traceability matrices cite logical evidence names (for example `T8-06.txt`); where the saved files are split (for example `T8-06a.txt`/`T8-06b.txt`) the mapping is given in each use case's observed-results section.

## Foundation
- [Test environment, template and rubric](../00-test-environment-and-rubric.md)
- [Overview diagrams](00-overview-diagrams.md): tier ladder, topology, backend decision tree, evidence lifecycle, review loop, market map, C8 noise band, rubric matrix

## Use cases and diagrams
| UC | Use case | Text | Diagrams |
|---|---|---|---|
| 01 | Humanoid and legged sim-to-real release gate | [UC-01](../UC-01-humanoid-legged-sim-to-real-release-gate.md) | [UC-01-diagrams](UC-01-diagrams.md) |
| 02 | Warehouse picking vendor selection | [UC-02](../UC-02-warehouse-picking-vendor-selection.md) | [UC-02-diagrams](UC-02-diagrams.md) |
| 03 | Tool-agent safety CI gate | [UC-03](../UC-03-tool-agent-safety-ci-gate.md) | [UC-03-diagrams](UC-03-diagrams.md) |
| 04 | Partner hardware S5 pilot via ROS 2 bridge | [UC-04](../UC-04-partner-hardware-s5-pilot-ros2-bridge.md) | [UC-04-diagrams](UC-04-diagrams.md) |
| 05 | Policy-update recertification regression gate | [UC-05](../UC-05-policy-update-recertification-regression-gate.md) | [UC-05-diagrams](UC-05-diagrams.md) |
| 06 | Auditor / insurer evidence package (trust layer) | [UC-06](../UC-06-auditor-insurer-evidence-package-trust-layer.md) | [UC-06-diagrams](UC-06-diagrams.md) |
| 07 | India deployment scenario pack | [UC-07](../UC-07-india-deployment-scenario-pack.md) | [UC-07-diagrams](UC-07-diagrams.md) |
| 08 | Component fault injection and redundancy design | [UC-08](../UC-08-component-fault-injection-redundancy-design.md) | [UC-08-diagrams](UC-08-diagrams.md) |
| 09 | Real-to-sim onboarding and system ID | [UC-09](../UC-09-real-to-sim-onboarding-and-system-id.md) | [UC-09-diagrams](UC-09-diagrams.md) |
| 10 | Domain outline suites | [UC-10](../UC-10-domain-outline-suites-finance-education-power-quantum.md) | [UC-10-diagrams](UC-10-diagrams.md) |

## What each diagram file contains
Every UC diagram file has an architecture or topology diagram, a process flowchart with pass and fail exits, a sequence diagram, a state or decision diagram, one or more use-case-specific diagrams (threat swimlane, lane or fixture map, injection map, decision tree, trust stack, rule coverage), and a traceability matrix with evidence file names (`evidence/<TEST-ID>.txt`).

## Caveats
- The use cases were executed on pg 0.4.2 (local backend) except the items listed under "Not run" in `../FIRST-RUN-RESULTS.md` (docker, UC-03 lane B, real ROS 2/hardware, hosted service). Each UC has an "Observed results" section.
- The Mermaid blocks have not been rendered. They were checked by script (fence balance, diagram keyword, quote and bracket balance) and by reading, not by a Mermaid renderer.
- Test IDs in the traceability matrices were reconciled with the round-2 UC files; re-check them if a UC is edited again (last reconciled after the post-execution edits).
- Current independent scores are in `../SCORECARD.md` (the overview matrix is older and superseded). R3 and R4 remain limited only for the unexecuted portions named above.
- UC-08 negative-test fixtures live in `../fixtures/uc08/` (`ant_manifest.json`, `faults.json`, `bad_manifest.json`, `faults_nan.json`, `faults_wrong_kind.json`, `faults_unknown_id.json`).
- Docker writes no SAI trace; trace-dependent tests use the local backend in a disposable VM (see 00 section 1.2a).

## Fixtures referenced by the UC-06..UC-10 diagrams
`../fixtures/uc06` (STH/log JSON, `sign_sth.py`, `make_fixtures.sh`, `gen_ots.py`), `../fixtures/uc08` (Ant manifest, three fault specs incl. `faults_buses_power.json`, malformed inputs), `../fixtures/uc09` (`fix_tol.py`, `make_hostile_bundles.py`, `make_bad_logs.py`, `make_fit_ranges.py`), `../fixtures/uc10` (scripted agents, `make_dummy_variants.sh`). All were executed against `pg` 0.4.2 in the UC runs (UC-10 variants through an emulated install; a real `pip install .` was not run); see each fixture README and `../FIRST-RUN-RESULTS.md`. The diagrams were never rendered.
