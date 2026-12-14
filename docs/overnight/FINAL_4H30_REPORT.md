# SAT-MapIt — Final 4.5-Hour Orchestration Report (`2026-12-14`)

- **Execution window:** `2026-12-14T02:00:29Z` – `2026-12-14T06:30:29Z` (`09:00:29 – 13:30:29 ICT`)
- **Final dispatch freeze & reporting window:** All VM dispatches stopped cleanly at `05:44:55Z` (`12:44:55 ICT`), preserving full margin before the `13:10:29 ICT` flush reserve and `13:30:29 ICT` hard stop.
- **Orchestrator & Cross-Provider Verification:** Antigravity (Gemini 4 orchestrator + independent G3 v1 / G4 reviewers) and OpenAI Codex CLI (`codex-cli 0.172.0` / `gpt-6.2-sol`, ChatGPT Plus, independent G3 v2, G3 Full-RA, and G7 workbook reviewers).
- **Accepted Stage 4 baseline (`src/`, `tests/`):** `120fe154d80eab7caf987bde697bdff957aae1ff` — **unmodified (`git diff origin/main -- src/ tests/` is empty)**.

---

## Executive Summary

Under the owner scope clarification prioritizing **controlled comparative evaluation on GCP VM `cgra`** (`Intel Xeon Platinum 8581C`, Ubuntu 22.04.5 LTS, `cpu_id=0`, delegated systemd cgroup v2 `memory.max=8 GiB`, `memory.swap.max=0`, `pids.max=64`), we executed **16 controlled benchmark queues** totaling **215 ledger rows**: **145 executed trials**, **139 independently validated `MAPPED` witnesses (`VALID_PRE_RA_WITNESS`)**, **6 preserved cgroup `OOM` kills**, and **70 `NOT_RUN`** remaining queue slots. Across both **Pre-RA (`SAT-MapIt-Lite` `65f042e4` vs `Research Stage 4` `120fe154`)** and **Full-RA (`SAT-MapIt Original` `4c2b0945` vs `Research Stage 4` `120fe154`, `R in {4, 10}`)** cohorts, every contract invariant, witness check, and cohort separation held without fabricating missing ratios or suppressing failures.

Key quantitative finding across **11 production matched II comparison groups** (plus **1 Stage 4 pilot group**): **2 Research wins, 9 ties, 0 losses**. Specifically, in full-RA comparative evaluation at both `R=4` and `R=10`, **Research Stage 4 achieves strictly lower minimum Initiation Interval on `bit-count1` (`II=3` vs Author Original `II=4`, `-25.0%` cycles)**, while tying Author `Original` (`II=3`) on `reverse-bits1` and `sha-transform1` and tying Author `Lite` across all 5 dual-validated pre-RA benchmarks (`bit-count1 II=3`, `reverse-bits1 II=3`, `stringsearch1 II=2`, `sha-transform1 II=3`, `gsm1 II=4`). Conversely, controlled runs exposed three Stage 4 scalability limits under an 8 GiB cap (`exit_code = -9`, `oom_kill = 1`, `memory.peak = 8,589,934,592` B for OOMs): `sha11` (`OOM` at `76.501–76.857s`, source-inferred `encode_C3` blowup at `off_H=88`), `gsm1` (`II=4` pre-RA takes `896.543s` median with `6,016,634` clauses), and `stringsearch1` full-RA (`70.937s`/`71.499s` `OOM`, source-inferred `LEGACY_DOMAIN_PLACEMENTS = 20_000` fallback in `src/cgra_min_ii_verified.py:145`).

---

## Answers to the 5 Mandatory Research Questions

### 1. Where did each benchmark come from?
Six of seven legacy benchmarks come from the public upstream **`SAT-MapIt-Lite` (`65f042e4f1e8cf488b366cbc58a5daeea9a308f4`)** and **`SAT-MapIt Original` (`4c2b09452f6cfccd708449da9a2630a39fd32833`)** repositories (`https://github.com/CristianTirelli/SAT-MapIt`), covering all 7 role artifacts per benchmark (`_nodes`, `_edges`, `_liveinnodes`, `_liveoutnodes`, `_livein_edges`, `_liveout_edges`, `_constants`) and pinned `4x4` torus `architecture.json` (`38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc`). Complete URLs, paths, record counts, and SHA-256 digests are recorded in [`docs/overnight/results/benchmark_provenance.csv`](results/benchmark_provenance.csv), [`docs/overnight/g3/candidate_v2.json`](g3/candidate_v2.json), [`docs/overnight/g3/original_ra_candidate.json`](g3/original_ra_candidate.json), and [`docs/overnight/BENCHMARK_PROVENANCE_REPORT.md`](BENCHMARK_PROVENANCE_REPORT.md). A 7th legacy pair (`isqrt321`) contains a duplicate ordered edge pair (`dup=1`) and was explicitly excluded (`14_Blockers`). Additional CCF historical DFGs are cataloged in Stage 5A (`benchmark_manifest.json`) without verified 7-file full-RA equivalents.

### 2. Is it authoritative?
**Yes for controlled comparative evaluation (`INDEPENDENT_EVALUATION`), no for DATE 2023 historical identity.** All 6 executed DFGs come directly from the official author repositories at pinned commits `65f042e4` (`Lite`) and `4c2b0945` (`Original`), with `_nodes`, `_edges`, and all 42 legacy role files verified by exact SHA-256 against the contracts ([`test_original_ra_contract.py`](g3/test_original_ra_contract.py) locally on `Lite`; `supervisor.py` on `cgra` against pinned `Original 4c2b0945` and `Lite 65f042e4`). All **11 unresolved historical input records** retain their unresolved DATE provenance status cleanly outside the author-repository fixture cohort.

### 3. Is it exactly the benchmark used by the paper authors?
**No — UNVERIFIED / `BLOCKED` for DATE 2023 identity.** As established by the approved Stage 5A research audit (`c8343553`, 94/100), none of the 44 published DATE 2023 configurations (`02_Published_DATE_2023`) has run-linked source-loop extraction and historical IR identity back to the DATE 2023 paper binaries. Accordingly, every executed trial manifest records `paper_input_verified = false`, the contracts and `14_Blockers` table preserve `date_eligibility = BLOCKED` / `DATE = BLOCKED`, every trial runs under `cohort = INDEPENDENT_EVALUATION`, and zero results mix into `PUBLISHED_DATE_2023`.

### 4. Is the comparison scientifically valid?
**Yes for achieved Initiation Interval (`II`) within the independently approved G3 contracts (`ii_comparable = true`); intentionally ineligible for wall-clock speedup ratios (`runtime_comparable = false`).**
- **Pre-RA contract (`lite-research-stage4-pre-ra-v2`, Codex 96/100 `APPROVED`):** Compares `SAT-MapIt-Lite` (`65f042e4`) vs `SAT-MapIt-Research Stage 4` (`120fe154`, `offset_time_domains` + `build_offset_problem` with PySAT `g3`) on identical normalized node/edge pairs and `4x4` torus topology (`max_II = 50`). Every `MAPPED` placement is independently validated offline by [`check_contract.py`](g3/check_contract.py) against `src/fixed_ii_reference.validate_mapping`.
- **Full-RA contract (`original-research-stage4-ra-v1`, Codex 100/100 `APPROVED`):** Compares `SAT-MapIt Original` (`4c2b0945`, `Mapper.findMapping + generateInstructions + RegisterAllocator.generateMapping + printAssembly` on all 7 legacy files) vs `SAT-MapIt-Research Stage 4` (`120fe154`, `solve_minimum_ii` under `M_abstract`, `g3`) at `R in {4, 10}`. Every `MAPPED` output is independently validated by [`check_ra_witness.py`](g3/check_ra_witness.py) (re-running `register_allocation` under `M_abstract` for Research; verifying physical registers `< R`, schedule/kernel coverage, and assembly return for Original — distinguishing partial physical RA + assembly vs `M_abstract` proven-feasible RA).
- **Why `runtime_comparable = false`:** Author tools use Z3 SMT + kernel-mobility bounds (`Lite`/`Original`), whereas Research uses PySAT Glucose3 + explicit `M_abstract` / offset-domain CNF + exact min-II UNSAT lower-bound proofs. Measured wall times and peak RSS are reported transparently (`06_Comparison_Runtime`, `08_SAT_Metrics`), with `author_div_research_speedup` left strictly blank.

### 5. What are the actual II, runtime, optimality and solver metrics?

#### A. Production Pre-RA Comparison (`SAT-MapIt-Lite 65f042e4` vs `Research Stage 4 120fe154`, `M_abstract` Pre-RA)

| Benchmark | \|V\|/\|E\| | `MII` (Res/Rec) | Lite II (valid/tot) | Research II (valid/tot) | ΔII | Lite Med Time (s) | Research Med Time (s) | Research Vars / Clauses / SAT Calls (`MII..II`) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `bit-count1` | 6/7 | 3 (1/3) | **3** (10/10) | **3** (10/10) | 0 | 0.460 | 0.210 | 448 / 67,477 / 1 |
| `reverse-bits1` | 9/10 | 3 (1/3) | **3** (10/10) | **3** (10/10) | 0 | 0.309 | 0.562 | 880 / 255,471 / 1 |
| `stringsearch1` | 15/17 | 2 (1/2) | **2** (10/10) | **2** (10/10) | 0 | 3.267 | 1.213 | 1,712 / 580,212 / 1 |
| `sha-transform1` | 25/29 | 2 (2/2) | **3** (11/20) | **3** (10/20) | 0 | 7.070 | 11.029 | 3,216 / 3,032,290 / 2 (`II=2` UNSAT, `II=3` SAT) |
| `gsm1` | 14/20 | 3 (1/3) | **4** (6/19) | **4** (6/19) | 0 | 4.368 | 896.543 | 3,104 / 6,016,634 / 2 (`II=3` UNSAT, `II=4` SAT) |
| `sha11` | 25/33 | 8 (2/8) | **8** (1/10) | **OOM** (0/10) | — | 9.230 | 76.857 (8 GiB kill) | `exit=-9, oom_kill=1` (`off_H=88`, 18,096 pvars; inferred `encode_C3` blowup) |

*(Plus Pilot G5 on `stringsearch1`: Stage 2 `solve_fixed_ii` hit `OOM` at `78.757s` / `8 GiB`, while Stage 4 validated `II=2` in `1.218s` / `142.76 MiB` vs Lite `II=2` in `3.219s`.)*

#### B. Production Full-RA Comparison (`SAT-MapIt Original 4c2b0945` vs `Research Stage 4 solve_minimum_ii 120fe154`, `R in {4, 10}`)

| Benchmark | `R` | Original II (valid/tot) | Research II (valid/tot) | ΔII (Orig − Res) | Orig Med Time (s) | Research Med Time (s) | Notes & Scope |
|---|---:|---:|---:|---:|---:|---:|---|
| `bit-count1` | 4 | **4** (3/3) | **3** (3/3) | **+1 (-25.0%)** | 0.760 | 3.070 | Research achieves `II=3` (proven min II, `sat_s=0.078s` med, `ra_s=0.0001s`); Original returns `II=4` (Z3 counters uninstrumented) |
| `bit-count1` | 10 | **4** (3/3) | **3** (3/3) | **+1 (-25.0%)** | 0.762 | 3.114 | Research achieves `II=3`; Original returns `II=4` |
| `reverse-bits1` | 4 | **3** (3/3) | **3** (3/3) | 0 | 0.361 | 14.388 | Tie at `II=3` (`sat_s=0.468s`, `ra_s=0.0001s`) |
| `reverse-bits1` | 10 | **3** (3/3) | **3** (3/3) | 0 | 0.359 | 14.347 | Tie at `II=3` (`sat_s=0.464s`, `ra_s=0.0001s`) |
| `sha-transform1` | 4 | **3** (3/3) | **3** (3/4) | 0 | 7.327 | 10.487 | Tie at `II=3` (`II=2` UNSAT; `sat_s=3.605s`, `ra_s=0.0002s`, `~724.6 MiB`) |
| `sha-transform1` | 10 | **3** (3/3) | **3** (3/4) | 0 | 7.176 | 10.535 | Tie at `II=3` (`II=2` UNSAT; `sat_s=3.633s`, `ra_s=0.0002s`, `~724.6 MiB`) |
| `stringsearch1` | 4, 10 | **2** (1/1 each) | **OOM** (0/1, 0/2) | — | 3.317 / 3.369 | 70.937 / 71.499 (8 GiB kill) | `exit=-9, oom_kill=1` (inferred Stage 2 fallback via `LEGACY_DOMAIN_PLACEMENTS = 20_000`) |
| `sha11` | 4, 10 | **8** (1/1 each) | **OOM** (0/2 each) | — | 9.481 / 9.642 | 76.501 / 76.586 (8 GiB kill) | `exit=-9, oom_kill=1` (inferred `encode_C3` blowup at `off_H=88`) |
| `gsm1` | 4, 10 | **4** (1/1 each) | **NOT_RUN** (0/1 each) | — | 4.218 / 4.218 | — | Unexecuted in full-RA (pre-RA required ~897s/trial; prioritized reserve window) |

---

## Baseline Status Across Non-Primary Baselines

- **RAMP (`CCF v1.00 / v2.0`):** Remains unexecuted in production comparison; LLVM-IR compilation/dependency pipeline compatibility analysis documented in [`docs/overnight/RAMP_COMPATIBILITY_ANALYSIS.md`](RAMP_COMPATIBILITY_ANALYSIS.md).
- **PathSeeker:** `BLOCKED` (no authenticated author repository, revision, or executable entrypoint available).

---

## Remaining Blockers & Resumable Queue

1. **Research Full-RA `gsm1` (`R=4, 10`):** Unexecuted (`NOT_RUN`); resumable with `timeout=1800` inside `prod_ra_res_large.json`.
2. **Untested Optimization Hypotheses for Future Separately-Versioned `v2` Variant (`src/` untouched here):**
   - Lower `LEGACY_DOMAIN_PLACEMENTS` (`20,000 -> 0`) in `src/cgra_min_ii_verified.py` (hypothesis to avoid `stringsearch1`-class Stage 2 fallback).
   - Tighten `offset_time_domains` (`src/minimum_ii_domain.py`) using ASAP/ALAP / recurrence bounds and replace explicit `O(H^3)` `encode_C3` clause materialization (hypotheses for `sha11` and `gsm1`).
3. **44 DATE 2023 configurations & PathSeeker:** Permanently marked `BLOCKED` pending author artifact release.
4. **RAMP integration:** Pending separate multi-version IR/DFG extraction contract.

---

## Artifact Checksums (`docs/overnight/results/SHA256SUMS`)

- `SAT_MapIt_Benchmark_Results.xlsx`: `388b26b6edff583d54ad7501f098a4c3ed7f2e05cfb8ea49720df4f509905a40`
- `benchmark_provenance.csv`: `16e61a20ff4ad1c68ae7a44bbb8bab9cb9432edb920aa3ba64cb866dad3a67a6`
- `blocked_rows.csv`: `c2ce408f32860ecbe62684e3d94b9acaba1533272dbbaa66b6d7756bc18b2cc0`
- `comparison_ii.csv`: `895f4701f7c822610981c31ba00574138ed72f850082b09615e0c8a0924edc80`
- `comparison_runtime.csv`: `5576a2a6d1b40f696aab06333fc8315582ed514009548190e9339bcc0bfaec37`
- `published_date_2023.csv`: `53bbe8cb554536114dfd2375941f5a78dbe029ee3cdd9d15e728525dc204bced`
- `raw_trials.csv`: `d6d96d62280fd70f4a08cce8078a0ef748cc667b0cb0813afcc59e3fda0f2270`
- `raw_trials.jsonl`: `fa482193f1f0a27367a2d86c70b12c1e3a87dfe6996a2e14f10613427cad7b03`
- `witness_validation.csv`: `620f7c0b9b954fe6f5008cfa5fe457d6b95d631562ad4514fa1b01dfbb786af3`
