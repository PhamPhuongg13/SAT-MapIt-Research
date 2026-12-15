# Stage 6 Independent P2 Release Review (`agy-p2-review-20261215`)

- **Reviewer:** `agy-independent-reviewer-pro`
- **Review ID:** `agy-p2-review-20261215`
- **Target Worktree:** `/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6`
- **Pinned HEAD SHA:** `626ff32e8716868424c843c2ed3a9b22732ad87d` (branch `agy/stage6-20261215`)
- **Candidate Author:** `codex-and-agy-executor`
- **Scope:** SAT-MapIt Stage 6 screening round 1 release readiness (`48 A1 + 12 A0 = 60` rows across `v1/c03/d12/combined` under `STAGE6_A0` and `STAGE6_A1_M_ABSTRACT`, 150-minute window with `STAGE6_RESERVE=1800s`, `timeout=120s`, `validator-timeout=60s`, `ra-timeout=30s`, `cap=12`, `repeats=1`, `order-seed=6`, `cpu=0`, cgroup v2 `8 GiB / swap=0 / pids=64`, guest shutdown timer `guest_batch_cutoff.sh`).
- **Decision:** **`APPROVED`** (Score: **95 / 100**, `high: 0`, `critical: 0`) — conditional on drafting a fresh production bundle at `626ff32e8716868424c843c2ed3a9b22732ad87d` with production caps (`timeout=120`, `validator-timeout=60`, `ra-timeout=30`) prior to binding `plan.json` and sealing `release.json`.

---

## 1. Gate & Comparability Verdicts (`STAGE6_PRODUCTION` + `STAGE6_ROW_COMPARABILITY`)

| Gate / Scope | Verdict | Basis & Verified Evidence |
|---|---|---|
| `G0` | `APPROVED` | GCE `cgra` identity (`3830561019432142323`, `us-central1-b`), `integration_vm_lease.py`, `guest_batch_cutoff.sh dry-run` (`05:29:09Z`) and live timer `stage6-agy-pilot-cutoff.timer` (`05:29:39Z`) cleanly stopped `stage6-production-pilot-cleanup.service`, verified `flock` release on `~/CGRA-Research/logs/.review-run.lock`, powered off guest, and confirmed `TERMINATED` via Compute Engine (`vm-post-pilot-status.json`, `lastStopTimestamp` `2026-12-14T21:30:39.194-08:00`). |
| `G1` | `APPROVED` | All 6 benchmarks (`bit-count1`, `reverse-bits1`, `gsm1`, `stringsearch1`, `sha-transform1`, `sha11`) pin `ORIGINAL_REVISION = 4c2b09452f6cfccd708449da9a2630a39fd32833` across all 42 role files matching `raw/graph_provenance.csv`; `v1` pins immutable `BASELINE_REVISION = e35462f9ba4d458ac224666489dc3434b60a2dec`; `architecture.json` pins `38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc`; cohort strictly `INDEPENDENT_EVALUATION` (zero DATE 2023 identity claims). |
| `G2` | `APPROVED` | Scored >= 90 (`95/100`, `0` high/critical). Real Linux cgroup v2 enforcement verified on `cgra` (`linux-integration.log`: 6/6 fixtures in `5.809s` under `delegated_scope.sh` enforcing `memory.max=8589934592` / `67108864` for OOM fixture, `memory.swap.max=0`, `pids.max=64`, `cpu=0`); `linux-pytest.log` (`70 passed, 28 subtests passed` on Python 3.10.12); local pytest (`88 passed, 28 subtests passed` in `3.34s` at `626ff32`). |
| `G3` | `APPROVED` | Mathematical invariants for `STAGE6_A0` and `STAGE6_A1_M_ABSTRACT` verified independently against brute-force absolute-time + `strict_ra_validator` oracle (`2,250` A0 checks across all `(domain_policy, c3_encoding, propagation)` modes; `240` A1 checks for `R in {0,1,2}` across `v1/c03/d12/combined`). All 6 pilot `placement-witness.json` files independently verified with `strict_ra_validator.py` and `stage6_validator.check_allocation` (`II=3` matches `RecMII=3` via `0->3->4->0`). |
| `G4` | `APPROVED` | Scored >= 90 (`95/100`, `0` high/critical). `supervisor.py`, `assemble_stage6_release.py`, `draft_stage6_rows.py`, `stage6_adapter.py`, `stage6_inputs.py`, `stage6_validator.py` enforce fail-closed SHA-256 pinning (files + trees), symlink rejection, `checkpoint_version=2` anti-downgrade, strict witness validator scope binding, and durable artifact checks. Verified `stage6_adapter` + `stage6_validator` E2E on both baseline (`e35462f9`) and candidate (`626ff32`), 6 adversarial witness mutations rejected by `stage6_validator.py`, and full 60-trial `bind -> seal -> supervisor CHECK_ONLY` flow. |
| `G5` | `APPROVED_FOR_ROUND1_BINDING` | All 6 `agy-pilot` trials (`bit-count1` A0 `v1/d12`, A1 `R=4` `v1/c03/d12/combined`) succeeded under systemd on `cgra` (`MAPPED`, `ii=3`, `VALID_PRE_RA_WITNESS` / `VALID_M_ABSTRACT_RA_WITNESS`), alongside `linux-integration.log` supervisor cgroup/watchdog/lost-dispatcher tests and live guest cutoff shutdown. Production launch must draft a durable bundle at `626ff32` with `timeout=120`, `validator-timeout=60`, `ra-timeout=30` and seal via `assemble_stage6_release.py`. |
| `STAGE6_ROW_COMPARABILITY` | `APPROVED_WITH_FRESH_PROD_DRAFT` | Audited `draft-60.json` and `draft_stage6_rows.py` + `stage6_inputs.py`: exactly **60 rows** = 48 `STAGE6_A1_M_ABSTRACT` (`6 graphs × R∈{4,10} × {v1,c03,d12,combined}`) + 12 `STAGE6_A0` (`6 graphs × {v1,d12}` on common offset domain), organized in 18 contiguous paired blocks (`12 × 4` A1, `6 × 2` A0) with `order_seed=6`, `max-ii=12`, identical 42-file provenance hashes, exact `reviewed_argv_sha256` / validator bindings, and clean baseline (`v1` -> `e35462f9`) vs candidate (`c03/d12/combined`) isolation. Reconciled 60 vs 72 cells: A0 already fixes `offset_time_domains` for all variants (`c03` duplicates `v1`; `combined` duplicates `d12`), and `d11/d13` are out of scope for this round. Note: `draft-60.json` is the pilot draft (`runner_revision=10375df`, `timeout=30`, `validator-timeout=30`, `ra-timeout=15.0`, `/tmp/agy-pilot/bundle/...`), so the production `STAGE6_ROW_COMPARABILITY` certificate must hash the freshly generated `626ff32` production draft (`timeout=120`, `validator-timeout=60`, `ra-timeout=30`). |

---

## 2. Independent Verification Commands & Observed Outputs

### 2.1 Git Cleanliness, Pinned SHA, Diff Audit & File Digests

1. **Command:**
   ```zsh
   cd /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6 && \
   git rev-parse HEAD && git branch --show-current && git status --short && git log -n 10 --oneline
   ```
   **Observed output:**
   - `HEAD`: `626ff32e8716868424c843c2ed3a9b22732ad87d`
   - Branch: `agy/stage6-20261215`
   - `git status --short`: clean (no modified or untracked files before writing this review)

2. **Commands:**
   ```zsh
   git diff --stat 1b59f16..HEAD -- docs/overnight/supervisor/ src/ tests/
   git diff --stat 10375df..626ff32
   git diff --stat e35462f9ba4d458ac224666489dc3434b60a2dec..HEAD -- src/
   ```
   **Observed outputs:**
   - `1b59f16..HEAD` on `docs/overnight/supervisor/ src/ tests/`: 10 files changed in `docs/overnight/supervisor/` (`663 insertions(+), 8 deletions(-)`), zero changes in `src/` or `tests/`.
   - `10375df..626ff32`: 27 files changed (`VM_SHUTDOWN_REPORT.md` + `docs/stage6/20261214t180608z/reopen/raw/agy-pilot/...`), zero changes in `docs/overnight/supervisor/` or `src/` (confirming pilot binary/script parity with `626ff32`).
   - `e35462f9..HEAD` on `src/`: 5 files (`cgra_c3_stage6.py`, `cgra_fixed_ii_verified.py`, `cgra_min_ii_verified.py`, `cgra_propagation_stage6.py`, `minimum_ii_domain.py`), `422 insertions(+), 53 deletions(-)`.

3. **Command (`shasum -a 256`):**
   ```zsh
   shasum -a 256 docs/overnight/g3/architecture.json docs/overnight/supervisor/supervisor.py \
     docs/overnight/supervisor/stage6_adapter.py docs/overnight/supervisor/stage6_validator.py \
     src/cgra_min_ii_verified.py
   ```
   **Observed digests (all match `draft-60.json` candidate digests):**
   - `architecture.json`: `38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc`
   - `supervisor.py`: `123fc9204b8ec0b1408ed0b88c38cc0bb6885a0a9304dade806753007cac2422`
   - `stage6_adapter.py`: `0d6daea78eff3372b819528cbdca55a738617d9431618307585e284c4127326a`
   - `stage6_validator.py`: `8615591650fd71875fcafb43fb29ca72349ed5e427c40b4c07e85fb7ebf1fcb9`
   - `src/cgra_min_ii_verified.py`: `546657851a75e5bfa63869f87c440516815ee891236d2aac73f4c78fe2a9d83e`
   - (`e35462f9:src/cgra_min_ii_verified.py`: `7166bd6b797e5932b853a90eeccc80a0a8c796cf3271761bcb79f68f0291287f`)

### 2.2 Local Pytest Suite

**Command:**
```zsh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest \
  docs/overnight/supervisor/test_stage6_adapter.py \
  docs/overnight/supervisor/test_stage6_release.py \
  docs/overnight/supervisor/test_supervisor.py \
  tests/minimum_ii/test_stage6_encoding.py \
  tests/minimum_ii/test_stage6_propagation.py -v
```
**Observed output:**
`88 passed, 28 subtests passed in 3.34s` (Python 3.15.2, pytest 9.2.0).

### 2.3 Independent Oracle & Structural Checks (Algorithm, Pilot Witnesses, E2E Adapter/Validator, Adversarial Mutations, 60-Row Draft & Release Sealing)

1. **Brute-force absolute-time + `strict_ra_validator` oracle against `src/`:**
   - Verified `solve_fixed_ii` across all 3 `domain_policy` (`legacy`, `offset`, `adaptive`) × 5 `c3_encoding` (`v1`, `forbidden`, `support`, `bidirectional`, `adaptive`) × 5 `propagation` (`none`, `occupancy`, `arc_once`, `arc`, `combined`) on 30 random graphs (with `d=0` DAG edges, `d>=0` edges, self-loops, asymmetric links) and `solve_minimum_ii` for `R in {0, 1, 2}` across `v1/c03/d12/combined` on 20 random graphs.
   - **Observed output:** `Independent oracle passed: 2250 A0 checks, 240 A1 checks`.

2. **All 6 pilot `placement-witness.json` files (`docs/stage6/20261214t180608z/reopen/raw/agy-pilot/trials/`):**
   - Verified against reconstructed `bit_count1` (`nodes=[0..5]`, `edges=[(0,4,0),(0,3,0),(1,2,0),(2,1,1),(3,4,0),(4,5,0),(4,0,1)]`, where cycle `0->3->4->0` proves `RecMII = 3 = ii`, confirming optimality) using both `docs/overnight/independent_review/remediation/strict_ra_validator.py` (`validate_strict_witness`) and `docs/overnight/supervisor/stage6_validator.py` (`check_allocation`).
   - **Observed outputs:**
     - `s6-a0-bit-count1-r0-d12-01`: `VALID_ABSTRACT_PRE_RA`, `ii=3`
     - `s6-a0-bit-count1-r0-v1-01`: `VALID_ABSTRACT_PRE_RA`, `ii=3`
     - `s6-a1-bit-count1-r4-c03-01`: `VALID_ABSTRACT_M_ABSTRACT_RA`, `ii=3`, `pes_requiring_ir=1`; `check_allocation`: `checked_ir_producers=2, checked_edge_channels=7`
     - `s6-a1-bit-count1-r4-combined-01`: `VALID_ABSTRACT_M_ABSTRACT_RA`, `ii=3`, `pes_requiring_ir=0`; `check_allocation`: `checked_ir_producers=0, checked_edge_channels=7`
     - `s6-a1-bit-count1-r4-d12-01`: `VALID_ABSTRACT_M_ABSTRACT_RA`, `ii=3`, `pes_requiring_ir=1`; `check_allocation`: `checked_ir_producers=1, checked_edge_channels=7`
     - `s6-a1-bit-count1-r4-v1-01`: `VALID_ABSTRACT_M_ABSTRACT_RA`, `ii=3`, `pes_requiring_ir=1`; `check_allocation`: `checked_ir_producers=2, checked_edge_channels=7`

3. **End-to-end `stage6_adapter.py` + `stage6_validator.py` on pinned `e35462f9` (`v1`) & `626ff32` (`c03/d12/combined`) + adversarial CLI checks:**
   - Exported `v1` (`e35462f9`) and `candidate` (`626ff32`) via `draft_stage6_rows.pin_mapper` in a temp directory and executed `stage6_adapter.py` + `stage6_validator.py` with `-I -S -B`.
   - **Observed outputs:** All 7 cases (`a0 v1/d12`, `a1 R=4 v1/c03/d12/combined`, `a1 R=10 combined`) produced `MAPPED`, `ii=3`, and passed `stage6_validator.py` (`VALID_PRE_RA_WITNESS` / `VALID_M_ABSTRACT_RA_WITNESS`).
   - Adversarial CLI mutations on `s6-a1-bit-count1-r4-c03-01/placement-witness.json`: `CLI stage6_validator passed valid c03 pilot witness and rejected all 6 adversarial mutations` (register collision, missing `outregs`, corrupted edge channel `type`, moved PE, stale `folded_mapping`, mismatched `register_count`).

4. **Independent `draft-60.json` audit & `bind -> seal -> supervisor CHECK_ONLY` test:**
   - Audited `docs/stage6/20261214t180608z/reopen/raw/agy-pilot/draft-60.json`:
     - `60` trials: `48` `STAGE6_A1_M_ABSTRACT` (`12` per `v1/c03/d12/combined` across `6 graphs × R∈{4,10}`) + `12` `STAGE6_A0` (`6` `v1` + `6` `d12`).
     - `18` contiguous paired blocks (`12` A1 blocks of 4 variants, `6` A0 blocks of 2 variants), `order_seed=6`, `max-ii=12`.
     - Exact `reviewed_argv_sha256` and `witness_validator.reviewed_argv_sha256` match across all 60 trials.
     - All 420 role-file references (7 roles × 60 rows) match `raw/graph_provenance.csv` (`ORIGINAL_REVISION = 4c2b0945...`), and `architecture_config.sha256` matches `38e797e0...` across all 60 rows.
     - `v1` rows bind `mapper_revision = e35462f9...` under `mapper_sources/v1`; `c03/d12/combined` bind candidate revision (`10375df`) under `mapper_sources/candidate`.
     - Pilot draft caps observed: `timeout_seconds=30`, `validator timeout_seconds=30`, `ra-timeout=15.0` (60/60 trials).
   - Exercised `draft_stage6_rows.bind_rows` -> `assemble_stage6_release.seal` -> `supervisor.py --release-sha256 ...` (`CHECK_ONLY`) on the 60-trial schema (with local temp-remapped paths):
     - **Observed output:** `Pipeline draft->bind->seal->supervisor CHECK_ONLY passed: {"status": "CHECK_ONLY", "trials": 60, "hard_deadline": "2026-12-15T08:03:36.926808+00:00"}`.

---

## 3. Remaining Limitations & Operational Notes (Non-Blocking)

1. **Screening-only statistical power & truncation limits:** Round 1 uses `repeats=1`, `max-ii=12`, `timeout=120s`, `validator-timeout=60s`, `ra-timeout=30s`. Single-repeat timings are for screening only; confirmation requires multi-round execution (`repeats >= 3` per `PROTOCOL_DRAFT.md`). Any `TIMEOUT`, `OOM`, or `II_LIMIT` rows remain in the denominator (`comparison_eligible=False`) and are never extrapolated as wins.
2. **Abstract contract boundary (`M_abstract` only — no physical/ISA claim):** `STAGE6_A0` and `STAGE6_A1_M_ABSTRACT` verify unit-latency, direct-connectivity placement and (for A1) periodic register coloring under `M_abstract` (`always_write_or`, `read_before_write`). They do not establish physical single-destination register allocation, ordered operands, constants, live-in/live-out, branch-last placement, or emitted CGRA assembly correctness.
3. **Validator scope:** `stage6_validator.py` independently certifies feasibility at the returned `ii` (and A1 `M_abstract` coloring/channel assignments), but does not re-solve `II < returned_II` to independently certify `UNSAT` lower bounds; minimum-II optimality relies on the reviewed mapper search (`cgra_min_ii_verified.py` + `cgra_c3_stage6.py` + `minimum_ii_domain.py`).
4. **Fresh production draft required before sealing (`LOW-01`):** `reopen/raw/agy-pilot/draft-60.json` was generated for the pilot (`runner_revision=10375df`, `timeout=30`, `validator-timeout=30`, `ra-timeout=15.0`, `/tmp/agy-pilot/bundle`). Production must invoke `draft_stage6_rows.py draft` cleanly (recommended with `python3 -B` to avoid `.pyc` drift in `docs/overnight/supervisor/__pycache__`) at `626ff32e8716868424c843c2ed3a9b22732ad87d` inside a durable bundle directory with `--timeout 120 --validator-timeout 60 --ra-timeout 30 --cap 12 --repeats 1 --order-seed 6`, obtain the `STAGE6_ROW_COMPARABILITY` certificate on the new `rows_sha256`, bind `plan.json` for the 150-minute window, and seal via `assemble_stage6_release.py`.
5. **150-minute window worst-case capacity & `solve_a1` solver metrics (`LOW-02`):** With `STAGE6_RESERVE=1800s`, the dispatchable window is `7200s` (120 minutes). If nearly all 60 rows saturated `120s` simultaneously, tail rows would safely remain `NOT_RUN` via `latest_launch` rather than finishing in one window. In addition, `solve_a1` reports `sat_time_seconds`, `ra_time_seconds`, `mappings_tested`, `mappings_blocked`, `domain`, and `horizon`, whereas per-II CNF counts and Glucose3 solver stats are emitted by `solve_a0` only (cgroup `memory.peak` and wall time are captured for all rows by `supervisor.py`). Also note `guest_batch_cutoff.sh` relies on the external cloud lease controller as backup in the unlikely edge case where the systemd unit is mid-transition (`deactivating`) exactly at `hard_deadline`.

---

## 4. Machine-Readable Summary

```json
{
  "reviewer": "agy-independent-reviewer-pro",
  "review_id": "agy-p2-review-20261215",
  "decision": "APPROVED",
  "score": 95,
  "high": 0,
  "critical": 0,
  "gates": {
    "G0": "APPROVED",
    "G1": "APPROVED",
    "G2": "APPROVED",
    "G3": "APPROVED",
    "G4": "APPROVED",
    "G5": "APPROVED_FOR_ROUND1_BINDING",
    "STAGE6_ROW_COMPARABILITY": "APPROVED_WITH_FRESH_PROD_DRAFT"
  }
}
```
