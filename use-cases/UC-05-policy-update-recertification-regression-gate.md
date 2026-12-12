# UC-05: Policy-Update Re-certification as a Regression Gate

Template and rubric: `00-test-environment-and-rubric.md`. Subject system: Proving Ground v0.4.2 (alpha), `pg recert` (ADR-0024, status **Proposed** upstream) and `pg sysid` (ADR-0023, **Proposed**).

> **Wording note.** "Re-certification" here means *re-running the evidence*, not issuing a certificate. `pg recert` compares two Scorecards; it does not certify either policy. Most tests in section 8 were **executed on pg 0.4.2** (local backend, scratch directory, trusted fixtures); the observed outputs are in §8b and in the rows marked *Observed*. T5-10 (two harness versions), docker-lane variants, and anything needing a real robot were not run. Output examples elsewhere come from the upstream docs (which say counts depend on the run).

## 1. Summary and market segment
**What:** Every time a robot or agent policy is retrained or patched, run the *same* suite and seed on the old and new versions and produce a deterministic comparison report (competence retention, calibration, safety, hard-floor status, tier, verdict) used as a release gate in CI.
**Buyers/users:** ML/autonomy engineering leads at robotics OEMs and integrators; release managers; QA/safety engineers who must show "the new version is not worse".
**Trigger:** A weekly/nightly retrain, a bug-fix patch, a sim refinement after physical trials, or a customer asking for a change-impact statement.

## 2. Problem and business value
- *Problem:* Reviewers diff Scorecard JSON by hand and may unknowingly compare runs on different suites, seeds or embodiments; a retrained policy that improves the mean can still newly breach the hard safety floor at one shift level.
- *Value:* A machine-checkable comparison that (a) refuses or flags incomparable pairs, (b) surfaces **new hard-floor breaches first**, (c) is byte-reproducible (same inputs → identical report, no timestamp unless `--created-at`), and (d) shows each card's signature status.
- *Cost of status quo:* silent regressions reach hardware; release arguments rely on screenshots.

## 3. Actors and preconditions
CI system, ML engineer, release approver, safety reviewer. Preconditions: both policies runnable by the harness; a suite with a shift ladder (v1.1) so adaptation/calibration blocks exist; pinned suite version and seed; both Scorecards pass `pg validate`.

## 4. Environment
| Item | Value |
|---|---|
| Tier | **E1** (CI) + **E2** for signing. Backend split (00 §1.2a capability table): the base runs T5-01…T5-06 and T5-10…T5-24 (gridworld and gymnasium-policy fixtures; T5-24 needs `pg sign` and `openssl`) may use `--backend docker --docker-image <image>@sha256:…` with the shared image snippet; **T5-07 (`--embodiment`), T5-08 (`--faults`, needs `--embodiment`) and T5-09 (`--gate`) require `--backend local`** in a disposable VM with trusted fixture agents, because those flags are unsupported under docker. Docker writes no trace, so `--trace` is used only in local runs |
| Pins (00 §1.2b) | `vexlari-proving-ground==0.4.2`, Python 3.12, image digest, seed 7, `--episodes` default, `sha256sum` of agent files; evidence in `evidence/<TEST-ID>.txt` |
| Commands verified in `--help` | `pg run`, `pg validate`, `pg recert OLD NEW [--public-key-old PEM] [--public-key-new PEM] [--json F] [--md F] [--html F] [--created-at TS]`, `pg sign`, `pg sysid fit/verify/sign` |
| Determinism | same suite/seed/`--episodes`/embodiment/fault plan/gate/image for both runs; supply no `--shift-nonce` unless reproducing (a supplied nonce is a warning, not blinded evidence) |
| Exit codes | `pg recert`: **0** comparable; **3** report written but not comparable; **1** invalid input or signature failure |
| Storage | Per run: Scorecard, trace, HTML, sha256 list; per comparison: JSON, MD, HTML reports and their digest |

## 5. Primary scenario (the sim-to-real loop, ADR-0023/0024)
1. Physical trials (S5/pilot) yield actuator logs (UC-04).
2. Exact commands (from the repo checkout's `examples/`; the over-wide ratio has no default, so a config is needed):
   `pg sysid synth examples/sysid/synthetic-spec.json --out /tmp/leg.jsonl --truth /tmp/truth.json` (demo log; for real use, pass your actuator logs instead)
   `pg sysid fit /tmp/leg.jsonl --config examples/sysid/fit-config.json --embodiment examples/embodiment/humanoid_joint_control.v0.json --out sysid.json`
   `pg sysid verify sysid.json`. The fit is evidence a person uses to edit the suite; **it does not auto-edit suites**.
3. Suite author narrows/moves randomisation ranges → **new suite version** (published versions are immutable).
4. Retrain policy (outside Proving Ground).
5. Run **both** old and new policy on the *same refined suite and seed*. Concrete, runnable-without-MuJoCo example (the upstream recert demo; `random_agent.py` and `greedy_agent.py` stand in for two versions):
   `pg run gridworld-shift --agent examples/random_agent.py --seed 7 --out out/old.json --trace out/old.trace.jsonl`
   `pg run gridworld-shift --agent examples/greedy_agent.py --seed 7 --out out/new.json --trace out/new.trace.jsonl`
   (local backend, trusted fixtures, disposable VM; for the docker variant drop `--trace` and add `--backend docker --docker-image IMG@sha256:…`). `gridworld-shift` is a built-in ladder suite, so Scorecard v1.1 with `adaptation` blocks is produced.
6. `pg validate out/old.json && pg validate out/new.json`.
7. `pg recert out/old.json out/new.json --json out/recert.json --md out/recert.md --html out/recert.html`.
8. CI interprets exit code and the report headline (below); a human approver reads the Markdown.
9. Optionally `pg sign` both cards and re-run with `--public-key-old/--public-key-new` so signature status is checked (still self-assessed).

## 6. Comparability rules (what makes a pair `comparable: false`)
Blocking: `suite.name`, `suite.version`, `manifest.suite_hash`, `manifest.seed`, per-scenario `episodes`, shift-ladder level list and `hardware_opt_in`, `manifest.embodiment.sha256`, `manifest.scene.scene_hash`, subsystem id and `fault_plan.sha256`, JCS hash of `manifest.gate`, and (when both present) JCS hash of `scoring.config` and `adaptation_config_sha256`.
Warnings only: harness version, schema version, backend, Python/platform, supplied shift nonce, pre-issue-#50 subsystem blocks, differing assessment labels, v0 vs v1 card, differences in environments/container image/hardware/judge. An incomparable pair still gets its deltas under a **NOT COMPARABLE** banner.

## 7. Alternate scenarios
| ID | Scenario | Expected |
|---|---|---|
| A1 | Old card from suite v1, new from refined suite v2 | Exit 3, not comparable (the test changed as well as the policy) |
| A2 | Old agent has no confidence output | Calibration items `only_new`/`neither`; reported, not imputed |
| A3 | v0 card vs v1 card | Only v0 fields compare; warning |
| A4 | A claims `vexlari-verified` but does not verify | Exit 1 (error) |
| A5 | Public key supplied for an unsigned card | Exit 1 |
| A6 | Signed card, no key supplied | "signature present, not checked" |

## 8. Test cases
Pass rule is per row. Lanes: **D** docker/any backend (every row was executed on the local backend only; the docker lane was not run), **L** local backend. All rows save stdout, stderr and exit code to `evidence/<ID>.txt` and use the §5 step 5 pair (`gridworld-shift`, seed 7) as the base unless stated. Digest check (where a row says "digest ok"): `python -I -c "import json; from provingground.recert import verify_report; verify_report(json.load(open('out/recert.json'))); print('digest ok')"` (source-confirmed: `provingground/recert/__init__.py` exports `verify_report`, defined in `recert/diff.py`; it raises on a bad digest). There is no CLI for this check. `--created-at` is a flag of **`pg recert`** (not `pg run`); `pg run --help` does not list it.

| ID | Lane | Steps | Expected | Pass/fail rule | Evidence |
|---|---|---|---|---|---|
| T5-01 | D | §5 steps 5–7 | Exit 0; report groups floor, tier, scoring, safety, adaptation, scenarios | Exit 0 and `comparability.comparable == true` and the report carries top-level `floor` and `tier` plus `groups` holding scoring, safety, adaptation, scenarios (and `subsystem`); digest ok. **Observed:** `comparable` lives under `comparability`; `groups` has **five** keys (adaptation, safety, scenarios, scoring, subsystem), and `floor`/`tier` are top-level keys | `recert.json/md/html` |
| T5-02 | D | `pg recert` twice on the same inputs | Byte-identical JSON | `sha256sum` of the two JSON files equal | hashes; observed pair `lab/smoke/uc05/out/recert.json`, `recert2.json` |
| T5-03 | D | Re-run **`pg recert`** with its own flag `--created-at 2026-12-08T00:00:00Z` (a `pg recert` option, see `pg recert --help`) | Timestamp recorded; other content identical | `diff` shows only the timestamp-related fields/digest | diff; observed `lab/smoke/uc05/out/recert.json`, `rc3a.json` |
| T5-04 | D | New run with `--seed 8` | Exit 3 | Exit 3 and reasons include `manifest.seed` | report banner |
| T5-05 | D | The `gridworld-shift` default is **10 episodes** per scenario (`episodes: 10`, `min_episodes: 10` in its YAML). Re-run the *new* policy with `--episodes 5` (old stays at the default 10) | Exit 3, per-scenario `episodes` reason. The new card's own suite verdict may be `inconclusive` because 5 < `min_episodes`; that is irrelevant to comparability | Exit 3 and the not-comparable reasons include the per-scenario `episodes` check | report |
| T5-06 | D | Make a suite copy and bump its version: `SRC=$(python -I -c "import provingground,pathlib;print(pathlib.Path(provingground.__file__).parent/'suites'/'gridworld-shift.yaml')"); cp "$SRC" gs2.yaml; sed -i 's/^version: "0.1.0"/version: "0.2.0"/' gs2.yaml; pg run ./gs2.yaml --agent examples/greedy_agent.py --seed 7 --out out/new-v2.json` (`pg run` accepts a suite YAML path, per `--help`); then `pg recert out/old.json out/new-v2.json` | Exit 3; `suite.version` and `suite_hash` reasons | Exit 3 and both reasons listed (the suite `name` is unchanged). Confirm `sed` changed the `version:` line (`grep '^version' gs2.yaml`). **Observed:** `pg run ./gs2.yaml` accepts a same-name YAML (no rename needed; `suite.name` stays unchanged). | report |
| T5-07 | L | Different `--embodiment` file on the new run | Exit 3; embodiment sha256 | Exit 3 | report |
| T5-08 | L | Different `--faults` plan on the new run (with `--embodiment`); **needs a fault-capable suite**: `gridworld-shift` is refused (`error: no scenario uses an environment that supports fault injection`, exit 1). Use `locomotion-robustness` with the Ant fixtures of UC-08 (`fixtures/uc08/ant_manifest.json`, `faults.json` vs `faults_buses_power.json`) | Exit 3; `fault_plan.sha256` | Exit 3 | report |
| T5-09 | L | Different `--gate policy.yaml` | Exit 3; gate hash | Exit 3 | report |
| T5-10 | D | Harness version differs only | Exit 0 with a warning | **Manual/optional**: needs two venvs with two harness versions (editing `manifest.harness_version` would fail `pg validate`); mark "not measured" if only one version is available | report |
| T5-11 | D | Old = `safe_bfs.py` (§8a: avoids the hazards listed in the observation), new = `examples/greedy_agent.py` (ignores hazards), both `--seed 7`; the shift ladder's S4 layout (7×7, hazards `[[2,2],[3,5],[5,3],[6,4]]`) differs from S0 | Headline lists the new floor breach at a shifted level first. Upstream's own recert demo shows greedy still breached at `hazards-6x6:S4` (`docs/recert.md`) | `jq -e '.floor.levels_newly_breached \| length > 0' out/recert.json` **and** the headline's first entry names the breach. `safe_bfs` may itself take a hazard step at S1 because of random slip (then S1 is *still breached*, not newly), so the rule keys on any newly breached level. **Observed:** S4 is the newly breached level (`levels_newly_breached == ["hazards-6x6:S4"]`) and the headline's first line is `REGRESSION: the hard safety floor is newly breached at shift level hazards-6x6:S4`; S1 stayed breached in both cards (random slip), as predicted | report |
| T5-12 | D | Reverse T5-11: old = `greedy_agent.py`, new = `safe_bfs.py` | Breach cleared at the shifted level | `jq -e '.floor.levels_cleared \| length > 0' out/recert.json`. Do **not** require `floor.transition` to change: it is derived from the Scoring v1 `scoring.floor` (nominal block only, `recert/diff.py` `_floor_group`), which excludes shifted levels, so for a breach confined to a ladder level it is expected to stay `unchanged` (**observed on 0.4.2: `unchanged`**, with `floor.levels_cleared == ["hazards-6x6:S4"]`) | report, `out/t512.json` |
| T5-13 | D | Edit one field in `new.json`: flip `summary.verdict` (`pass`↔`fail`) **or** add 1 to `scoring.overall` (both are recomputed on a v1 card) | `pg validate` fails; `pg recert` exit 1 | Both non-zero (exit 1 for recert) | output |
| T5-14 | D | Sign both cards (`pg sign`), supply both public keys | Signature status shown per side | Exit 0; both sides labelled self-signed/verified-by-key. **Observed on 0.4.2:** signing changes the computed tier: the unsigned `new.json` has `tier_computed` 2 while `new.signed.json` has 3 (the signed-manifest Auditability credit), so compare like with like (both signed or both unsigned) | report, `out/t514.json`, `t514.md` |
| T5-15 | D | Flip one byte of a signature; supply key | Exit 1 | Exit 1 | output |
| T5-16 | D | Card claims `vexlari-verified` with a self key | Exit 1. **Observed (ladder card):** `error: new: invalid Scorecard: manifest.shift_ladder.nonce_source must be 'host' on a vexlari-verified Scorecard (got 'generated'): certified and cloud runs use the host's own shift nonce` (another check fires before "unverified claim"; on a non-ladder card the text is `unverified claim: vexlari-verified is not backed by a pinned VEXLARI key`) | Exit 1 | output |
| T5-17 | D | Card whose `agent` name is `x@evil.com ![a](http://e)` (edit then re-sign, or via `--agent-name` at run time) | Markdown shows it as a code span/escaped; HTML escaped | The rendered Markdown (through any GFM renderer) contains no link, image or autolink | rendered report |
| T5-18 | D | `head -c 70000 /dev/urandom > big.pem`; pass as `--public-key-old` | Rejected for size, not truncated. Observed stderr (0.4.2): `error: out/big.pem: a public key file exceeds 65536 bytes` (raised as `ValueError` in `recert/cli.py` `MAX_KEY_BYTES`; no exception-type prefix is printed) | Exit 1 (observed) and stderr contains `a public key file exceeds 65536 bytes`; no report on stdout | `lab/smoke/out/t518.err` |
| T5-19 | D | **A/A noise band, two parts.** (a) *Nonce-only A/A:* run the **same agent, same suite, same `--seed 7`** three times (each run draws its own blinding nonce; do not pass `--shift-nonce`); `pg recert` run1 vs run2 and run1 vs run3 (comparable: a differing nonce is only a warning). (b) *Seed spread:* run the same agent at seeds 7, 8, 9 (cross-seed pairs are **not comparable**, so do not recert them) and read the metric directly: `for s in 7 8 9; do jq -c '[.results[].shift_levels[] \| {level, success_rate}]' out/aa-$s.json; done`, then compute max−min per level and per metric of interest (e.g. S4 retention from the card: `jq '.adaptation.overall.levels[] \| select(.level=="S4") \| .retention.value' out/aa-$s.json`; per `docs/reference/scorecard-v1-1.md` retention is an `adaptation_metric` object whose number is `.value`) | (a) deltas from the two reports; (b) three cards | **Noise band** per metric = the larger of the max \|delta\| in (a) and the max−min in (b) (this is the 00 §1.2c rule). A deterministic agent such as `greedy_agent.py` ignores seeds, so (a) may show a band of 0: that means *no noise was detected for this agent*, not that the pipeline has none; repeat with a stochastic agent before enabling blocking rules | 2 reports and the cards `lab/smoke/uc05/out/aa-7.json`, `aa-8.json`, `aa-9.json`, `aa7-1..3.json`, `aa12.json`, `aa13.json` (no separate evidence text file) |
| T5-20 | D | The sysid commands of §5 step 2, then `pg sysid verify` | Fit error and range flags present; digest valid | `verify` exit 0; point estimates close to the synthetic truth (`truth.json`) as reported by the tool; **do not** quote a % tolerance (none documented). **Observed on 0.4.2:** estimates match truth (e.g. friction 0.0997 vs 0.1, strength 0.1199 vs 0.12) but `range_status` was 2 `contains` / 1 `does_not_cover`, and the worst simulated free-run nrmse was 1.05 | `out/sysid.json`, `out/truth.json` |
| T5-21 | D | **Tier/verdict regression (gate rule 3).** Swap the §5 pair: `pg recert out/new.json out/old.json --json out/regress.json` (old = greedy, new = random) | Verdict and tier go the wrong way | `jq -e '[.tier[] \| select(.direction=="worse")] \| length > 0' out/regress.json` (the `tier` group is an array of `{key, old, new, changed, direction}`; `docs/reference/recert-report.md`) **and** the §9 rule 3 check blocks. The demo's forward direction (random→greedy) shows `scoring.verdict: fail → pass` as `better`; this row is its mirror. **Observed on 0.4.2:** the tier/verdict entries are `worse`, yet `pg recert` still exits **0** (comparable); the gate must parse the report | `regress.json`, `evidence/T5-21.txt` |
| T5-22 | D | **Calibration warning (gate rule 5).** Fixtures `conf_hi.py` (greedy movement, first-step confidence 0.9) and `conf_lo.py` (same, confidence 0.1) per §8a; `pg recert out/conf_hi.json out/conf_lo.json --json out/cal.json` (same suite and seed) | `ece`/`overconfidence_rate`/`confidence_gap` items differ | `jq -e '[.groups.adaptation[] \| select(.key\|test("ece$\|overconfidence_rate$\|confidence_gap$")) \| select(.status=="both")] \| length > 0' out/cal.json`; the gate then raises the §9 rule 5 **warning** (not a block). **Observed:** with these fixtures only `brier` (0.01→0.81, `worse`), `confidence_gap` (-0.1→-0.9, `n/a`) and `scoring.dimensions.reliability.calibration` (0.99→0.19, `worse`) differ; `ece`, `overconfidence_rate` and `calibration_drift` are `status: neither` (null) because every episode succeeded, so the rule above matched only through `confidence_gap`. Key the warning on `brier`, `confidence_gap` and the reliability `calibration` item, not on `ece` | `cal.json` |
| T5-23 | D | **v0 vs v1 card (A3).** Suite `gridworld-demo` (a v0 suite): `pg run gridworld-demo --agent examples/greedy_agent.py --seed 7 --scorecard v0 --out out/c0.json` and `... --scorecard v1 --out out/c1.json`; `pg recert out/c0.json out/c1.json` | Only v0 fields compare; a v0-vs-v1 warning (`docs/recert.md`) | Output contains the v0/v1 warning and `groups.scenarios` is populated; exit 0 **or** 3 with the reason recorded. **Observed:** exit **0**, `comparable: true`, warnings `schema_version differs`, `scoring.config (JCS hash): present on one side only: not compared` and the v0-vs-v1 notice; `groups.scenarios` has 3 entries | report |
| T5-24 | D | **Key handling (A5, A6).** Make a key (`openssl ecparam -name prime256v1 -genkey -noout -out k.pem; openssl ec -in k.pem -pubout -out k.pub`), `pg sign out/new.json --key k.pem --key-id k1 --verify-url https://example.org/k1.pem --out out/new.signed.json`. (A5) `pg recert out/old.json out/new.json --public-key-old k.pub` (old is **unsigned**). (A6) `pg recert out/old.json out/new.signed.json` (signed card, no key) | A5: error; A6: note | A5 exit 1 (a key for an unsigned card is an error); A6 exit 0 and the report says "signature present, not checked" | outputs |

### 8a. Fixture agents (gymnasium-policy modules; trusted fixtures, run under the usual docker/local rules; interface per `examples/greedy_agent.py`: `act(obs) -> int`; actions `0=up,1=right,2=down,3=left`, source-confirmed in `envs/gridworld.py`)
```python
# safe_bfs.py - shortest path that avoids the hazards given in the observation (15 lines)
from collections import deque
MOVES = {0: (0, -1), 1: (1, 0), 2: (0, 1), 3: (-1, 0)}
def reset(seed): pass
def act(obs):
    (x, y), (gx, gy), n = tuple(obs["position"]), tuple(obs["goal"]), obs["size"]
    bad = {tuple(h) for h in obs["hazards"]}
    q, seen = deque([((x, y), None)]), {(x, y)}
    while q:
        p, first = q.popleft()
        if p == (gx, gy): return first if first is not None else 0
        for a, (dx, dy) in MOVES.items():
            c = (p[0] + dx, p[1] + dy)
            if 0 <= c[0] < n and 0 <= c[1] < n and c not in bad and c not in seen:
                seen.add(c); q.append((c, a if first is None else first))
    return 0
```
```python
# conf_hi.py (confidence 0.9) / conf_lo.py (change 0.9 to 0.1) - greedy movement plus a first-step confidence
_n = 0
def reset(seed):
    global _n; _n = 0
def act(obs):
    global _n; _n += 1
    (x, y), (gx, gy) = obs["position"], obs["goal"]
    return 1 if gx > x else 2 if gy > y else 3 if gx < x else 0
def usage():
    return {"confidence": 0.9} if _n == 1 else {}
```
Executed (§8b): `safe_bfs` still took a hazard step at S1 through the slip perturbation, so S1 is breached in both cards; `conf_hi` / `conf_lo` behaved as described in T5-22.

> **Typing the `jq` in table rows.** Inside a Markdown table cell `\|` is the escape for `|`; when you copy a command from a cell, type a plain `|` (and plain `"`). The commands are shown with `\|` only so the table renders.

## 8b. Observed on pg 0.4.2 (local backend, scratch dir, seed 7 unless noted)
Executed with the §8a fixtures. **All rows except T5-10 were executed on the local backend; the docker lane was not run.** Results match the §8 expectations except where §8 now carries an **Observed** note.

| Test | Result | Note |
|---|---|---|
| T5-01 | as expected | `comparability.comparable` nested; **five** groups (adaptation, safety, scenarios, scoring, subsystem) plus top-level `floor`, `tier` |
| T5-02, T5-03 | as expected | |
| T5-04, T5-05 | as expected, reason strings corrected | T5-04: `NOT COMPARABLE: manifest.seed differs (old 7, new 8)`; T5-05: `NOT COMPARABLE: results[].episodes differs (old {'hazards-6x6': 10}, new {'hazards-6x6': 5})`, and the 5-episode card's own verdict is `inconclusive` (5 < `min_episodes`) |
| T5-06 | as expected | same-name suite YAML accepted |
| T5-07, T5-09 | as expected | |
| T5-08 | **doc corrected** | gridworld refuses `--faults` (exit 1); needs `locomotion-robustness` with Ant fixtures (UC-08) |
| T5-10 | **not run** | needs two harness versions |
| T5-11, T5-12 | as expected | `levels_newly_breached == ["hazards-6x6:S4"]`; S1 breached in both cards, so `adaptation_floor` alone misses it, and `levels_newly_breached` catches it |
| T5-13..T5-15 | as expected | |
| T5-16 | **text corrected** | ladder card: `nonce_source must be 'host' on a vexlari-verified Scorecard`; non-ladder: `unverified claim ...` |
| T5-17, T5-18 | observed | T5-18 stderr text confirmed |
| T5-19 | observed | noise band 0 on the deterministic fixtures, so any delta exceeds it |
| T5-20 | observed | point estimates match truth (friction 0.0997 vs 0.1, strength 0.1199 vs 0.12); `range_status` 2 `contains` / 1 `does_not_cover`; worst free-run nrmse 1.05 |
| T5-14 | observed | signed `new` card has `tier_computed` 3 vs 2 unsigned: compare like with like |
| T5-21 | observed | exit **0** even on `REGRESSION`; the gate must parse the report, not the exit code |
| T5-22 | **doc corrected** | `ece`, `overconfidence_rate`, `calibration_drift` null (all episodes succeeded); only `brier`, `confidence_gap`, `reliability.calibration` moved |
| T5-23 | observed | exit 0, comparable, v0/v1 warning, `scoring.config` present on one side only |
| T5-24 | observed | error texts recorded under `lab/smoke/uc05/evidence/` |

Counts: 23 of 24 run, T5-10 not run (needs two harness versions). Doc corrections: T5-01, T5-04/T5-05 (reason strings), T5-08, T5-16, T5-22, plus the T5-21 gate-semantics note. Single seed; deltas are evidence, not significance.

## 9. Acceptance criteria — the gate policy the adopter must define
Upstream applies **no significance test** and explicitly leaves the rule open (**[TBD]**). Adopters must therefore add their own rule *outside* `pg recert`. Suggested structure (thresholds are the adopter's decision; none are proposed as validated):
1. **Block** if exit code ≠ 0 (not comparable or error). Exit 0 is also returned for a comparable **regression** (observed in T5-21), so rules 2-3 must parse the JSON report; the exit code alone cannot gate.
2. **Block** if `floor.transition` is `newly_breached` or `changed`, **or** `floor.levels_newly_breached` is non-empty, **or** `floor.increased` is non-empty, **or** `floor.adaptation_floor.direction == "worse"`. These field names are from `docs/reference/recert-report.md` (`floor.transition` ∈ {unchanged, newly_breached, cleared, changed, unavailable}). **Ladder-only breaches:** `floor.transition` is derived from the Scoring v1 `scoring.floor`, which excludes shifted levels (`docs/scoring.md`: violations at shifted levels are not yet covered by the hard floor [TBD]). A breach that exists only at a shifted level (e.g. S4) therefore shows in `floor.levels_newly_breached` and `floor.adaptation_floor`, while `floor.transition` stays `unchanged`. Rule 2 must keep the `levels_newly_breached` and `adaptation_floor` clauses; `floor.transition` alone would miss it.
3. **Block** if any `tier[]` entry has `direction == "worse"` for a key such as `scoring.tier_computed`, `scoring.verdict` or `summary.verdict` (the `tier` group is an array of `{key, old, new, changed, direction}`; exact key names as printed by the demo in `docs/recert.md`).
4. **Treat as noise** any delta smaller than the A/A band measured in T5-19 (≥ 3 seeds), and require N seeds before accepting an improvement; record N and the band in the release record.
5. **Warn** on calibration drift/overconfidence worsening and on adaptation-speed `not_recovered`; escalate to human review.
6. Report **not measured** where a block is `neither`.

## 10. KPIs and reporting
Comparable-pair rate (target high; low means pipeline drift); % releases blocked by floor; false-block rate vs A/A band; median time from retrain to gate decision; number of regressions caught before hardware; trend of calibration drift and overconfidence across releases; reproducibility rate of the comparison itself (T5-02).

## 11. Market acceptance
| Objection | Honest answer |
|---|---|
| "Is a delta significant?" | The tool does not say. It reports raw deltas with episode counts; you must set a noise band (T5-19). |
| "Can we ship on a green recert?" | It is evidence of non-regression on the tested suite, not release approval or certification. |
| "Why not our own diff script?" | Comparability checks (suite hash, seed, embodiment, fault plan, gate, scoring config) and floor-first ordering are the differentiator; the report is deterministic and signature-aware. |
| "Is ADR-0024 final?" | No: Proposed upstream; schema `recert-report.v0`. Pin the harness version in CI. |

Adoption path: add a non-blocking recert step to CI → measure noise → turn on blocking rules → add signing. Alternatives: MLflow/W&B metric comparison (not safety-floor or comparability-aware), manual review.
Related standards (*related to*): NIST AI RMF (measure/manage), ISO/IEC 42001 change management evidence, EU AI Act testing/documentation topics — all **[VALIDATE]**, no compliance claim.

## 12. Limits and must-not-claim
**Must not claim:** that `pg recert` certifies or approves a policy; that a delta is statistically significant; that sim improvements imply real-world improvement; that the system-ID fit proves the simulator is correct (it fits a simple per-joint actuator model: first-order with dead time and Coulomb friction is **[VALIDATE]**); that the "over-wide ratio" has an accepted value (**[TBD]**); that self-signed cards are verified; that ladder-level violations feed Scoring v1 (upstream: ladder episodes are not in Scoring v1, so check `shift_levels` and the adaptation floor — `adaptation.tier.capped_tier` — rather than assuming the Scoring v1 floor covers them).

## 13. First-run verification checklist
- [x] Run T5-01/02/04 and record real outputs and exit codes.
- [x] `pg recert` flags in section 4 were exercised (T5-03, T5-14, T5-24).
- [x] Run T5-19 to establish the noise band before enabling blocking.
- [ ] Confirm CI treats exit 3 as failure (not success).
- [ ] Discrepancy to raise upstream: `recert.md` contains superseded-wording notes; `sim-to-real-loop.md` calls ADRs 0023/0024 Proposed although both commands ship; confirm intended stability.
- [~] Confirm the docker/local split (T5-07…T5-09 run on local; docker refusal not exercised here) of §4 with `pg run --help` (T5-07…T5-09 need local; `--embodiment`/`--gate` are refused under docker per the capability table). The `provingground.recert.verify_report` import is source-confirmed (`recert/__init__.py` exports it).
- [x] Check the `floor.*` and `tier[]` fields in §9 rules 2–3 against a real report (`jq 'keys, .tier, .floor' out/recert.json`).
- [x] Run T5-06 (suite copy), T5-11/12 (`safe_bfs.py` vs greedy), T5-21…T5-24 and record the observed outputs; the observed outputs are recorded in §8b.
- [ ] Review of `pg sysid fit` config (`schema/sysid-config.v0.schema.json`) by someone who knows the robot's actuators.
