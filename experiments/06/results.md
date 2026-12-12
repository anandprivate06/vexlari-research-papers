# Experiments for paper 06 (blockchain, robot swarms and machine identity)

Run date: 2026-12-12. Machine: Azure VM, 8 vCPU AMD EPYC 9V45, 31 GB RAM, Linux 7.0.0-1020-azure, Python 3.12.3; shared host, load average about 7 to 9 at run time (`loadavg_*` in raw JSON). Own venv `experiments/06/venv` (not committed; `requirements-freeze.txt`): vexlari-proving-ground 0.4.2 with `[verify]` extra, cryptography 51.0.1. CLI: `/home/azureuser/research-papers/lab/venv/bin/pg` 0.4.2 (executed only, never modified). Harness commit: 55f11016e9aff6f36aef079158f059c5bc20f76d. Base card `scratch/sc.json`, sha256 dd8f5188e952459763f2e6daf81d24f265d3f6f98f352988b788d0d2da61b196.

**Scope statement.** Everything is simulated on one machine in software: N = 10, 100, 1000 "robots" are keys and records. No robot, swarm or embedded hardware, no ROS 2/SROS2, no blockchain network or smart contract, no BFT protocol, no Byzantine-behaviour experiment, no network access, no ledger latency measurement. The issuer, log operator and signing keys are throwaway test keys; credential tests call the pg verifier library with an experimenter-supplied keyset (pg's pinned VEXLARI keyset is empty in 0.4.2 and no hosted issuer exists). `pg cred` can only verify credentials; there is no CLI to issue them, so issuance is by the test issuer in `scripts/e3_credentials.py`.

## Commands (from `experiments/06/scratch`, prefix `env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 ../venv/bin/python -I`)
```
for n in 10 100 1000; do
  ../scripts/e1_fleet.py       sc.json ./e1work_$n ../raw/e1_fleet_N$n.json $n        > ../raw/e1_stdout_N$n.txt
  ../scripts/e2_registry.py    ./e2work_$n ../raw/e2_registry_N$n.json $n              > ../raw/e2_stdout_N$n.txt
  ../scripts/e3_credentials.py ./e3work_$n ../raw/e3_credentials_N$n.json $n           > ../raw/e3_stdout_N$n.txt
done
../scripts/tables06.py ../raw ../raw/tables.md
```
(each script invoked as `python -I <script> <args>`; `scripts/common.py` is a shared helper that wraps CLI calls and records child CPU time). E3 was run twice: the first run's "50% revoked" list used a periodic bit pattern that compresses unrealistically; it was changed to a random 50% and rerun; only the second run is kept.

## Results
All tables: `raw/tables.md`; quoted in the paper, Section 5.
- E1 (per-identity P-256 keys, pg `self_sign` / `verify_scorecard`): verify own key 10/10, 100/100, 1000/1000; verify with another identity's key rejected for all; tampered card rejected for all; sign about 0.6 to 1.0 ms and verify about 0.28 to 0.39 ms CPU (median) per card; signed card 12 298 B. `key_id` is a self-asserted label (spoofed label accepted under the real signer's key). `pg sign` refuses `vexlari`-like key ids. CLI sample (10 identities per N) all exit 0.
- E2 (Merkle registry): inclusion path 2-4 / 4-7 / 8-10 hashes (N = 10 / 100 / 1000), proof JSON 354 / 572 / 790 B; all leaves verify; 9 failure cases rejected (exit 1) at every N; revoke entry included; consistency N to N+1 verifies; stale head still verifies a revoked robot's registration (exit 0); forked head verifies alone but fails consistency (exit 1).
- E3 (vc+jwt credentials, status list): credential 1 478 to 1 480 B; verify plus status check 0.67 / 0.77 / 0.87 ms CPU median; 10% revoked set classified exactly; tampered payload, wrong-scorecard replay, wrong issuer key, expired credential, expired or `validUntil`-less status list all rejected; stale (older, unexpired) status list accepts revoked credentials; default empty pinned keyset rejects (library and CLI exit 1).
- E4: derived verification cost relative to 1 kHz / 100 Hz / 10 Hz periods (see `raw/tables.md`), server-class core, not robot hardware.

## Not run / limits
See scope statement. Also: CLI-level tests sampled (10 identities, 3 leaves, 200 tamper cases at N = 1000); not run: `pg trust witness` (needs network, and no live log), `pg anchor` (no Bitcoin data used), `pg cred verify --fetch-status/--resolve-did` (network).
