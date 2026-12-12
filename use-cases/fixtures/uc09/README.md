# fixtures/uc09: generators for the UC-09 tests

| Script | Test | Input | Output |
|---|---|---|---|
| `fix_tol.py` | T9-05 (R9-5) | `run/scene` from `pg realtosim run` | edits `scene.json` tolerance in place |
| `make_hostile_bundles.py` | T9-06, T9-07 | a **copy** of upstream `examples/real_to_sim/sample_kitchen` | `kit-noconsent`, `h-a`..`h-e2` |
| `make_bad_logs.py` | T9-13 | `leg.jsonl` from `pg sysid synth examples/sysid/synthetic-spec.json` | `leg-bad-{a,b,c1,c2}.jsonl` |
| `make_fit_ranges.py` | T9-14 | `sysid-report.json` + upstream `examples/sysid/fit-config.json` | `fit-ranges.json` |

Status: run once by the author on pg 0.4.2 (2026-12-08) in scratch directories; outcomes recorded in UC-09 §7c (matching the earlier reviewer runs below). Two independent reviewers (round 4 and the final review) **confirmed** running them once against v0.4.2 in scratch directories: `fix_tol.py` edits two `tolerance` values on a `--skip-compile` scene and `SceneAsset.load` then raises `scene hash mismatch: the scene directory was modified`; all seven hostile bundles are rejected by `pg realtosim build --skip-compile` under `timeout 30` with no output directory written; `make_bad_logs.py` outputs gave (a) 2 of 3 joints fitted, `l_hip_pitch` unavailable with an "irregular sampling… gaps are not interpolated" reason, (b) `error: line 36: t_s of joint 'l_hip_pitch' is not strictly increasing`, exit 1, (c1) `error: header: joints[1].measured_unit must be one of […], got 'bogus'`, exit 1, (c2) exit 0 with the position-like friction note; `make_fit_ranges.py` produced `over_wide` (ratio 21), `does_not_cover` and `disjoint`. Run them with `python3 -I` in a disposable
directory; they need only the standard library. `make_hostile_bundles.py` creates a symlink, a hard
link and a FIFO on purpose. Upstream inputs (`examples/…`) come from a repo checkout at the tag
matching `pg --version`.
