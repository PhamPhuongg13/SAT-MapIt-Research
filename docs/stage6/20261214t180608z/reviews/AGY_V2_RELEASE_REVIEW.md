# Stage 6 Independent P2/P3 Release Review — V2 Ablation & Confirmation Production Adapter (`agy-v2-review-20261215`)

- **Reviewer:** `agy-independent-reviewer-pro`
- **Review ID:** `agy-v2-review-20261215`
- **Target Worktree:** `/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6`
- **Pinned HEAD SHA:** `54304099159a6cc90d3aaaddb0237619c886c7f9` (branch `agy/stage6-20261215`)
- **Scope:** SAT-MapIt Stage 6 V2 Ablation & Confirmation Production Adapter and Row Drafter (`docs/overnight/supervisor/{stage6_v2_adapter.py, draft_stage6_v2_rows.py, test_stage6_v2_adapter.py}`), building on untouched `supervisor.py`, `stage6_validator.py`, `stage6_inputs.py`, and `assemble_stage6_release.py` (from `agy-p2-review-20261215`) and approved S1–S4 modules `src/cgra_{domain,encoding,search,physical}_stage6.py` (from `agy-s1-s4-a-approval-20261215`).
- **Production V2 Matrix:** `270` trials (`repeats=3` × 18 base `(graph, model, R)` configs × 4 core variants `{v1, c03_d12, s2_only, v2_all}` = `216` trials + Round 1 ablation `{s1_only, v2_cegar, v2_cd19}` × 18 configs = `54` trials; `90 STAGE6_A0 + 180 STAGE6_A1_M_ABSTRACT`), `timeout=90s`, `validator-timeout=45s`, `ra-timeout=25s`, `cap=12`, `order-seed=6`, 240-minute window (`STAGE6_RESERVE=1800s`), `cpu=0`, cgroup v2 `8 GiB / swap=0 / pids=64`, guest shutdown timer at `hard_deadline`.
- **Decision:** **`APPROVED`** (Score: **96 / 100**, `high: 0`, `critical: 0`) — conditional on executing `draft_stage6_v2_rows.py draft` cleanly on Linux VM `cgra` (with `-B`, pinning the Linux ELF Python interpreter and `54304099159a6cc90d3aaaddb0237619c886c7f9`), issuing the matching `STAGE6_ROW_COMPARABILITY` certificate for the Linux `rows_sha256`, binding the 240-minute window, and sealing via `assemble_stage6_release.py`.

---

## 1. Gate & Comparability Verdicts (`STAGE6_PRODUCTION` + `STAGE6_ROW_COMPARABILITY`)

| Gate / Scope | Verdict | Basis & Verified Evidence |
|---|---|---|
| `G0` | `APPROVED` | GCE `cgra` identity (`3830561019432142323`, `us-central1-b`), verified guest cutoff shutdown (`reopen/raw/agy-pilot/vm-post-pilot-status.json`: `TERMINATED`, `lastStopTimestamp` `2026-12-14T21:30:39.194-08:00`), and post-Screen-R1 `TERMINATED` evidence (`reopen/raw/screen-r1-vm-status.json`: `lastStopTimestamp` `2026-12-14T22:20:33.408-08:00`; `RUN_QUEUE.json` + `VM_SHUTDOWN_REPORT.md`). Production V2 must arm `guest_batch_cutoff.sh` at `hard_deadline`. |
| `G1` | `APPROVED` | All 42 benchmark role files across 6 kernels (`bit-count1`, `reverse-bits1`, `gsm1`, `stringsearch1`, `sha-transform1`, `sha11`) in `/tmp/stage6-sat-mapit-original` match `ORIGINAL_REVISION = 4c2b09452f6cfccd708449da9a2630a39fd32833` and `docs/stage6/20261214t180608z/raw/graph_provenance.csv` SHA-256 digests (`42/42` verified). `v1` pins `BASELINE_REVISION = e35462f9ba4d458ac224666489dc3434b60a2dec` (`11` `src/*.py` files, zero Stage 6 candidate modules); `architecture.json` pins `38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc`; cohort strictly `INDEPENDENT_EVALUATION`. |
| `G2` | `APPROVED` | Scored >= 90 (`96/100`, `high: 0`, `critical: 0`). Pytest suites passed (`20 passed, 44 subtests passed` in `7.82s` for V2/V1/release tests; `175 passed, 22 subtests passed` in `28.51s` for `test_supervisor.py` + `test_stage6_s1_domain.py` + `test_stage6_s2_encoding.py` + `test_stage6_s3_search_ra.py`). Real Linux cgroup v2 enforcement verified on `cgra` (`reopen/raw/agy-pilot/linux-integration.log`: 6/6 fixtures in `5.809s` under untouched `supervisor.py` + `delegated_scope.sh` enforcing `memory.max=8589934592` / `67108864` OOM fixture, `memory.swap.max=0`, `pids.max=64`, `cpu=0`). |
| `G3` | `APPROVED` | Independent pruned backtracking brute-force absolute-time + `register_allocation` oracle verified **540 solver checks** across 30 diverse graphs × 3 contracts (`A0`, `A1 R=0`, `A1 R=1`) × 6 candidate variants (`c03_d12`, `s1_only`, `s2_only`, `v2_all`, `v2_cegar`, `v2_cd19`) with zero mismatches. Note: `stage6_v2_adapter.py` and `draft_stage6_v2_rows.py` make **zero imports** from `src/cgra_a_wave*_stage6.py` (which carried `[AW-H01]`/`[AW-H02]`/`[AW-M01]` in `AGY_S1_S4_A_APPROVAL_REVIEW.md`); V2 uses solely the approved Stage 4/6 core and S1–S3 modules. |
| `G4` | `APPROVED` | Scored >= 90 (`96/100`, `high: 0`, `critical: 0`). Untouched `supervisor.py` (`123fc920...`), `stage6_validator.py` (`86155916...`), `stage6_inputs.py` (`cdc9836b...`), and `assemble_stage6_release.py` (`7574c38e...`) retain fail-closed SHA-256 file/tree pinning, symlink rejection, `checkpoint_version=2` anti-downgrade, and strict witness validation. Verified no-shebang and `-I -S -B` isolated execution on `stage6_v2_adapter.py` (`394d35e6...`) and `stage6_validator.py`, fail-closed CLI guards, and `6/6` adversarial witness mutation rejections on `v2_all`. |
| `G5` | `APPROVED_FOR_V2_BINDING` | End-to-end `-I -S -B` subprocess execution of `stage6_v2_adapter.py` + untouched `stage6_validator.py` passed across all 7 variants on `bit-count1` (`A0`, `A1 R=4`, `A1 R=10`, `ii=3`), 6 candidate variants on `reverse-bits1` (`ii=3`), 5 S1/S2/V2 variants on `sha-transform1` (`ii=3`), 4 S2/V2 variants on `stringsearch1` (`ii=2`), and 3 V2 variants on `gsm1` (`ii=4`), with every witness returning `VALID_PRE_RA_WITNESS` or `VALID_M_ABSTRACT_RA_WITNESS`. Full 270-trial `draft -> bind -> seal -> supervisor CHECK_ONLY` pipeline passed with a 240-minute window. |
| `STAGE6_ROW_COMPARABILITY` | `APPROVED_WITH_LINUX_PROD_DRAFT` | Verified `draft_stage6_v2_rows.py draft` with `--timeout 90 --validator-timeout 45 --ra-timeout 25 --cap 12 --repeats 3 --order-seed 6`: produces exactly **270 trials** (`90 STAGE6_A0 + 180 STAGE6_A1_M_ABSTRACT`; `54` each for `v1, c03_d12, s2_only, v2_all`; `18` each for `s1_only, v2_cegar, v2_cd19`) in **54 strictly contiguous paired blocks** (`18` per repeat), exact `v1` (`e35462f9`) vs `candidate` (`54304099`) isolation, identical graph/architecture SHA-256 per block, and valid `seed_policy` (`CaDiCaL 1.9.5 defaults` for `v2_cd19`, `Glucose3 defaults` otherwise). Final `STAGE6_ROW_COMPARABILITY` certificate must hash the fresh Linux `cgra` ELF-pinned draft prior to `bind` and `seal`. |

---

## 2. Independent Verification Commands & Observed Outputs

### 2.1 Git Pinned SHA, Diff Audit, Shebang & Cryptographic Digests

1. **Commands:**
   ```zsh
   cd /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6 && \
   git rev-parse HEAD && git status --short && \
   git diff --stat 626ff32..HEAD -- docs/overnight/supervisor/assemble_stage6_release.py \
     docs/overnight/supervisor/stage6_validator.py docs/overnight/supervisor/supervisor.py \
     docs/overnight/supervisor/stage6_inputs.py docs/overnight/supervisor/stage6_adapter.py \
     docs/overnight/supervisor/draft_stage6_rows.py && \
   grep -rn "a_wave" docs/overnight/supervisor/ || echo "no a_wave imports in supervisor/"
   ```
   **Observed outputs:**
   - `HEAD`: `54304099159a6cc90d3aaaddb0237619c886c7f9` on branch `agy/stage6-20261215` (clean working tree before review write).
   - Zero diff on `supervisor.py`, `stage6_validator.py`, `assemble_stage6_release.py`, `stage6_inputs.py`, `stage6_adapter.py`, `draft_stage6_rows.py` from `626ff32..HEAD`.
   - `626ff32..HEAD` in `docs/overnight/supervisor/` added only `stage6_v2_adapter.py` (`605` lines), `draft_stage6_v2_rows.py` (`183` lines), and `test_stage6_v2_adapter.py` (`354` lines).
   - `no a_wave imports in supervisor/`.

2. **Shebang & SHA-256 Verification (`python`):**
   - `stage6_v2_adapter.py`: `first2=b'""'` (no shebang), `sha256 = 394d35e64024bb42c81d0050eef2431e566bee82e9cfb495d43e10e6bdf6b5f7`
   - `stage6_validator.py`: `first2=b'""'` (no shebang), `sha256 = 8615591650fd71875fcafb43fb29ca72349ed5e427c40b4c07e85fb7ebf1fcb9`
   - `stage6_inputs.py`: `first2=b'""'` (no shebang), `sha256 = cdc9836b10e94749ffc7577ee9b50ccd11baf5c3a5e53047cf4f2144607dbec6`
   - `draft_stage6_v2_rows.py`: `sha256 = 95263fb0f8784ea976fb0423c0e91327c9ea98874b2e5b20e447393f13722cb0`
   - `test_stage6_v2_adapter.py`: `sha256 = ba87d2ac320d10d293618c5dcb6dcb6fa61f9807edd20b3256238089d6f2c5c8`
   - `supervisor.py`: `sha256 = 123fc9204b8ec0b1408ed0b88c38cc0bb6885a0a9304dade806753007cac2422`
   - `assemble_stage6_release.py`: `sha256 = 7574c38ee8d951c0de85cd62ebc4fdbabdf507b7a605cbeae13896012ca8f1bc`
   - `docs/overnight/g3/architecture.json`: `sha256 = 38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc`
   - `src/cgra_domain_stage6.py`: `6bc483904fb6200a834d3bf8a648b9b71c960327b721a04603ec203657a392fa`
   - `src/cgra_encoding_stage6.py`: `a370dc4ee49807f165024e9b1a4bf919cca057c91a775ce26863b4f0a891180a`
   - `src/cgra_search_stage6.py`: `09b93587497c8ce27d9a7cd6579001e76be3e2326e40141214e2e4115d298065`
   - `src/cgra_physical_stage6.py`: `9880b47986d59da93d62c1fcff6162b2d67de19db8775c72125beaa483b77c41`

### 2.2 Pytest Suites

1. **Required Release & Adapter Suite:**
   ```zsh
   /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest \
     docs/overnight/supervisor/test_stage6_v2_adapter.py \
     docs/overnight/supervisor/test_stage6_adapter.py \
     docs/overnight/supervisor/test_stage6_release.py -v
   ```
   **Observed output:** `20 passed, 44 subtests passed in 7.82s` (Python 3.15.2, pytest 9.2.0; `test_draft_bind_seal_supervisor_check_only` executed live with pinned Original `/tmp/stage6-sat-mapit-original` and Stage 4 `~/.codex/worktrees/stage4/SAT-MapIt-Research` without skipping).

2. **Supervisor & S1–S3 Core Suite:**
   ```zsh
   /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest \
     docs/overnight/supervisor/test_supervisor.py \
     tests/minimum_ii/test_stage6_s1_domain.py \
     tests/minimum_ii/test_stage6_s2_encoding.py \
     tests/minimum_ii/test_stage6_s3_search_ra.py -v
   ```
   **Observed output:** `175 passed, 22 subtests passed in 28.51s`.

### 2.3 Independent Oracle, Baseline Isolation, `-I -S -B` Real-Benchmark Parity & Adversarial Validation

1. **Independent Backtracking Brute-Force Absolute-Time + RA Oracle (`540` checks):**
   - Verified `stage6_v2_adapter.solve_problem` against an independent pruned backtracking absolute-time + `register_allocation` oracle across 30 graphs (disconnected 2-component DFGs, fanout IR-clobbering graphs, asymmetric 3-PE chains, single-PE graphs, directed 3-PE rings, self-loops, `d in {0, 1, 2}` edges) × 3 contracts (`A0`, `A1 R=0`, `A1 R=1`) × all 6 candidate variants (`c03_d12`, `s1_only`, `s2_only`, `v2_all`, `v2_cegar`, `v2_cd19`).
   - **Observed output:** `Independent brute-force oracle parity PASSED: 540 solver checks across 30 graphs x 3 models x 6 candidate variants!`

2. **Baseline `v1` Tree Isolation, Original Provenance & Adversarial CLI Validation:**
   - Verified `42/42` files in `/tmp/stage6-sat-mapit-original` match `ORIGINAL_REVISION = 4c2b09452f6cfccd708449da9a2630a39fd32833` and `docs/stage6/20261214t180608z/raw/graph_provenance.csv`.
   - Verified `pin_mapper(..., BASELINE_REVISION)` exports `11` baseline `src/*.py` files at `e35462f9ba4d458ac224666489dc3434b60a2dec` with zero Stage 6 candidate files (`cgra_*_stage6.py`).
   - Verified `-I -S -B` isolated `stage6_v2_adapter.py` + `stage6_validator.py` E2E on `bit-count1` (`A1 R=4`, `v2_all`) passed (`VALID_M_ABSTRACT_RA_WITNESS`) and rejected `6/6` adversarial witness mutations (`bad_ii`, `moved_pe`, `stale_fold`, `bad_reg_count`, `missing_outreg`, `corrupt_channel`), plus verified fail-closed CLI guards (A0 rejects `--ra-timeout`, A1 requires `--ra-timeout > 0`, `draft_stage6_v2_rows.py` rejects non-ELF `--python`).

3. **Real Stage 6 Benchmark `-I -S -B` Parity + Witness Validation:**
   - Executed `stage6_v2_adapter.py` and `stage6_validator.py` with `-I -S -B` across:
     - `bit-count1` (`A0`, `A1 R=4`, `A1 R=10`): all **7 variants** (`v1` from pinned `e35462f9` + 6 candidates from `54304099`) returned `ii=3` and `VALID_PRE_RA_WITNESS` / `VALID_M_ABSTRACT_RA_WITNESS` (`0.058s–0.119s` for candidate variants; `2.198s–2.282s` for `v1`).
     - `reverse-bits1` (`A0`, `A1 R=4`): all **6 candidate variants** returned `ii=3` (`0.063s–0.303s`).
     - `sha-transform1` (`A0`, `A1 R=4`): `s1_only, s2_only, v2_all, v2_cegar, v2_cd19` returned `ii=3` (`0.071s–0.179s`); verified `s1_lb=3` analytically certifies `II=2` UNSAT (`difference_negative_cycle` certificate) while `c03_d12` (`mii=2`) scans `[2, 3]`.
     - `stringsearch1` (`A0`, `A1 R=4`): `s2_only, v2_all, v2_cegar, v2_cd19` returned `ii=2` (`0.075s–0.078s`).
     - `gsm1` (`A0`, `A1 R=4`): `v2_all, v2_cegar, v2_cd19` returned `ii=4` (`0.130s–0.278s`).
   - Verified S1 variable reduction across all 6 benchmarks including `sha11` (`II=8`: `18,096` offset vars / `H=88` -> `6,895` S1 vars / `H=35`).

4. **Full 270-Trial `draft -> bind -> seal -> supervisor CHECK_ONLY` Schema Verification:**
   - Executed `draft_stage6_v2_rows.py draft` with `--timeout 90 --validator-timeout 45 --ra-timeout 25 --cap 12 --repeats 3 --order-seed 6`, followed by `draft_stage6_v2_rows.py bind` (240-minute window, `cpu=0`), `assemble_stage6_release.seal`, and `supervisor.py --release-sha256 ...`.
   - **Observed outputs:**
     - `Total trials: 270` (`90 STAGE6_A0`, `180 STAGE6_A1_M_ABSTRACT`)
     - Variant counts: `{'v1': 54, 'c03_d12': 54, 's2_only': 54, 'v2_all': 54, 's1_only': 18, 'v2_cegar': 18, 'v2_cd19': 18}`
     - Contiguous paired blocks: `54` (`18` configs × `3` repeats; Round 1 blocks contain all 7 variants, Rounds 2–3 contain the 4 core variants, identical graph/architecture SHA-256 inside every block)
     - Isolation: `v1_revs={'e35462f9ba4d458ac224666489dc3434b60a2dec'}` (`mapper_sources/v1`), `cand_revs={'54304099159a6cc90d3aaaddb0237619c886c7f9'}` (`mapper_sources/candidate`)
     - `supervisor CHECK_ONLY`: `{"status": "CHECK_ONLY", "trials": 270, "hard_deadline": "2026-12-15T10:47:21+00:00"}`

---

## 3. Remaining Limitations & Operational Notes (Non-Blocking)

1. **A1 per-II CNF stats vs A0 stats (and direct S2 fast paths) (`LOW-02`):**
   - `s1_only`, `s2_only` (`a1`), `v2_all`, `v2_cegar` (`a1`), and `v2_cd19` record full per-II CNF metrics (`primary_variables`, `solver_variables`, `total_clauses`, `total_literals`, `encode_s`, `solve_s`, `ra_s`, `mappings_blocked`, `solver_stats`, plus `occ_vars` on factorized S2 variants).
   - For `v1` and `c03_d12`, `a0` emits full per-II CNF counts and `solver_stats`, whereas `a1` delegates to `solve_minimum_ii` and emits `horizon`, `domain` (on offset), `mappings_tested`, `mappings_blocked`, `sat_time_seconds`/`solve_s`, `ra_time_seconds`/`ra_s` without per-II CNF counts or `solver_stats`.
   - Additionally, `s2_only` (`a0`) and `v2_cegar` (`a0`) use the direct `stream_solve_fixed_ii` / `solve_lazy_c3_cegar` paths and emit CNF counts/timings while omitting `solver_stats` (and `iterations`/`cuts_added` for `v2_cegar` `a0`). Uniform cgroup `memory.peak` and process wall time are recorded for all 270 trials by `supervisor.py`.
2. **Abstract `M_abstract` contract boundary:**
   - `STAGE6_A0` and `STAGE6_A1_M_ABSTRACT` verify unit-latency, direct-connectivity placement and (for `a1`) periodic `M_abstract` register coloring (`always_write_or`, `read_before_write`). They make no claim about physical single-destination register allocation, operand ordering, constants, live-in/live-out, branch-last placement, or CGRA assembly emission.
3. **90s screening/confirmation cap, `cap=12`, and 240-minute window worst-case capacity:**
   - Production V2 enforces `timeout=90s`, `validator-timeout=45s`, `ra-timeout=25s`, and `max-ii=12`. All `TIMEOUT`, `OOM`, `II_LIMIT`, or unlaunched `NOT_RUN` trials remain in the denominator (`comparison_eligible=False`) and are never extrapolated as wins.
   - Under `STAGE6_RESERVE=1800s`, the 240-minute (`14,400s`) window provides `12,600s` (210 minutes) of dispatchable budget. While 5/6 kernels solve in sub-second runtimes under V2, if >140 trials saturated the full `90s` timeout simultaneously, `latest_launch` would safely hold tail rows as `NOT_RUN` prior to the flush reserve rather than violating `hard_deadline`.
   - `stage6_validator.py` certifies feasibility at the returned `ii`; `UNSAT` optimality below `returned_ii` relies on the reviewed mapper and S1/S2/S3 search implementations (`certified_lower_bound`, `cgra_min_ii_verified`, `cgra_encoding_stage6`, `cgra_search_stage6`).
4. **Fresh Linux VM draft required before sealing (`LOW-01`):**
   - Before production execution on `cgra`, invoke `draft_stage6_v2_rows.py draft` cleanly on `cgra` (recommended with `python3 -B` to prevent `.pyc` drift inside `docs/overnight/supervisor/__pycache__`) pinning the Linux ELF Python interpreter, `--adapter-revision 54304099159a6cc90d3aaaddb0237619c886c7f9`, `--candidate-revision 54304099159a6cc90d3aaaddb0237619c886c7f9`, `--timeout 90 --validator-timeout 45 --ra-timeout 25 --cap 12 --repeats 3 --order-seed 6`, bind the 240-minute window with the matching `STAGE6_ROW_COMPARABILITY` certificate on the Linux `rows_sha256`, seal via `assemble_stage6_release.py`, and schedule `guest_batch_cutoff.sh` at `hard_deadline`.

---

## 4. Machine-Readable Summary

```json
{
  "reviewer": "agy-independent-reviewer-pro",
  "review_id": "agy-v2-review-20261215",
  "pinned_head_sha": "54304099159a6cc90d3aaaddb0237619c886c7f9",
  "decision": "APPROVED",
  "score": 96,
  "high": 0,
  "critical": 0,
  "gates": {
    "G0": "APPROVED",
    "G1": "APPROVED",
    "G2": "APPROVED",
    "G3": "APPROVED",
    "G4": "APPROVED",
    "G5": "APPROVED_FOR_V2_BINDING",
    "STAGE6_ROW_COMPARABILITY": "APPROVED_WITH_LINUX_PROD_DRAFT"
  }
}
```
