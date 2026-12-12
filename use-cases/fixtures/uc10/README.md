# fixtures/uc10

- **Status: these fixtures were executed on pg 0.4.2 (UC-10 §7d); variants were emulated-installed, a real `pip install .` was not run.**
- `agents/*.py`: scripted agents for T10-03..T10-11, T10-15, T10-16 (`replay.py` reads `PG_ACTIONS` and also serves T10-18..T10-23).
  Run on pg 0.4.2 in the UC-10 §7d executions (T10-03..T10-23). Treat as test fixtures, not benchmark agents; run only in a sandbox.
- `make_dummy_variants.sh <repo-checkout> <out-dir>`: builds `dummy_domain`, `dummy_domain_copy`,
  `dummy_domain_ref`, `dummy_domain_exc`, `dummy_domain_w` (each with a `pyproject.toml` and the right
  entry point) and `holdout.yaml`. At authoring it was run once on a scratch directory: every `sed`
  edit changed the file, each variant compiled with `compile()`, and `holdout.yaml` validated against
  `schema/suite.v0.schema.json`. Afterwards the variants were run on 0.4.2 through an emulated install (see the status bullet below); a real pip install was not run.
- What was and was not run: the author ran `make_dummy_variants.sh` once on a scratch copy (each `sed` changed the file, each variant compiled). An independent round-4 reviewer **reported** running `bash -n` and `compile()` on the scripts, loading the `holdout.yaml` stub with `load_suite` and refusing it with `refuse_holdout`, and `pg domains list` (output matches UC-10 T10-01 byte for byte). Later, T10-01..T10-23 were executed on 0.4.2 (see UC-10 §7d); variants were installed only by an emulated install (copied package plus hand-written dist-info) in throwaway venvs, because setuptools was unavailable offline.
- Install each variant in its own fresh venv in a disposable VM: loading a domain runs its Python.
