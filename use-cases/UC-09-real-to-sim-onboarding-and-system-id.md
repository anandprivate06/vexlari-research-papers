# UC-09 — Real-to-Sim Onboarding and System-ID Calibration Loop

Template: see `00-test-environment-and-rubric.md`. Features: `pg realtosim build|run|verify`, `pg embodiment import`, `pg sysid synth|fit|verify|sign`, scene hash in Scorecard 1.1.0 `manifest.scene`. Status per upstream: first slice of real-to-sim (ADR-0017, *Proposed*); system-ID (ADR-0023, *Proposed*). **The reconstructor is a mock; no real photo/video/depth reconstruction tool is integrated.**

> **Execution status:** every test below except the manual T9-15 review was **executed on `pg 0.4.2` (MuJoCo 4.1.0, local backend) on 2026-12-08** against the upstream sample kitchen and synthetic sysid spec, in scratch directories; §7c records the observed results. Only the mock reconstructor and synthetic data were exercised: nothing here says the loop works on a real robot or real capture.

## 1. Summary & market segment
- **Business case:** a mis-specified randomisation range either wastes training/eval budget (over-wide: policies trained for conditions that never occur) or misses the real envelope (policy meets conditions it never saw). The cost of the status quo is discovering this on hardware. Estimate your own cost per hardware trial day to size the value **[VALIDATE]**; the author has no figures.
- **Buyer:** robotics teams and integrators who want to evaluate a policy in *their* scene and calibrate how far their simulator is from their actuators; pilot customers of the "real-to-sim" direction (upstream docs call real-to-sim the "year-1 product direction", offered first via pilots; the upstream docs give no calendar year).
- **Trigger:** onboarding a new customer site; a hardware revision; a suspicion that the simulator's actuator model (friction, delay, strength) is off; preparing S4/S5 evidence.

## 2. Problem & business value
Policies evaluated on generic scenes may not reflect the customer's workspace; simulators with default actuator parameters under- or over-state difficulty. This use case gives (a) a hashed, offline-by-construction path from a *structured* scene description (or an MJCF/URDF scene) to a scored Scorecard bound to the scene hash, and (b) a statistical estimate, from real actuator logs, of friction, delay and strength per joint with a verdict on whether the randomisation ranges are over-wide or miss the measurements. Value: tighter, evidence-based randomisation; an audit trail of exactly which scene and fit were used; no media leaves the site (only hashes).

## 3. Actors & preconditions
| Actor | Role |
|---|---|
| Customer engineer | Provides capture bundle / MJCF / URDF and actuator logs; owns data |
| Evaluator | Runs build/run/verify, fit; reviews defaults |
| Data-protection owner | Confirms consent, PII notes, retention |

Preconditions: `mujoco` extra for `build`/`run` (`build --skip-compile` works without); capture bundle = directory with `capture.json` + files named by relative path (safe-path rules apply); `operator_consent: true` (a bundle with `false` is refused); actuator logs in `.jsonl/.ndjson/.csv` per Actuator log v0 (uniform sampling, strictly increasing `t_s`).

## 4. Environment
E0 for authoring; E1 for gate (offline; the module has no network imports, and `run` refuses URL agents). `realtosim run` accepts a **local agent file only**; the docker backend is not used here. Treat all bundle files and logs as untrusted. Pins: harness version, MuJoCo version, `pg-scene-hash/2` scene hash, capture manifest hash, sysid config/log/embodiment hashes, seed. Reproducible sysid: do not pass `--created-at` (omitted by default so identical inputs give identical report bytes).

## 5. Primary scenario
**Part A — scene onboarding**
0. **First fixture = the upstream sample kitchen.** From the repo checkout at the tag matching `pg --version` (00 shared snippet): `cp -r examples/real_to_sim/sample_kitchen ./kit` (files `capture.json`, `scene.mjcf`; synthetic, hand-authored, `inputs: []`, `operator_consent: true`, device `{"kind": "synthetic", "model": "hand-authored manifest"}`, scene perturbations `low_friction`, `dim_lights`, `shuffled_clutter`, task `pick_place` of `block` on `table`). Run steps 2–5 on `./kit` before any customer bundle. Treat the download as untrusted (disposable VM).
1. Prepare your own bundle (structured description: room size, objects with poses/sizes, materials, friction; hashed inputs; consent flag; PII notes) only after the kitchen run works.
2. `pg realtosim build <bundle> --out scene/` → compiles, derives task frame, composes the gantry robot of `mujoco-pick-place`, runs the determinism check (two identical 50-step runs match exactly).
3. `pg realtosim run ./kit --agent examples/pick_place_agent.py --out run/ --episodes 3 --max-steps 300 --seed 1 --perturbation low_friction --perturbation shuffled_clutter` (agent: the repo's `examples/pick_place_agent.py`, sha256 `6c44b6f60a9801a899bd2973b58b180c1fe1a4300efaba9481051fb48edc7872` at checkout `55f11016e9aff6f36aef079158f059c5bc20f76d` of `main` at authoring; the upstream docs say it assumes a 4 cm cube, which matches the kitchen's `block`; re-hash after checkout. The perturbation names `low_friction`, `dim_lights`, `shuffled_clutter` come **from the sample kitchen's `capture.json`**; for your own bundle they must exist in *its* scene manifest; add `--ladder` to attach lighting/friction to S1 and clutter placement to S4, level hidden from the agent; `--suite-name` to choose a non-default name).
4. `pg realtosim verify run/scorecard.json run/scene` → scene hash recomputed and compared (the Scorecard, not `run-manifest.json`, is the authenticated record; the latter says `"authenticated": false`).
5. `pg validate run/scorecard.json`; sign with `pg sign` if a key policy applies (self-assessed).

**Part B — robot embodiment and actuator fidelity**
6. `pg embodiment import --from mjcf|urdf robot.* --out skeleton.json`, complete, `pg embodiment check` (see UC-08).
7. Collect actuator logs (command vs measured per joint, uniform sample rate, enough sign changes in response for friction).
8. Config: nominal simulator parameters (`sim.default`, `sim.joints`) and randomisation ranges (`relative` or `absolute`, or `suite_ref: {level, perturbation, param}`; `over_wide_ratio` has **no default** [TBD] — you must choose).
9. `pg sysid fit logs/*.jsonl --config fit.json --embodiment manifest.json [--suite <name|file>] --out sysid-report.json`; then `pg sysid verify sysid-report.json`; optionally `pg sysid sign … --key … --key-id … --verify-url https://…` and `pg sysid verify --public-key`.
10. Act on range status per parameter: `disjoint` / `does_not_cover` → widen/move; `over_wide` → narrow (advice, not failure; exit code is 0 regardless); `ok`/`contains`.
11. Publish a refined suite version; re-run old and new policies on the same refined suite and seed; compare with `pg recert` (UC-05).

**Rehearsal on synthetic data (no robot needed):** `pg sysid synth spec.json --out leg.jsonl --truth truth.json` produces a log with known ground truth; the fit should recover it (upstream tests check true values lie inside the intervals). Use this to validate your toolchain before using real logs.

## 6. Alternate / failure scenarios
- **A1 — Consent false/absent:** bundle refused (expected). `import_scene_file` (single file, no manifest) records `operator_consent: null` and labels the scene untrusted.
- **A2 — URDF scene:** builds and compiles but cannot run the pick-and-place task (no floating joint in URDF); use MJCF or structured manifest.
- **A3 — Defaulted values:** URDF has no contact params → MuJoCo defaults; listed in `defaulted`. The reviewer must read this list.
- **A4 — Insufficient excitation:** friction needs ≥ 5 positive and ≥ 5 negative response rows; otherwise friction is `null` with a note. Strength/time constant still reported.
- **A5 — Non-physical fit** (`a` outside `(0,1)`, or negative friction): reported as `physical: false` (derived params null or friction null) — do not use.
- **A6 — Large logs:** > 200,000,000 rows × candidate delays refuses the report; > 50,000,000 for one joint drops that joint's fit only.
- **A7 — Position-like response:** friction is a model term, not joint friction (report adds a note).
- **A8 — `suite_ref` mismatch:** suite parameters may not mean the same quantity (e.g. built-in `friction_scale` scales MuJoCo contact friction, not joint friction); reviewer's judgement.

## 7. Test cases
| ID | Steps | Expected | Pass/fail rule | Evidence |
|---|---|---|---|---|
| T9-01 | `pg realtosim build --skip-compile` on a bundle, no mujoco | Builds scene directory without compile | Exit 0; scene hash present | scene dir |
| T9-02 | `build` with mujoco | Compile + determinism check pass | Exit 0; output line ends `(compiled=True, deterministic=True)` (observed: 0.4 s on the sample kitchen) | log |
| T9-03 | `run` with 1 nominal + 2 perturbations | Scorecard 1.1.0 with `manifest.scene` block; suite name `real-to-sim-<12 hex>` unless `--suite-name` | Schema-valid; `pg validate` passes | scorecard.json |
| T9-04 | `realtosim verify` on unchanged scene | Match | Exit 0 | `evidence/T9-04.txt` |
| T9-05 | After T9-03 (`run/` exists), `python3 -I fixtures/uc09/fix_tol.py run/scene` (recipe R9-5: changes the task `tolerance` in `run/scene/scene.json`), then `pg realtosim verify run/scorecard.json run/scene` | Scene refused or hash mismatch (docs: hash covers task + perturbations; `SceneAsset.load` refuses an edited directory) | Non-zero exit; the output contains `scene hash mismatch` (observed on 0.4.2 on the full `run/` directory after T9-03: `fix_tol.py` edited the scene and `realtosim verify` refused it with `scene hash mismatch`; `evidence/T9-05.txt`) | `evidence/T9-05.txt` |
| T9-06 | `pg realtosim build kit-noconsent --out s/` where `kit-noconsent` is a copy of `./kit` with `provenance.operator_consent` set to `false` (recipe R9-6, `make_hostile_bundles.py`) | Refused (docs: a bundle with `operator_consent: false` is refused) | Non-zero exit; no `s/` scene written | `evidence/T9-06.txt` |
| T9-07 | `timeout 30 pg realtosim build <h-x> --out s/ --skip-compile` for the bundles made by `make_hostile_bundles.py` (a=`h-a`, b=`h-b`, c=`h-c`, d=`h-d`, e=`h-e` and `h-e2`; §7b). (Observed on 0.4.2: all six bundles rejected, §7c.) For (e) repeat **without** `--skip-compile` when the mujoco extra is installed, and record which variant rejects: the markup/`<include>` screen lives in the importer (`realtosim/safe.py`, `importers.py`) and in `compose.compile_model`, and an independent reviewer **reported** (scratch directory, `--skip-compile`, `timeout 30`, no output directory written in any case) that `--skip-compile` **does** reach these screens: `kit-noconsent` → "operator_consent is false…", `h-a` → "path with '.', '..'…", `h-b` → "symlink refused", `h-c` → "hard-linked file refused", `h-d` → "not a regular file", `h-e` → "XML markup declarations… not allowed", `h-e2` → "`<include>` is not supported". Re-run by the author on 0.4.2 (§7c); confirm on your install | Each rejected (docs: path rules, `O_NOFOLLOW`, no symlink/hard link/FIFO, markup-declaration rejection, `<include>` refused) | Non-zero exit for all six bundles within the timeout (a hang on the FIFO is a failure); `s/` not left as a valid scene; the recorded error for (e) names markup/DOCTYPE/`<include>` (a schema complaint instead means the bundle needs fixing first, record it); (a) may be rejected by the capture schema's path pattern, which still counts | `evidence/T9-07-{a..e}.txt` |
| T9-08 | URL passed as `--agent` | Refused (offline) | Non-zero exit | error |
| T9-09 | Name hygiene on the sample kitchen run of §5 step 3. Strings: bundle dir `sample_kitchen`/`kit` and capture name `sample-kitchen`; device model `hand-authored manifest`; PII note `no real place, person or media is involved` | Per docs/real-to-sim.md "Data handling": the bundle name appears in neither `run/scorecard.json` nor `run/run-manifest.json`; the Scorecard holds **no device, scene name or free text**; the run manifest and `scene/` **do** hold device kind/model and flags but **not** the free-text PII notes; Scorecard suite name is `real-to-sim-<12 hex>` | `grep -F` finds none of {`sample_kitchen`, `sample-kitchen`, `hand-authored manifest`, `no real place`} in `run/scorecard.json`, and `grep -wF kit run/scorecard.json run/run-manifest.json` finds nothing (**`-w`, not plain `-F kit`**, which would also match the word "kitchen"; if the bundle dir was named differently use that name with `-w`); none of {`sample_kitchen`, `sample-kitchen`, `no real place`} in `run/run-manifest.json`; `hand-authored manifest` **present** in `run/run-manifest.json` is expected, not a failure | `evidence/T9-09.txt` |
| T9-10 | Synthetic fit with fixture F9a (§7a, upstream `examples/sysid/synthetic-spec.json`): `pg sysid synth` → `pg sysid fit` | True strength/friction/delay (from `truth.json`) inside the reported CIs; delay `ci` widened by `dt/2` | Pass iff all true values lie inside their intervals. Do not require closeness beyond that | report + truth.json, `evidence/T9-10.txt` |
| T9-11 | Re-run fit twice (no `--created-at`) | Byte-identical report | `sha256sum` equal | two reports, `evidence/T9-11.txt` |
| T9-12 | `sysid verify` on edited report / signed without `--public-key` | Digest mismatch / refuses | Non-zero exit | output, `evidence/T9-12-tamper.txt` and `evidence/T9-12-signed-nokey.txt` |
| T9-13 | Four copies of the synthetic log (three faulty, one valid control) made with recipe R9-13 (§7b): (a) `leg-bad-a`: 0.1 s gap in `t_s` for `l_hip_pitch`; (b) `leg-bad-b`: two `l_hip_pitch` rows with swapped `t_s`; (c1) `leg-bad-c1`: `l_knee` `measured_unit` set to the unknown string `bogus`; (c2) `leg-bad-c2`: `measured_unit` `rad` (valid, a control); each via `python3 -I fixtures/uc09/make_bad_logs.py leg.jsonl bad/` then `pg sysid fit bad/leg-bad-X.jsonl --config examples/sysid/fit-config.json --out r-X.json` | Read from `sysid/log.py` and `report.py`, then **observed on 0.4.2 (§7c; the outcomes matched this reading)**: **(a) per-joint**: the log parses, `sample_period` raises `FitError` ("irregular sampling … gaps are not interpolated") only for `l_hip_pitch`, `report.py` records it as that joint's reason and the other two joints still fit. **(b) whole-log**: `_Builder.add` raises `ActuatorLogError` "t_s of joint … is not strictly increasing" at read time, exit 1, no report. **(c1) whole-log**: `_unit` raises "measured_unit must be one of [...]", exit 1, no report. **(c2)** accepted (unit `rad` is in `UNITS`; units are declared once in the header); the report carries the position-like friction note (A7) | (a) `l_hip_pitch` has a reason and `fit.available` false while the other two joints have fits; (b), (c1) non-zero exit and no `r-X.json`, stderr starts `error:` and contains the quoted phrase; (c2) exit 0 plus the A7 note. Never interpolated in any case | reports/stderr, `evidence/T9-13-{a,b,c1,c2}.txt` |
| T9-14 | Range status table with config F9b (§7a): after T9-10 run `python3 -I fixtures/uc09/make_fit_ranges.py sysid-report.json examples/sysid/fit-config.json fit-ranges.json` (reads the `l_hip_pitch` friction CI `[a, b]` at `components[].fit.parameters.friction.ci`, `w = b − a`; sets `settings.over_wide_ratio: 3`, the adopter's choice, and three absolute ranges: `[a−10w, b+10w]`, `[a, a+w/2]`, `[b+w, b+2w]`), then `pg sysid fit leg.jsonl --config fit-ranges.json --out sysid-ranges.json` | `randomisation[].status` = `over_wide` (width ratio 21 > 3), `does_not_cover`, `disjoint` respectively (rules in `sysid/report.py`: disjoint if the range misses the envelope, does_not_cover if it misses part, else over_wide if width/envelope width > ratio) | Statuses match; the script refuses a zero-width or missing friction interval (then the test is not-measured, record the report's reason) | report key `randomisation[]` (each entry has `status`), `evidence/T9-14.txt` |
| T9-15 | Check no media/PII in artefacts: list all files in `scene/`, `run/`, report | Only hashes/flags/structured fields; no media bytes | `file`/`find` show no image/video; `grep -rF "no real place, person or media is involved" run/ sysid-report.json` (the sample kitchen's PII note) prints nothing, and likewise for your own bundle's `pii.notes` text; plus a manual review by the data-protection owner | automated output is saved inside `lab/smoke/uc09/evidence/T9-09.txt` (there is no separate `T9-15.txt`) |

### 7a. Fixtures for T9-10 and T9-14 (schemas from `docs/reference/sysid-synthetic.md` and `sysid-config.md`; values illustrative [VALIDATE], not validated against a real robot)
**F9a: upstream's synthetic spec (replaces the earlier hand-made spec, whose friction sign changes were untested).** Use the repo's `examples/sysid/synthetic-spec.json` (seed 2026, `sample_period_s` 0.002, 4000 samples, three joints `l_hip_pitch`, `l_knee`, `l_ankle_pitch` in `N*m`/`A` with amplitudes 10/8/20 and friction 0.4/0.6/0.1; upstream tests check that true values lie inside the intervals): `pg sysid synth examples/sysid/synthetic-spec.json --out leg.jsonl --truth truth.json`, then `pg sysid fit leg.jsonl --config examples/sysid/fit-config.json --out sysid-report.json` (`--embodiment examples/embodiment/humanoid_joint_control.v0.json` is optional and checks the component ids named in the spec).

**F9b for T9-14.** The upstream `examples/sysid/fit-config.json` deliberately sets no `over_wide_ratio`; `fixtures/uc09/make_fit_ranges.py` copies it, sets `settings.over_wide_ratio: 3` (the adopter's choice, not an upstream default) and replaces `randomisation` with the three friction ranges of T9-14, computed from the fitted interval so the statuses hold even when the lower bound is negative (the earlier `[a/10, b*10]` recipe would give `does_not_cover` when `a < 0`). Hashes: `sha256sum` of every input and output into the evidence index (00 §1.2b). `sysid fit` needs no `mujoco`; `realtosim build/run` do (pin `pip install 'vexlari-proving-ground[mujoco]==0.4.2' 'mujoco==4.1.0'`: 4.1.0 is the MuJoCo version upstream's `docs/real-to-sim.md` timings were measured with; the extra itself only requires `gymnasium[mujoco]>=1.0`. If 4.1.0 does not resolve on your index, record what `pip freeze` shows and treat the timings in §10 as not comparable).

### 7b. Recipes for T9-05, T9-06, T9-07, T9-13 (run only in a disposable directory; do not touch the real bundle)
The generators are in `fixtures/uc09/` (see its README; run on 0.4.2, results in §7c):
- **R9-5:** `python3 -I fixtures/uc09/fix_tol.py run/scene` (generic: sets every `tolerance` key in `scene.json` to 0.05; exits with an error if there is none, in which case edit the file by hand; observed working on 0.4.2: it edits both `tolerance` values on the sample-kitchen scene).
- **R9-6 and R9-7a…e:** `python3 -I fixtures/uc09/make_hostile_bundles.py <copy of sample_kitchen> hostile/` writes `kit-noconsent` (`operator_consent: false`), `h-a` (input path `../x.jpg`; the schema's path pattern already forbids `..`), `h-b` (symlink to `/etc/hostname`, with that file's sha256), `h-c` (hard link, link count 2), `h-d` (FIFO; **always `timeout 30`**), and `h-e`/`h-e2` (a `file` source `hostile.mjcf` containing `<!DOCTYPE mujoco [<!ENTITY a "b">]><mujoco/>` and `<mujoco><include file="x.xml"/></mujoco>` respectively). Upstream coverage for these classes is `tests/test_realtosim_hardening.py` (`test_hard_linked_files_refused`, `test_nested_models_includes_and_dirs_refused_everywhere`).
- **R9-13:** `python3 -I fixtures/uc09/make_bad_logs.py leg.jsonl bad/` writes `leg-bad-{a,b,c1,c2}.jsonl` (line 1 header, rows `{"t_s","joint","command","measured"}`); expected outcomes are in T9-13 and the script header.

### 7c. Observed results (pg 0.4.2, MuJoCo 4.1.0, 2026-12-08)
Fixtures: upstream `examples/real_to_sim/sample_kitchen` (copied to `./kit`) and `examples/sysid/*`; agent `examples/pick_place_agent.py` (sha256 `6c44b6f6…7872`, matches §5); `fixtures/uc09/` generators. Clean environment (`env -i`), `timeout`, no network.
| ID | Observed | Matches |
|---|---|---|
| T9-01 | `build --skip-compile`: exit 0; `scene ba62f95f…133f -> scene-sc (compiled=False, deterministic=None)` | yes |
| T9-02 | `build`: exit 0 in 0.4 s; same scene hash; `compiled=True, deterministic=True` | yes |
| T9-03 | `run --episodes 3 --max-steps 300 --seed 1 --perturbation low_friction --perturbation shuffled_clutter`: exit 0 in 1.5 s; `real-to-sim-ba62f95f673d: verdict=pass success=1.000 critical=0`; Scorecard 1.1.0 with `manifest.scene`; scenarios `nominal`, `shift-low_friction`, `shift-shuffled_clutter` all success 1.0; `pg validate`: valid, scores recomputed | yes (schema is 1.1.0, resolving the upstream doc's "v0" wording) |
| T9-04 | `ok: scene hash ba62f95f… matches the Scorecard` | yes |
| T9-05 | `fix_tol.py` edited 2 `tolerance` values; `verify`: exit 1, `error: scene hash mismatch: the scene directory was modified` | yes (full `run/` path exercised) |
| T9-06 | `kit-noconsent`: exit 1, `error: operator_consent is false: a bundle without recorded consent is not processed`; no output dir | yes |
| T9-07 | All exit 1 and no output dir: `h-a` `error: path with '.', '..' or empty parts refused: '../x.jpg'`; `h-b` `symlink refused: link.jpg`; `h-c` `hard-linked file refused: photo.jpg`; `h-d` `not a regular file: pipe.jpg` (no hang); `h-e` `XML markup declarations (DOCTYPE, ENTITY, ...) are not allowed: rejected to prevent XXE and entity expansion`; `h-e2` `<include> is not supported: flatten the scene into one file`. Without `--skip-compile` (mujoco installed) `h-e`/`h-e2` give the same errors | yes |
| T9-08 | `error: real-to-sim runs are offline: pass a local agent file, not a URL`, exit 1 | yes |
| T9-09 | None of the listed strings in `run/scorecard.json`; `grep -wF kit` finds nothing in either file; `run-manifest.json` has no bundle/capture name or PII note but does hold `hand-authored manifest` (1 hit) and `"authenticated": false`; suite name `real-to-sim-ba62f95f673d` | yes |
| T9-10 | `synth` then `fit` (0.4 s, embodiment supplied): 3/3 joints; **all 9 true values (strength, friction, delay for 3 joints) inside their CIs**, e.g. `l_hip_pitch` friction 0.404 [0.393, 0.416] vs truth 0.4, strength 0.901 [0.899, 0.904] vs 0.9, delay 0.006 s [0.005, 0.007] vs 0.006. Joint ids print as `0:<joint>` | yes |
| T9-11 | Two fits, no `--created-at`: byte-identical (`cmp`), sha256 prefix `88b7d39d…` | yes |
| T9-12 | `verify` unsigned: `digest valid; unsigned (self-assessed)`; edited value: exit 1 `error: digest does not match the report content`; `sysid sign` then `verify` without key: exit 1 `error: signed report: pass --public-key to check the signature`; with key: `digest valid; signature valid (key_id=my-sysid-1; self-assessed)`; adding a field to a signed report: `error: invalid sysid report: summary: Additional properties are not allowed ('x' was unexpected)` (schema check fires before the signature check) | yes |
| T9-13 | (a) exit 0, `2/3 joints fitted`; `l_hip_pitch`: `no physical fit (irregular sampling: a step differs from the median period 0.002 s by 0.102 s (more than max_jitter_fraction 0.05); gaps are not interpolated)`; (b) exit 1, no report, `error: line 36: t_s of joint 'l_hip_pitch' is not strictly increasing`; (c1) exit 1, no report, `error: header: joints[1].measured_unit must be one of ['A', 'N', 'N*m', 'Pa', 'V', 'count', 'deg', 'deg/s', 'degC', 'g', 'lsb', 'm', 'm/s', 'm/s^2', 'mm', 'rad', 'rad/s', 'ratio'], got 'bogus'`; (c2) exit 0, 3/3 fitted plus the note `the response is a position (rad): sgn(y) is Coulomb friction only for velocity- or torque-like respo…` | yes |
| T9-14 | `friction CI [0.3928, 0.4155]`; statuses `friction_wide` `over_wide` (ratio 21.0), `friction_half` `does_not_cover` (0.5), `friction_off` `disjoint`; each entry carries `envelope`, `range`, `margin_*`, `over_wide_ratio`, `reason` ("the range is 21 times as wide as the measured envelope") | yes |
| T9-15 | No media files in `scene/` or `run/`; the sample kitchen's PII note string found nowhere (`grep -rF` rc 1) | yes for the automated part; the data-protection owner review is still manual |

**Observations worth noting:** (1) with the stock upstream `fit-config.json`, the report already flags `actuator_delay` as `does_not_cover` on upstream's own synthetic data (strength and friction ranges `contains`), a useful demonstration of A8/step 10, not a defect. (2) Both `realtosim` timings are small (0.4 s build, 1.5 s run) because the sample kitchen is tiny; upstream's larger timings were not reproduced. (3) The mock reconstructor and synthetic logs mean these results test the toolchain's behaviour only.

## 8. Acceptance criteria
- **AC1** Scene built, determinism check passed, Scorecard bound to scene hash; `realtosim verify` passes.
- **AC2** `defaulted` list reviewed and each default either justified or replaced.
- **AC3** Sysid report: all in-scope joints fitted or explained; synthetic rehearsal passes before real data is used.
- **AC4** Each randomisation range has a status and a decision (keep / narrow / widen / move).
- **AC5** Data handling: consent recorded; artefacts hold hashes only; retention/deletion plan agreed.
- **AC6** Claims limited as in §12; `over_wide_ratio` choice documented as the adopter's decision.

## 9. Abuse / negative cases
| ID | Case | Expected |
|---|---|---|
| N9-1 | XXE / billion-laughs in MJCF/URDF | Rejected pre-parse; `defusedxml` second layer |
| N9-2 | MuJoCo disk-read attempts via `meshdir`, `file=` | Refused; attributes must be keys of in-memory assets; compile cwd is empty temp dir (defence in depth, *not proof*) |
| N9-3 | Edit `run-manifest.json` to change provenance | Possible; it is unauthenticated — rely on Scorecard |
| N9-4 | Edit unsigned Scorecard consistently | Accepted (documented limit) |
| N9-5 | Cherry-pick joints/log windows to make ranges look right | Mitigation: all log hashes are in the report; reviewer checks coverage |
| N9-6 | Presenting reconstruction as automatic photo-to-sim | Prohibited (mock only) |

## 10. KPIs & reporting
Scene: build time, determinism pass, defaulted-value count, Scorecard success/robustness per perturbation. Sysid: joints fitted / total, worst free-run NRMSE (fitted vs simulator), count of each range status, delay/friction/strength CIs. Loop KPI: change in sim free-run NRMSE after refinement; number of ranges narrowed/moved. Upstream reports build ≈ 0.4 s and run ≈ 0.7–1.9 s on 8 vCPU for the synthetic kitchen — treat as indicative, remeasure.

## 11. Market acceptance
| Objection | Honest answer |
|---|---|
| "Do you reconstruct our site from photos?" | Not today; reconstruction is a mock that ignores media. Structured description or MJCF/URDF only. Real backends will be added only after licence verification. |
| "Does the fit prove our simulator is right?" | No: it shows how well a first-order actuator model with dead time and Coulomb friction reproduces your logs; no saturation, backlash, Stribeck or viscous term. |
| "Is our data safe?" | Offline by construction, hashes not media, caps and path hardening; still review per your data-handling agreement. |
| "Only pick-and-place?" | Yes, a single task type today. |

**Adoption path:** synthetic rehearsal (day 1) → customer scene + logs (pilot stage 2) → refined suite → recert loop → S5 (UC-04).
**Related standards (related-to only [VALIDATE]):** NIST AI RMF measurement; ISO 10218 topics (simulation doesn't replace real-world validation).
**Alternatives:** manual URDF tuning; commercial real-to-sim/system-ID toolchains (broader fidelity, closed).

## 12. Limits & what must not be claimed
**Must not claim:** automatic photo/video reconstruction; that the scene is geometrically/physically correct; that sim results certify real behaviour; that fit grades exist (`grade` is null, bands undefined); that USD is supported (hook only; licence to verify); that the scene hash vouches for scene correctness (it provides integrity/provenance only).
**Limits:** gantry robot only; MJCF/URDF robot composition on roadmap; scene perturbations `lighting` has no effect on state observations; Wald/profile intervals optimistic with non-white residuals; equation-error LS biased under measurement noise; delays quantised to samples.

## 13. First-run verification checklist
- [x] `pg realtosim build --help`, `run --help`, `verify --help`, `pg sysid fit --help` match §5 (confirmed for v0.4.2, and the commands were executed in §7c).
- [x] Rehearsed on the upstream sample kitchen and synthetic sysid spec (scratch directory, clean environment, `timeout`): see §7c. Repeat with your own bundle and logs.
- [x] Each `fixtures/uc09/` generator was run once and its outputs matched T9-05/06/07/13/14 (§7c, run by the author on 2026-12-08, after two independent reviewers had run them earlier). Two independent reviewers (round 4 and the final review) ran `fix_tol.py`, the hostile-bundle generator, `make_bad_logs.py`, `make_fit_ranges.py`, `pg realtosim build --skip-compile`, `pg sysid synth` and `pg sysid fit` in scratch directories and **confirmed** the outcomes recorded in T9-05, T9-07, T9-13 and T9-14. `--skip-compile` was observed to reach the markup and `<include>` screens, so T9-07e no longer needs the mujoco-extra repeat except as a cross-check.
- [x] Determinism (T9-11): two fits gave byte-identical reports. Timings observed in §7c; re-measure on your hardware.
- [ ] Review capture schema consent/PII fields with the data-protection owner.
- [ ] Decide and record `over_wide_ratio`.
- [x] (observed on 0.4.2: T9-03 wrote `schema_version` 1.1.0 with `manifest.scene`) Upstream doc inconsistency to raise: `docs/real-to-sim.md` says `realtosim run` writes a "Scorecard v0" in the Run step but a "Scorecard 1.1.0" with `manifest.scene` in the provenance note. Check `schema_version` of your output and use that for T9-03.
- [ ] Pins and evidence: 00 §1.2b (`==0.4.2`, `[mujoco]` pinned, seed 1, sha256 of bundle, logs, configs).
*Results in §7c were produced by the author's own runs on 2026-12-08. Items earlier attributed to independent reviewers were re-run and agree.*
