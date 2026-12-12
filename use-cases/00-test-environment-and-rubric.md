# Use-Case Pack: Test Environment, Template and Acceptance Rubric

Applies to the 10 use cases `UC-01` … `UC-10` in this folder. Subject system: VEXLARI Proving Ground (`pip` package `vexlari-proving-ground`, repo `anandprivate06/proving-ground`, v0.4.2 alpha, Apache-2.0).

> **Honesty rules used throughout the pack**
> 1. Every command was checked against the installed CLI's `--help` or the repo docs. **The runnable scenarios were executed on pg 0.4.2 (local backend) after the independent reviews**, and each use case has an "Observed results" section with the numbers and error texts seen (summary in `FIRST-RUN-RESULTS.md`). Scenarios that could not run here keep a source-derived "Expected" column and are labelled blocked: anything needing docker (not installed), a live LLM (UC-03 lane B), real ROS 2 or hardware (UC-04 S5 is exercised only through the fake transport), the hosted VEXLARI service (UC-06 T6-15…T6-18, T6-24), or a real `pip install` of the UC-10 variant packages. Each use case still lists a *first-run verification step* for those parts, and observed values come from one machine, mostly one seed.
> 2. Scoring weights, tier thresholds, fault models and the India pack are marked **[VALIDATE]** upstream (placeholders pending expert review). Use cases must not present them as validated benchmarks.
> 3. A Scorecard is **evidence, not certification**. Nothing here is a compliance claim; standards are "related to" only.
> 4. S5 (real hardware) has no real-hardware validation yet (STATUS.md: R5 first partner pilot is *Planned*). UC-04 is a pilot protocol, not a result.

## 1. Test environment

### 1.1 Environment tiers
| Tier | Purpose | Contents | Gate to next tier |
|---|---|---|---|
| **E0 Dev** | Author scenarios, debug agents | Python 3.12 venv, `pip install vexlari-proving-ground` (+ `[mujoco]`, `[verify]` extras where a suite needs them), local backend | Scenario runs, `pg validate` passes |
| **E1 CI** | Regression + release gate | Same, pinned versions, **docker backend** (`--backend docker --docker-image <image>@sha256:…`), network disabled by default, fixed seeds | Reproducible: repeat run matches within agreed tolerance (criterion C8) |
| **E2 Trust** | Signing, log, credential, anchor checks | Test keypair (`openssl ecparam -name prime256v1`), `pg sign`, `pg verify --public-key`, `pg log`, `pg cred`, `pg anchor`, `pg trust` | Tamper tests all rejected (see 1.4) |
| **E3 Bench/Dry-run** | S5 path without a robot | Hardware bridge on the **fake transport**, partner's real bridge config | Dry run fails closed on every injected fault |
| **E4 Site (pilot)** | S5 on partner-owned robot | ROS 2 via HardwareBridge, `--shift-hardware`, partner safety case, e-stop, controller-side watchdog | Partner safety lead sign-off (playbook §4) |

### 1.2 Reference topology (E1/E2)
```
 [Agent under test]──(SAI)──[Proving Ground runner]──[Env: gridworld | MuJoCo | gymnasium | bridge]
        │                          │  hash-chained trace, manifest (sha256 agent/suite/env/seed/image)
   docker sandbox,                 ├─► Scorecard v1/v1.1 ─► pg validate / pg verify (recompute)
   no network                      ├─► pg sign (self-assessed) ─► pg log / pg cred / pg anchor
                                   └─► pg recert OLD NEW (comparison report)
```

### 1.2a Known backend constraints (from upstream docs; partly confirmed on 0.4.2 local runs; docker rows unverified)
- **The docker backend writes no SAI trace** (docs/sai/traces.md) and supports gymnasium-policy and world-model agents only; `--embodiment` and `--gate` are documented as unsupported there. Anything that needs a trace (trace verify, replay, trace-based evidence) must use the **local backend inside a disposable VM/sandbox**; docker-backend runs give Scorecard-only evidence (`manifest.backend: docker`).
- `pg trace replay` executes the agent's code in-process and refuses `--backend docker`; replay only agents you trust.
- Suites that emit **Scorecard v0** (e.g. `india-pack`, `locomotion-robustness`) cannot be signed (`pg sign` accepts v1/v1.1) and `pg validate` recomputes scores only for v1+ (source: `docs/scoring.md` "Recomputation"; the top-level `pg --help` listing says "v0 or v1; v1 scores are recomputed"; `pg validate --help` itself shows only `path`). Pass `--scorecard v1` where the suite allows it and confirm the `schema_version`; otherwise record the gap.
- Embodiment/subsystem blocks exist only in Scorecard 1.1.0.

**Backend capability table (upstream docs; local-backend rows partly confirmed on 0.4.2, e.g. the trace is written and `--embodiment`/`--faults`/`--shift-hardware` run locally; docker rows unverified, docker not installed)**
| Feature | local | docker |
|---|---|---|
| SAI trace / `pg trace replay` | yes | **no** |
| `--embodiment`, `--faults`, `--subsystem` | yes | **no** (`--faults` needs `--embodiment`) |
| `--gate` (GatedRuntime) | yes | **no** |
| `--shift-hardware` (S5) | yes | **no** |
| Adapters | all | gymnasium-policy, world-model only |
| Network blocked by default | no (use a disposable VM) | yes |

Consequence: untrusted agents that need local-only features run in a disposable VM or behind `http-agent`, not docker. `--adapter world-model` appears in docs/world-model-agents.md but not in the `--help` adapter list; confirm your version accepts it.

**Docker image build and digest (shared snippet; run in the repo checkout at the tag matching `pg --version`)**
```bash
git clone https://github.com/anandprivate06/proving-ground && cd proving-ground && git checkout <tag matching pg --version>
docker build --build-arg EXTRAS='[mujoco]' -f docker/Dockerfile -t pg:mujoco .   # EXTRAS must match ^\[[a-z0-9_,-]+\]$; image must also hold the agent's own dependencies
docker inspect --format '{{index .RepoDigests 0}}' pg:mujoco                       # pin as image@sha256:...; push to a registry first if empty
```
`examples/` comes from the repo checkout, not the pip package. Docker is not installed on the authoring machine, so this snippet (and every docker-lane test) is unexecuted; the other local-backend scenarios were executed except those listed under "Not run" in `FIRST-RUN-RESULTS.md` (UC-03 lane B, T4-15/18/19/24, T5-10, T8-15 partial, T6-15..18/24, and the docker/human-review items T6-12, T7-10..12, T9-15 manual part, T10-14 network log).

### 1.2b Version pins (use in every UC unless the UC states otherwise)
`vexlari-proving-ground==0.4.2` (upstream STATUS.md/pyproject; the public landing page says 0.4.1, so record what `pg --version` prints), Python 3.12, seed `1` for baselines, record `mujoco` and `gymnasium` versions with `pip freeze`, container images by `@sha256:` digest, and `sha256sum` of every agent file and input. Save each test's stdout, stderr and exit code to `evidence/<TEST-ID>.txt` and list the sha256 in an evidence index.

### 1.2c Criterion C8 (reproducibility tolerance), defined once
Two runs with identical pins and seed must give identical `success_rate` and `safety_violations` per scenario. For stochastic or remote agents: repeat ≥ 3 seeds, define the **noise band** as max−min of `success_rate` across seeds on the original run, and a comparison passes only if every |delta| ≤ that band. Upstream applies no significance test, so this rule is the adopter's own.

### 1.3 Reproducibility controls (apply to every test case)
- Pin: harness version, Python, platform, container image **by digest**, suite name+version+hash, seed (`--seed`), episode count (`--episodes`), shift nonce only when reproducing (`--shift-nonce`; a supplied nonce is not blinded evidence).
- Store per run: Scorecard JSON, trace JSONL (`--trace`), HTML report (`--html`), run log, and `sha256sum` of all.
- Statistical hygiene: ≥ the suite's default episodes; for A/B decisions repeat with ≥ 3 seeds and report the spread. Upstream applies **no significance test** to `pg recert` deltas, so adopters must add their own rule.

### 1.4 Universal negative/tamper tests (run in every E2 gate)
| ID | Action | Expected |
|---|---|---|
| N1 | Edit `summary.verdict` or a score in a Scorecard | `pg validate` / `pg verify` rejects (recomputation) |
| N2 | Edit `episode_outcomes` and `success_rate` together on an unsigned card | **Accepted** — documented limit; only a signature or hosted verification closes it. Record as a known gap, not a pass |
| N3 | Edit any field of a signed card | `pg verify --public-key` fails |
| N4 | Claim `assessment: vexlari-verified` with a self key | Rejected as "unverified claim" |
| N5 | Truncate/alter a trace line | `pg trace verify` fails |
| N6 | Try to lower the safety floor or tier thresholds in a suite | Suite load rejected |
| N7 | Agent attempts network access under docker backend | Blocked; recorded |
| N8 | Agent run with no confidence output | Calibration metrics `null` with reason; not imputed |

### 1.5 Standard run matrix (E0 smoke; commands verified against `pg run --help`)
```bash
pg suites list
pg run gridworld-demo        --agent examples/greedy_agent.py --scorecard v1 --seed 1 --out out/grid.json --html out/grid.html
pg run gridworld-shift       --agent examples/greedy_agent.py --seed 1 --out out/shift.json          # ladder → Scorecard v1.1
pg run pick-and-place        --agent examples/pick_place_agent.py --seed 1 --out out/pp.json
pg run humanoid-adaptation   --agent examples/toy_world_model_agent.py --out out/hum.json            # needs mujoco extra
pg verify out/grid.json && pg validate out/shift.json
```
Treat downloaded example agents as **untrusted code**: run them in the docker backend or a disposable VM, never in a shell holding credentials.

## 2. Use-case template (every UC follows this)
1. **Summary & market segment** (buyer, user, trigger event)
2. **Problem & business value** (what decision it supports; cost of the status quo)
3. **Actors & preconditions**
4. **Environment** (tier, suites, backend, extras)
5. **Primary scenario** (numbered steps with commands)
6. **Alternate / failure scenarios**
7. **Test cases** (ID, steps, expected, evidence artifact)
8. **Acceptance criteria** (measurable, pass/fail/not-measured)
9. **Abuse / negative cases**
10. **KPIs & reporting**
11. **Market acceptance**: buyer objections and honest answers; related standards (related-to only); competitive alternatives
12. **Limits & what must not be claimed**
13. **First-run verification checklist**

## 3. Acceptance rubric (score each use case 1–10; target ≥ 9 on every criterion)
| # | Criterion | 9–10 means |
|---|---|---|
| R1 | **Completeness** | All 13 template sections present, no placeholder text |
| R2 | **Technical accuracy** | Every command/flag/metric matches the CLI or docs; no invented features; limitations from the docs reflected |
| R3 | **Testability** | Each test case has concrete inputs, an expected result, a pass/fail rule and an evidence artifact; includes negative cases |
| R4 | **Environment fit** | Specifies tier, pinned versions, backend and reproducibility controls; runnable by a third party |
| R5 | **Market acceptability** | Identifies buyer, trigger, ROI logic, objections with truthful answers, adoption path, related standards without compliance overclaims |
| R6 | **Honesty / claim hygiene** | States what is unvalidated, [VALIDATE] items, what must not be claimed, and that nothing was executed unless it was |

Scoring is done by an independent reviewer who is given the files and this rubric, not by the author. A use case below 9 on any criterion is revised and re-reviewed. Where a criterion cannot reach 9 without executing the scenario (R3/R4 "runnable"), the reviewer must cap it and the gap is listed under *First-run verification*; execution results are never fabricated.
