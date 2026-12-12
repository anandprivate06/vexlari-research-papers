# Backup and restore: research papers and use-case pack

Created 2026-12-09 on the authoring VM (Linux 7.0.0-1020-azure, Python 3.12.3, OpenSSL 3.0.13, jq 1.7). The project is **not a git repository**; this archive plus the checksum file is the only versioned copy. Nothing was pushed to any remote.

## What the project contains
| Path | What | In the archive |
|---|---|---|
| `*.md` (10 papers + `README.md`) | research paper drafts (no experiments, unverified citations) | yes |
| `use-cases/` | `UC-01..10`, `00-test-environment-and-rubric.md`, `FIRST-RUN-RESULTS.md`, `SCORECARD.md`, `diagrams/` (65 Mermaid blocks), `fixtures/` | yes |
| `merged/` | `MASTER.md`, `manifest.json`, `test-index.csv`, `evidence-index.csv`, `scorecard.csv`, `build_merged.py` | yes |
| `lab/smoke/` | execution evidence: run logs, Scorecards, traces (35 trace files are 20-56 MB each; about 1.5 GB uncompressed), generated fixtures | yes, **minus private keys** |
| `backup-docs/` | `requirements-lock.txt`, this file's companion notes | yes |
| `lab/pg-src/` | clone of the upstream open-source harness | **no**: re-clone (below) |
| `lab/venv/` | Python virtual environment | **no**: rebuild (below) |

## What is deliberately excluded, and why
- **`lab/venv/` and `lab/pg-src/`** (about 0.25 GB together): fully rebuildable. The upstream clone had **no local changes** when checked (`git status` clean) at commit `55f11016e9aff6f36aef079158f059c5bc20f76d` (2026-12-06, `https://github.com/anandprivate06/proving-ground`, package `vexlari-proving-ground` 0.4.2).
- **Private keys and junk:** the archiver excludes **any file containing a `PRIVATE KEY` block** (found: `lab/smoke/keys/my-key.pem`, `other.pem`, `uc01/keys/release-key.pem`, `uc02/keys/buyer.pem`, `uc03/keys/ci.pem`, `uc05/keys/k.pem`, `uc09/keys/k.pem`, `uc06/build/my-key.pem`, `uc06b/my-key.pem`, and `uc09/keys/kp.pem` if it holds a private block) plus `lab/smoke/out/big.pem` (70 KB random file for the oversize-key test). These were throwaway test keys; they do not belong in a backup. Public keys (`*-pub*.pem`, `log-pub.pem`, `*.pub.pem`) are kept. After restoring, regenerate keys with the commands in UC-06 §4 or `use-cases/fixtures/uc06/make_fixtures.sh`; signed fixtures made with the old keys will not re-verify with new keys.
- **`lab/smoke/uc10/tv/`** (about 77 MB of throwaway virtualenvs from the emulated variant installs): rebuildable with `use-cases/fixtures/uc10/make_dummy_variants.sh` as described in UC-10.
- `__pycache__/` directories and `*.pyc`.
- **Special files:** `lab/smoke/uc09/hostile/h-b/link.jpg` (symlink) and `h-d/pipe.jpg` (a FIFO, which blocks any tool that reads it) are deliberate hostile-input fixtures for UC-09; they are not archived. Recreate them with `use-cases/fixtures/uc09/make_hostile_bundles.py`.
- Result at creation: 938 files archived, 10 private-key or junk files excluded (the 9 listed above plus `big.pem`).

## Where the backup is
- Archive: release `backup-2026-12-09` of the GitHub repository (`research-papers-2026-12-09.tar.gz`, verify with the attached `SHA256SUMS`); a local copy sits at `~/research-backups/` on the authoring VM. Trace files for the later experiments are in release `evidence-traces-2026-12-12`.
- Checksums: `~/research-backups/SHA256SUMS` (sha256 of the archive; plus `manifest.json` inside the archive for every file)
- Retention: this is a single local copy on the same disk as the working files. **A second copy on another machine or storage account is still needed for real protection** (not done: no remote destination was named and nothing was uploaded).

## Verify the archive
```bash
cd ~/research-backups && sha256sum -c SHA256SUMS            # archive intact?
mkdir -p /tmp/restore-check && tar -xzf research-papers-2026-12-09.tar.gz -C /tmp/restore-check
cd /tmp/restore-check/research-papers && python3 -I - <<'EOF'
import json,hashlib,pathlib
m=json.load(open("merged/manifest.json")); bad=0
for f in m["files"]:
    p=pathlib.Path(f["path"]); h=hashlib.sha256(p.read_bytes()).hexdigest()
    if h!=f["sha256"]: bad+=1; print("MISMATCH",f["path"])
print("files checked:",len(m["files"]),"mismatches:",bad)
EOF
```
`manifest.json` covers the papers, all use-case files, diagrams, fixtures and the merged outputs (81 files at creation). `merged/evidence-index.csv` lists every evidence file under `lab/smoke/` with its sha256 (297 files).

## Restore
1. Extract: `tar -xzf research-papers-2026-12-09.tar.gz -C ~` (creates `~/research-papers`).
2. Rebuild the harness environment (only needed to re-run scenarios):
   ```bash
   cd ~/research-papers/lab
   git clone https://github.com/anandprivate06/proving-ground pg-src && (cd pg-src && git checkout 55f11016e9aff6f36aef079158f059c5bc20f76d)
   python3 -m venv venv
   ./venv/bin/pip install './pg-src[verify,mujoco,anchor,gate]'
   ./venv/bin/pg --version        # expect: pg 0.4.2
   ```
   `backup-docs/requirements-lock.txt` lists the exact versions used (for example `mujoco==4.1.0`, `gymnasium==1.4.0`, `cryptography==51.0.1`, `opentimestamps==0.5.0`, `numpy==2.5.5`). Its first line for the harness is a local path; use the clone above instead. If PyPI has newer releases, install with `pip install -r backup-docs/requirements-lock.txt` first (skip the `file://` line), then the harness.
3. Docker is **not** needed to read anything; it is needed only for the docker-lane tests that were never run.
4. Regenerate the merged outputs after any edit: `python3 -I merged/build_merged.py` (standard library only; rewrites `MASTER.md`, the CSVs and `manifest.json`).

## Merged data: what it is and its limits
- **`merged/MASTER.md`**: one document containing the README, the 10 papers, the shared spec, the 10 use cases, the execution results and the scorecard (24 source documents). It is a read-only merge; edit the source files, then rebuild. Diagrams and fixtures are not inlined.
- **`merged/test-index.csv`**: 184 test IDs extracted from the use-case test tables (UC-01 14, UC-02 14, UC-03 15, UC-04 24, UC-05 24, UC-06 27, UC-07 12, UC-08 15, UC-09 15, UC-10 24). **Heuristic extraction**: the `in_observed_section` flag is true only when the exact ID appears in the file's observed-results section, and many sections cite ranges (for example "T4-01..14"), so it undercounts (81 of 184). Use `FIRST-RUN-RESULTS.md` for the authoritative executed/not-run status. `mentions_blocked_or_not_run` is a text match on the row.
- **`merged/evidence-index.csv`**: inventory (path, size, sha256) of the saved run logs; it does not interpret them.
- **`merged/scorecard.csv`**: the rubric scores from `SCORECARD.md` (9 of 10 files independently confirmed at 9 or above on every criterion; UC-08's last fix is unverified).
- **No data from outside this project was merged**, and no external service was contacted.

## Known state at backup time (so a restore is not mistaken for a verified result)
- Scenarios were executed only on the local backend. Not run: docker lanes, UC-03 lane B, real ROS 2 or hardware, hosted VEXLARI services, a real `pip install` of the UC-10 variant packages, UC-05 T5-10, UC-04 T4-24 and the human review records. Details: `use-cases/FIRST-RUN-RESULTS.md`.
- Diagrams were never rendered. Paper citations were never verified.
- `use-cases/00-test-environment-and-rubric.md` and `FIRST-RUN-RESULTS.md` were last edited by an automated fix pass; `merged/manifest.json` records their final hashes.


## Update 9 Dec 2026 (18:01 UTC)
Second archive `~/research-backups/research-papers-2026-12-09-1801.tar.gz` (942 files, 12 excluded: private keys, special files, `.pyc`; 287 MB), made after paper 03 was completed. Includes `lab/analysis/` and `build_pdf.py`. Its checksum is appended to `SHA256SUMS` and verified. The first archive is kept. Original paper 03 first draft: `~/research-backups/03-safety-floors-original-20261209.md`. Still a single copy on the same disk: a second location is needed for real protection.

## Update 11 Dec 2026
Third archive made after papers 02 and 07 were completed (includes lab/analysis/paper02_*, paper07_*, build_pdf.py, all three PDFs). Checksum appended to `SHA256SUMS` and verified. Originals of 02 and 07: `~/research-backups/02-original-20261211.md`, `07-original-20261211.md`. Still one disk: a second location is needed.
