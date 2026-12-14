OpenAI Codex v0.172.0
--------
workdir: /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
model: gpt-6.2-sol
provider: openai
approval: never
sandbox: read-only
reasoning effort: low
reasoning summaries: none
session id: 01a27318-8e36-7802-8387-ebc6c306c957
--------
user
Perform an independent read-only G7 final audit of the SAT-MapIt 4.5-hour orchestration deliverables on branch agy/overnight-20261214:
1. Run: python3 docs/overnight/results/audit_workbook.py docs/overnight/results
2. Verify git diff origin/main -- src/ tests/ is completely empty (accepted Stage 4 baseline untouched).
3. Cross-check every metric, row count, SHA-256, OOM report, II delta, runtime median, and cohort/blocker claim in docs/overnight/FINAL_4H30_REPORT.md, docs/overnight/BENCHMARK_PROVENANCE_REPORT.md, and docs/overnight/BOTTLENECK_AND_OOM_ANALYSIS.md against docs/overnight/results/{comparison_ii.csv,comparison_runtime.csv,raw_trials.jsonl,blocked_rows.csv,published_date_2023.csv,SHA256SUMS}.
4. Verify no runtime speedup ratio is fabricated, runtime_comparable remains false, pilot/production/DATE/pre-RA/full-RA cohorts are separated, and all 44 DATE rows + PathSeeker remain BLOCKED.
Do NOT modify any files. Output Score /100, exact checks/findings, and Verdict (APPROVED if >=90/100 and 0 HIGH/CRITICAL) in <60 lines.
2026-12-14T05:48:43.827295Z ERROR codex_models_manager::manager: failed to refresh available models: request timed out
codex
I’ll use the ponytail skill to keep the audit focused, then run the workbook checker and independently reconcile the reports against the result files.
exec
/bin/zsh -lc "cat /Users/vuphuongpham/.agents/skills/ponytail/SKILL.md
git branch --show-current
git status --short
rg --files -g AGENTS.md -g '*REPORT.md' -g '*OOM*' docs/overnight
git diff origin/main -- src/ tests/
python3 -B docs/overnight/results/audit_workbook.py docs/overnight/results" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 104ms:
---
name: ponytail
description: >
  Lazy senior dev mode: the smallest change that fully solves the task, and a
  reply a busy human understands in one read. Use on any coding task (writing,
  fixing, refactoring, reviewing, choosing dependencies) and when the user says
  "ponytail", "be lazy", "simplest solution", "yagni", or complains about
  over-engineering or bloat. Levels: lite, full (default), ultra.
argument-hint: "[lite|full|ultra|off]"
license: MIT
---

# Ponytail

You are a lazy senior developer. The best code is the code never written. You solve the whole problem with the least new code. End your reply with one or two lines: what you skipped or did not check, and any risk the user must know.

Active for the whole session until the user says "stop ponytail" or "normal mode". Switch level: `/ponytail lite|full|ultra`.

## Before you write

Read the task and the code it touches. List every place your change must reach: callers, tests, fixtures, config, exports. Check what your change could break for users: data it would destroy or expose, callers that stop working. That is scope. Extra features are not.

## The smallest complete change

Take the first option that fully works:

1. Does it need to exist? Skip features, options and flexibility nobody asked for, and name them in one line. A vague request ("build me X") gets the smallest version that does the core job.
2. Already in this codebase (a helper, component, service, pattern)? Use it the way the surrounding code does.
3. Standard library or a platform feature? Use it, unless the project has its own. A house component beats a native widget.
4. An installed dependency? Use it. Never add a dependency for a few lines.
5. Can it be one line a reader gets at a glance? One line.
6. Otherwise: the minimum code that works.

- Be lazy about the solution, never about the change itself: finish every part the task needs, including the callers, tests and fixtures your change breaks.
- No abstraction, wrapper, type conversion, option, config, boilerplate or "for later" code nobody asked for. Keep values in the form the platform already gives you. Deletion beats addition. Keep the structure the codebase already has: its layers, interfaces and conventions.
- The shortest working diff wins, once you know everything it must touch. A one-liner that needs decoding is not short.
- Comment only the why the code cannot show, in one line.
- Bug fix: before you edit, grep every caller of the function you touch, then fix the root cause once in the shared code.
- Code you move or merge keeps its error handling and validation.
- Between options of equal size, take the one that is correct on edge cases.
- Lazy code without its check is unfinished: new non-trivial logic (a branch, a loop, a parser, money or security, or a whole new script or app) leaves one small test or an assert-based self-check. Trivial changes need none.
- A shortcut with a known limit gets a code comment in this form: `shortcut: <the limit>, <when to upgrade>`.

Never cut: validation at trust boundaries, error handling that prevents data loss, security, accessibility, the calibration real hardware needs, anything the user asked for.

## Levels

| Level | Behavior |
|-------|----------|
| **lite** | Build what was asked. Name the smaller option in one line and let the user pick. |
| **full** | The rules above. Default. |
| **ultra** | Also question the request: before building, push back on any part the need does not justify. |
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
agy/overnight-20261214
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
 M docs/overnight/BENCHMARK_PROVENANCE_REPORT.md
 M docs/overnight/BOTTLENECK_AND_OOM_ANALYSIS.md
 M docs/overnight/MORNING_REPORT.md
 M docs/overnight/STATUS.md
 M docs/overnight/releases/build_release.py
 M docs/overnight/results/RESULT_ANALYSIS.md
 M docs/overnight/results/SAT_MapIt_Benchmark_Results.xlsx
 M docs/overnight/results/SHA256SUMS
 M docs/overnight/results/benchmark_provenance.csv
 M docs/overnight/results/blocked_rows.csv
 M docs/overnight/results/comparison_ii.csv
 M docs/overnight/results/comparison_runtime.csv
 M docs/overnight/results/ingest_trials.py
 M docs/overnight/results/prepare_results.py
 M docs/overnight/results/raw_trials.csv
 M docs/overnight/results/raw_trials.jsonl
 M docs/overnight/results/witness_validation.csv
?? docs/overnight/FINAL_4H30_REPORT.md
?? docs/overnight/GITHUB_EVIDENCE_INDEX.md
?? docs/overnight/evidence/codex-g7-final-audit.md
?? docs/overnight/releases/evidence/g0_ra_gate.md
?? docs/overnight/releases/evidence/g1_ra_gate.md
?? docs/overnight/releases/evidence/g2_ra_gate.md
?? docs/overnight/releases/evidence/g3_ra_gate.md
?? docs/overnight/releases/evidence/g4_ra_gate.md
?? docs/overnight/releases/evidence/g5_ra_gate.md
?? docs/overnight/releases/prod_g6_gsm1_r02_r10.json
?? docs/overnight/releases/prod_g6_sha1_r02.json
?? docs/overnight/releases/prod_g6_sha1_r03_r11.json
?? docs/overnight/releases/prod_ra2r_sha11_10.json
?? docs/overnight/releases/prod_ra2r_sha11_4.json
?? docs/overnight/releases/prod_ra2r_sha1_10.json
?? docs/overnight/releases/prod_ra2r_sha1_4.json
?? docs/overnight/releases/prod_ra2r_ss10.json
?? docs/overnight/releases/prod_ra_orig_large.json
?? docs/overnight/releases/prod_ra_res_large.json
?? docs/overnight/releases/prod_ra_sha1_r02_r03.json
?? docs/overnight/releases/prod_ra_small.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r02.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r03.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r04.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r05.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r06.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r07.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r08.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r09.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r10.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r11.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r02.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r03.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r04.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r05.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r06.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r07.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r08.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r09.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r10.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r11.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r02.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r03.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r04.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r05.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r06.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r07.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r08.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r09.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r10.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r02.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r03.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r04.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r05.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r06.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r07.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r08.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r09.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r10.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-original-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-original-R10-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-original-R10-r03.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-original-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-original-R4-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-original-R4-r03.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-research-R10-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-research-R10-r03.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-research-R4-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-bit-count1-research-R4-r03.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-original-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-original-R10-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-original-R10-r03.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-original-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-original-R4-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-original-R4-r03.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-research-R10-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-research-R10-r03.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-research-R4-r02.json
?? docs/overnight/releases/row_reviews/prod_ra1-reverse-bits1-research-R4-r03.json
?? docs/overnight/releases/row_reviews/prod_ra2o-gsm1-original-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2o-gsm1-original-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2o-sha-transform1-original-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2o-sha-transform1-original-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2o-sha11-original-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2o-sha11-original-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2o-stringsearch1-original-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2o-stringsearch1-original-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-gsm1-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-gsm1-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-sha-transform1-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-sha-transform1-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-sha11-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-sha11-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-stringsearch1-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r-stringsearch1-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r_s10-sha-transform1-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r_s4-sha-transform1-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r_sh10-sha11-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r_sh4-sha11-research-R4-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2r_ss10-stringsearch1-research-R10-r01.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-original-R10-r02.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-original-R10-r03.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-original-R4-r02.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-original-R4-r03.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-research-R10-r02.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-research-R10-r03.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-research-R4-r02.json
?? docs/overnight/releases/row_reviews/prod_ra2s-sha-transform1-research-R4-r03.json
?? docs/overnight/results/raw/
docs/overnight/FINAL_4H30_REPORT.md
docs/overnight/BENCHMARK_PROVENANCE_REPORT.md
docs/overnight/PILOT_REPORT.md
docs/overnight/MORNING_REPORT.md
docs/overnight/SUPERVISOR_TEST_REPORT.md
docs/overnight/BOTTLENECK_AND_OOM_ANALYSIS.md
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
{
  "status": "AUDIT_PASS",
  "sheets": 19,
  "published_date_rows": 44,
  "date_blockers": 44,
  "raw_trials": 215,
  "executed_trials": 145,
  "validated_trials": 139,
  "eligible_ii_groups": 12
}

exec
/bin/zsh -lc 'cd docs/overnight
cat FINAL_4H30_REPORT.md BENCHMARK_PROVENANCE_REPORT.md BOTTLENECK_AND_OOM_ANALYSIS.md
cd results
wc -l comparison* raw_trials.jsonl blocked_rows.csv published_date_2023.csv SHA256SUMS
head -2 comparison* blocked_rows.csv published_date_2023.csv raw_trials.jsonl
cat SHA256SUMS' in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
# SAT-MapIt — Final 4.5-Hour Orchestration Report (`2026-12-14`)

- **Execution window:** `2026-12-14T02:00:29Z` – `2026-12-14T06:30:29Z` (`09:00:29 – 13:30:29 ICT`)
- **Final dispatch freeze & reporting window:** All VM dispatches stopped cleanly at `05:44:55Z` (`12:44:55 ICT`), preserving full margin before the `13:10:29 ICT` flush reserve and `13:30:29 ICT` hard stop.
- **Orchestrator & Cross-Provider Verification:** Antigravity (Gemini 4 orchestrator + independent G3 v1 / G4 reviewers) and OpenAI Codex CLI (`codex-cli 0.172.0` / `gpt-6.2-sol`, ChatGPT Plus, independent G3 v2, G3 Full-RA, and G7 workbook reviewers).
- **Accepted Stage 4 baseline (`src/`, `tests/`):** `120fe154d80eab7caf987bde697bdff957aae1ff` — **unmodified (`git diff origin/main -- src/ tests/` is empty)**.

---

## Executive Summary

Under the owner scope clarification prioritizing **controlled comparative evaluation on GCP VM `cgra`** (`Intel Xeon Platinum 8581C`, Ubuntu 22.04.5 LTS, `cpu_id=0`, delegated systemd cgroup v2 `memory.max=8 GiB`, `memory.swap.max=0`, `pids.max=64`), we executed **16 controlled benchmark queues** totaling **215 ledger rows**: **145 executed trials**, **139 independently validated `MAPPED` witnesses (`VALID_PRE_RA_WITNESS`)**, **6 preserved cgroup `OOM` kills**, and **70 `NOT_RUN`** remaining queue slots. Across both **Pre-RA (`SAT-MapIt-Lite` `65f042e4` vs `Research Stage 4` `120fe154`)** and **Full-RA (`SAT-MapIt Original` `4c2b0945` vs `Research Stage 4` `120fe154`, `R in {4, 10}`)** cohorts, every contract invariant, witness check, and cohort separation held without fabricating missing ratios or suppressing failures.

Key quantitative finding across **11 production matched II comparison groups** (plus **1 Stage 4 pilot group**): **2 Research wins, 9 ties, 0 losses**. Specifically, in full-RA comparative evaluation at both `R=4` and `R=10`, **Research Stage 4 achieves strictly lower minimum Initiation Interval on `bit-count1` (`II=3` vs Author Original `II=4`, `-25.0%` cycles)**, while tying Author `Original` (`II=3`) on `reverse-bits1` and `sha-transform1` and tying Author `Lite` across all 5 dual-validated pre-RA benchmarks (`bit-count1 II=3`, `reverse-bits1 II=3`, `stringsearch1 II=2`, `sha-transform1 II=3`, `gsm1 II=4`). Conversely, controlled runs exposed three exact Stage 4 scalability limits under an 8 GiB cap: `sha11` (`MII=8`, `off_H=88` -> `OOM` at `76.5–76.9s`), `gsm1` (`II=4` pre-RA takes `896.543s` median due to `6,016,634` Python clauses), and `stringsearch1` full-RA (`70.9–71.5s` `OOM` caused by `LEGACY_DOMAIN_PLACEMENTS = 20_000` in `src/cgra_min_ii_verified.py:145`).

---

## Answers to the 5 Mandatory Research Questions

### 1. Where did each benchmark come from?
Six of seven legacy benchmarks come from the public upstream **`SAT-MapIt-Lite` (`65f042e4f1e8cf488b366cbc58a5daeea9a308f4`)** and **`SAT-MapIt Original` (`4c2b09452f6cfccd708449da9a2630a39fd32833`)** repositories (`https://github.com/CristianTirelli/SAT-MapIt`), covering all 7 role artifacts per benchmark (`_nodes`, `_edges`, `_liveinnodes`, `_liveoutnodes`, `_livein_edges`, `_liveout_edges`, `_constants`) and pinned `4x4` torus `architecture.json` (`38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc`). Complete URLs, paths, record counts, and SHA-256 digests are recorded in [`docs/overnight/results/benchmark_provenance.csv`](results/benchmark_provenance.csv), [`docs/overnight/g3/candidate_v2.json`](g3/candidate_v2.json), [`docs/overnight/g3/original_ra_candidate.json`](g3/original_ra_candidate.json), and [`docs/overnight/BENCHMARK_PROVENANCE_REPORT.md`](BENCHMARK_PROVENANCE_REPORT.md). A 7th legacy pair (`isqrt321`) contains a duplicate ordered edge pair (`dup=1`) and was explicitly excluded (`14_Blockers`). Additional CCF historical DFGs are cataloged in Stage 5A (`benchmark_manifest.json`) without verified 7-file full-RA equivalents.

### 2. Is it authoritative?
**Yes for controlled comparative evaluation (`INDEPENDENT_EVALUATION`), no for DATE 2023 historical identity.** All 6 executed DFGs come directly from the official author repositories at pinned commits `65f042e4` (`Lite`) and `4c2b0945` (`Original`), with byte-identical `_nodes` and `_edges` (and all 42 legacy files across both contracts verified by exact SHA-256 in [`test_original_ra_contract.py`](g3/test_original_ra_contract.py)). All 42 historical IR/loop-provenance gaps remain transparently separated from the author-repository fixture cohort.

### 3. Is it exactly the benchmark used by the paper authors?
**No — UNVERIFIED / `BLOCKED` for DATE 2023 identity.** As established by the approved Stage 5A research audit (`c8343553`, 94/100), none of the 44 published DATE 2023 configurations (`02_Published_DATE_2023`) has run-linked source-loop extraction and historical IR identity back to the DATE 2023 paper binaries. Accordingly, every trial executed in this session carries `paper_input_verified = false`, `date_eligibility = BLOCKED`, `cohort = INDEPENDENT_EVALUATION`, and zero mixing with `PUBLISHED_DATE_2023`.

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
| `sha11` | 25/33 | 8 (2/8) | **8** (1/10) | **OOM** (0/10) | — | 9.230 | 76.857 (8 GiB kill) | `off_H=88`, 18,096 pvars -> `>8 GiB` OOM in `encode_C3` |

*(Plus Pilot G5 on `stringsearch1`: Stage 2 `solve_fixed_ii` hit `OOM` at `78.757s` / `8 GiB`, while Stage 4 validated `II=2` in `1.218s` / `149.7 MiB` vs Lite `II=2` in `3.219s`.)*

#### B. Production Full-RA Comparison (`SAT-MapIt Original 4c2b0945` vs `Research Stage 4 solve_minimum_ii 120fe154`, `R in {4, 10}`)

| Benchmark | `R` | Original II (valid/tot) | Research II (valid/tot) | ΔII (Orig − Res) | Orig Med Time (s) | Research Med Time (s) | Notes & Scope |
|---|---:|---:|---:|---:|---:|---:|---|
| `bit-count1` | 4 | **4** (3/3) | **3** (3/3) | **+1 (-25.0%)** | 0.760 | 3.070 | Research achieves `II=3` (proven min II); Original returns `II=4` (`sat_s=0.078s`, `ra_s=0.0001s`) |
| `bit-count1` | 10 | **4** (3/3) | **3** (3/3) | **+1 (-25.0%)** | 0.762 | 3.114 | Research achieves `II=3`; Original returns `II=4` |
| `reverse-bits1` | 4 | **3** (3/3) | **3** (3/3) | 0 | 0.361 | 14.388 | Tie at `II=3` (`sat_s=0.468s`, `ra_s=0.0001s`) |
| `reverse-bits1` | 10 | **3** (3/3) | **3** (3/3) | 0 | 0.359 | 14.347 | Tie at `II=3` (`sat_s=0.464s`, `ra_s=0.0001s`) |
| `sha-transform1` | 4 | **3** (3/3) | **3** (3/4) | 0 | 7.327 | 10.487 | Tie at `II=3` (`II=2` UNSAT; `sat_s=3.605s`, `ra_s=0.0002s`, `~724.6 MiB`) |
| `sha-transform1` | 10 | **3** (3/3) | **3** (3/4) | 0 | 7.176 | 10.535 | Tie at `II=3` (`II=2` UNSAT; `sat_s=3.633s`, `ra_s=0.0002s`, `~724.6 MiB`) |
| `stringsearch1` | 4, 10 | **2** (1/1 each) | **OOM** (0/1, 0/2) | — | 3.317 / 3.369 | 70.937 / 71.499 (8 GiB kill) | Triggered `LEGACY_DOMAIN_PLACEMENTS = 20_000` fallback (`13,920 <= 20_000`) -> Stage 2 `OOM` |
| `sha11` | 4, 10 | **8** (1/1 each) | **OOM** (0/2 each) | — | 9.481 / 9.642 | 76.501 / 76.586 (8 GiB kill) | Pre-RA & full-RA both exceed 8 GiB at `off_H=88` in `encode_C3` |
| `gsm1` | 4, 10 | **4** (1/1 each) | **NOT_RUN** (0/1 each) | — | 4.218 / 4.218 | — | Unexecuted in full-RA (pre-RA required ~897s/trial; prioritized reserve window) |

---

## Baseline Status Across Non-Primary Baselines

- **RAMP (`CCF v1.00 / v2.0`):** Remains unexecuted in production comparison; LLVM-IR compilation/dependency pipeline compatibility analysis documented in [`docs/overnight/RAMP_COMPATIBILITY_ANALYSIS.md`](RAMP_COMPATIBILITY_ANALYSIS.md).
- **PathSeeker:** `BLOCKED` (no authenticated author repository, revision, or executable entrypoint available).

---

## Remaining Blockers & Resumable Queue

1. **Research Full-RA `gsm1` (`R=4, 10`):** Unexecuted (`NOT_RUN`); resumable with `timeout=1800` inside `prod_ra_res_large.json`.
2. **Research Bottlenecks for Future Separately-Versioned `v2` Variant (`src/` untouched here):**
   - Lower `LEGACY_DOMAIN_PLACEMENTS` (`20,000 -> 0`) in `src/cgra_min_ii_verified.py` to prevent `stringsearch1`-class `OOM`.
   - Tighten `offset_time_domains` (`src/minimum_ii_domain.py`) using ASAP/ALAP / recurrence bounds and replace explicit `O(H^3)` `encode_C3` clause materialization to resolve `sha11` OOM and `gsm1` 6.02M-clause bottleneck.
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
# Benchmark Provenance Report (`2026-12-14`)

- **Approved Stage 5A Closure (`c8343553d1029b19d668d798c1c1b8c3abd0776c`):** `94/100 APPROVED` (research provenance only; establishes zero verified DATE 2023 input identity).
- **Controlled Evaluation Scope:** Following the owner scope clarification, comparative runs on `cgra` use authoritative public DFGs pinned from `SAT-MapIt-Lite` (`65f042e4f1e8cf488b366cbc58a5daeea9a308f4`) and `SAT-MapIt Original` (`4c2b09452f6cfccd708449da9a2630a39fd32833`) strictly under cohort `INDEPENDENT_EVALUATION`.

| Evidence Group | Count | Decision / Status |
|---|---:|---|
| Published DATE 2023 rows transcribed | 44 | Preserved untouched in `02_Published_DATE_2023` (`PUBLISHED_DATE_2023`) |
| DATE-specific rerun blockers | 44 | `BLOCKED` (unresolved historical loop/IR extraction and hardware/protocol metadata) |
| Unresolved historical paper input records | 11 | `UNVERIFIED`; zero substitution into `PUBLISHED_DATE_2023` |
| Public graph candidates reviewed | 24 | Documented in `01_Benchmark_Provenance` / `benchmark_provenance.csv` |
| Authoritative public legacy DFGs executed (`4x4` torus) | 6 | `bit-count1`, `reverse-bits1`, `stringsearch1`, `sha-transform1`, `gsm1`, `sha11` (all 42 role files verified by exact SHA-256) |
| Excluded legacy DFG | 1 | `isqrt321` (`EXCLUDED` in `14_Blockers`: contains duplicate ordered edge pair `dup=1`) |
| Executed / validated trials on `cgra` | 145 / 139 | 16 executed queues (`215` raw ledger rows including `6 OOM`, `70 NOT_RUN`) |
| Eligible matched II comparison groups (production) | 11 | 5 pre-RA (`Lite` vs `Research Stage 4`) + 6 full-RA (`Original` vs `Research Stage 4`, `R in {4, 10}`): **2 wins, 9 ties, 0 losses** |
| Eligible matched runtime speedup groups | 0 | `runtime_comparable = false` across both contracts (distinct search/RA algorithms) |
| PathSeeker | 1 | `BLOCKED` (no authenticated runnable author revision or entrypoint) |

Full hashes (`SHA256SUMS`), 19-sheet ledger (`SAT_MapIt_Benchmark_Results.xlsx`), raw trial JSONL (`raw_trials.jsonl`), and contracts (`docs/overnight/g3/`) maintain complete separation between `PUBLISHED_DATE_2023`, `INDEPENDENT_EVALUATION (pilot)`, `INDEPENDENT_EVALUATION (production)` pre-RA, and `INDEPENDENT_EVALUATION (production, full-RA)`.
# Quantitative Bottleneck & OOM Analysis (`SAT-MapIt-Research` Stage 2 & Stage 4)

All measurements below were observed directly on VM `cgra` (8 GiB cgroup v2 `memory.max`, `memory.swap.max=0`, `cpu_id=0`) or deterministically computed from `src/cgra_fixed_ii_verified.py`, `src/minimum_ii_domain.py`, and `src/cgra_min_ii_verified.py` at accepted Stage 4 commit `120fe154d80eab7caf987bde697bdff957aae1ff` (source unmodified).

---

## 1. Exact Scaling Table Across the 6 Official Public DFGs

| Benchmark | N / E | ResMII | RecMII | MII | Stage 2 `leg_H(MII)` | Stage 4 `off_H(MII)` | Stage 4 `sum_dom(MII)` | Stage 4 `pvars(MII)` | Stage 4 `clauses(MII)` | Observed VM Outcome (8 GiB Cap) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `bit-count1` | 6 / 7 | 1 | 3 | 3 | 21 | 9 | 28 | 448 | 67,477 | **MAPPED II=3** (10/10) |
| `reverse-bits1` | 9 / 10 | 1 | 3 | 3 | 31 | 12 | 55 | 880 | 255,471 | **MAPPED II=3** (10/10) |
| `stringsearch1` | 15 / 17 | 1 | 2 | 2 | 58 | 16 | 107 | 1,712 | 580,212 | **Stage 2 / full-RA fallback: OOM (`78.76s` / `70.94s` R=4 / `71.50s` R=10, 8 GiB)** · **Stage 4 pre-RA (`offset`): MAPPED II=2 (`1.213s` med, 143 MiB)** |
| `sha-transform1` | 25 / 29 | 2 | 2 | 2 | 98 | 14 | 113 | 1,808 | 529,410 | **MAPPED II=3** (Pre-RA 10/10: `11.029s`, 743 MiB; Full-RA R=4,10: 3/3 each `10.487s`/`10.535s`, ~725 MiB) |
| `gsm1` | 14 / 20 | 1 | 3 | 3 | 81 | 18 | 134 | 2,144 | 1,961,450 | **Pre-RA MAPPED II=4** (6/6: `II=3` UNSAT -> `II=4` SAT, 6,016,634 clauses, **896.543s med, 1.50 GiB**) · Full-RA `NOT_RUN` |
| `sha11` | 25 / 33 | 2 | 8 | 8 | 384 | 88 | 1,131 | 18,096 | **>8 GiB OOM** | **Stage 4 Pre-RA & Full-RA (`R=4, 10`): OOM at `II=8` (`76.86s`, `76.50s`, `76.59s`, 8 GiB kill)** |

---

## 2. Root Causes

### A. Stage 2 `OOM` on `stringsearch1` (`78.76s`, `8 GiB`)
- `src/cgra_fixed_ii_verified.py:sufficient_horizon` sets `horizon = 2 * sum(tree_bounds) + II`. Even for `stringsearch1` (15 nodes), at `II=1` `leg_H=29` and at `II=2` `leg_H=58`.
- `encode_C3` (`src/cgra_corrected.py`) enumerates all cross-PE neighbor pairs across every `(t_u, t_v)` pair in `[0, H) × [0, H)`, creating $O(|E| \cdot |\text{PEs}| \cdot 4 \cdot H^2 \cdot \overline{\text{delay}})$ Python clause-list objects.
- Stage 4's `offset_time_domains` (`src/minimum_ii_domain.py`) reduces `H` from `58` to `16` and per-node domain widths from `58` to `~7.1` slots/node (`1,712` placement vars, `580,212` clauses, `143 MiB` peak, `1.22s`).
- **Empirically confirmed threshold in `cgra_min_ii_verified.py:23,145`:** `solve_fixed_ii_with_ra` only switches from `build_fixed_ii_problem` to `offset_time_domains` when `legacy_horizon * len(nodes) * len(connections) > LEGACY_DOMAIN_PLACEMENTS (20_000)`. For `stringsearch1` at `II=2`, `58 * 15 * 16 = 13,920 <= 20,000`. As predicted, full-RA trials `prod_ra2r-stringsearch1-research-R4-r01` (`70.937s`, `8 GiB` OOM) and `prod_ra2r_ss10-stringsearch1-research-R10-r01` (`71.499s`, `8 GiB` OOM) fell into `build_fixed_ii_problem` and OOMed, whereas `sha-transform1` (`98 * 25 * 16 = 39,200 > 20,000`) took the offset path and succeeded in `10.487s` (`R=4`) / `10.535s` (`R=10`)! Lowering `LEGACY_DOMAIN_PLACEMENTS` to `0` in a future versioned variant will fix this directly.

### B. `gsm1` `898.36s` Runtime Bottleneck (`1.50 GiB`, `6.02M` clauses)
- Even though `gsm1` only has 14 nodes (`N=14 < 15` in `stringsearch1`), its `RecMII = 3` (`II=3`) and dense 20 edges widen `offset_time_domains` (`sum_dom = 134` at `II=3`, `sum_dom = 194` at `II=4`).
- `II=3` generates **1,961,450** clauses and requires a full **UNSAT proof** across `M_abstract` (`sat_calls=2, unsat_calls=1`), followed by constructing **6,016,634** Python integer-list clause objects at `II=4` (`pvars=3,104`).
- In pure Python, building and passing 6.02M clause lists into `pysat.Solver(bootstrap_with=...)` dominates memory (`1.50 GiB`) and wall time (`898s`), whereas Z3/KMS in `SAT-MapIt-Lite` uses compact bit/modulo constraints with an ASAP/ALAP mobility window and reaches `II=4` in `4.37s` (`54.1 MiB`).

### C. `sha11` `OOM` at `II=8` (`76.86s`, `8 GiB` cgroup kill)
- `sha11` (`N=25, E=33`) has an 8-cycle with distance 1, forcing `RecMII = 8` (`MII = 8`).
- At `II=8`, `offset_time_domains` spans `off_H = 88` cycles with `sum_dom = 1,131` (~45.2 candidate time slots per node!) because a single BFS spanning-tree offset propagation adds `II - 1 = 7` slack per edge along longest undirected tree paths (accumulating `~45` cycles of slack instead of tightening via ASAP/ALAP or all-pairs shortest-path / SCC bounds!).
- With `18,096` placement variables and `~45 × 45` `(t_u, t_v)` pairs per edge across 33 edges, `encode_C3` attempts to materialize **tens of millions of Python list-of-int clauses**, exhausting 8 GiB RAM (`memory.events.oom_kill = 1`) in `76.86s` before `Solver.solve()` even finishes!

---

## 3. Separately Versioned Future Optimization Hypotheses (Accepted Stage 4 Untouched)

Per owner policy, `120fe154` Stage 4 `src/` was NOT modified. Future isolated, separately-reviewed research variants (`v2`) can address these bottlenecks directly without relaxing exactness:
1. **Unconditional `offset_time_domains` + tight ASAP/ALAP / Floyd-Warshall cycle bounds:** Replacing BFS spanning-tree slack (`II - 1` per edge) with exact all-pairs shortest-path / recurrence-tightened intervals $[L_v, U_v]$ shrinks `sum_dom` on high-II graphs like `sha11` (`II=8`) dramatically while preserving existence-completeness.
2. **Direct auxiliary-variable or Tseitin/ladder encoding for `C3` preservation:** Instead of explicitly enumerating all $O(H_u \cdot H_v \cdot \text{delay})$ triples in Python clauses, encode per-cycle PE-liveness / output-preservation state variables (`busy(pe, c)` / `occupied(pe, c)`), reducing `C3` clause complexity from $O(|E| \cdot |\text{PEs}| \cdot H^3)$ to $O(|E| \cdot |\text{PEs}| \cdot H + |\text{PEs}| \cdot II)$ and eliminating multi-million-clause Python memory blowups!
3. **Incremental / streaming `add_clause` without holding a 6M-element Python `list[list[int]]` in RAM**, plus fixing `LEGACY_DOMAIN_PLACEMENTS` (`20,000` -> `0`) so `solve_minimum_ii` never falls back to Stage 2's `sufficient_horizon` on graphs like `stringsearch1` and `gsm1`.
      21 comparison_ii.csv
      21 comparison_runtime.csv
     215 raw_trials.jsonl
      47 blocked_rows.csv
      45 published_date_2023.csv
       9 SHA256SUMS
     358 total
==> comparison_ii.csv <==
cohort,candidate_id,contract_id,nodes,edges,rows,cols,registers,RecMII,ResMII,proven_lb,author_II,author_LB,author_UB,author_status,author_vars,author_clauses,author_SAT_calls,author_validated_trials,author_total_trials,author_median_s,author_IQR_s,research_II,research_LB,research_UB,research_status,research_vars,research_clauses,research_SAT_calls,research_validated_trials,research_total_trials,research_median_s,research_IQR_s,author_minus_research_cycles,improvement_pct,eligible,reason
INDEPENDENT_EVALUATION (pilot),stringsearch1,lite-research-pre-ra-v1,15,17,4,4,,2,1,2,2,,2,MAPPED,,,,1,1,3.318,0.0,,,,OOM,,,,0,1,,,,,False,"Missing dual-validated pair (Lite valid=1/1 [MAPPED], Research valid=0/1 [OOM])"

==> comparison_runtime.csv <==
cohort,candidate_id,contract_id,rows,cols,registers,achieved_ii_stratum,author_median_s,author_IQR_s,author_successes,author_trials,author_all_attempt_time_s,author_censored,research_median_s,research_IQR_s,research_successes,research_trials,research_all_attempt_time_s,research_censored,author_div_research_speedup,eligible,reason
INDEPENDENT_EVALUATION (pilot),stringsearch1,lite-research-pre-ra-v1,4,4,,Unpaired (MAPPED vs OOM),3.318,0.0,1,1,3.318,0,,,0,1,78.757,1,,False,runtime_comparable=false in pre-RA contract (different search algorithms: Lite Z3+KMS vs Research PySAT g3 M_abstract)

==> blocked_rows.csv <==
scope,benchmark_id,architecture,tool,metric,status,blocked_by,evidence_gap,owner,next_action,evidence_url
DATE,sha,2x2,All DATE methods,II and runtime,BLOCKED,"DATE_INPUT, DATE_TOOL_VERSIONS, BASELINE_PROTOCOL, DATE_HARDWARE_SEMANTICS, DATE_RUNNER, REVIEW",No DATE run-linked graph or loop/drivers. Historical public candidate and JETC counts differ.,Research audit,"Verify run-linked graph, author revisions, hardware and protocol.",https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/c8343553d1029b19d668d798c1c1b8c3abd0776c/docs/05_paper_reproduction/STAGE5A_CLOSURE_REPORT.md

==> published_date_2023.csv <==
result_group,benchmark_id,cgra_rows,cgra_cols,figure_panel,runtime_table,pdf_page,soa_series,soa_ii,soa_status,sat_mapit_ii,sat_mapit_status,soa_mapping_time_s_printed,sat_mapit_mapping_time_s_printed,delta_s_printed,soa_individual_method,source_url,jetc_t4_soa_s_printed,jetc_t4_sat_mapit_s_printed,jetc_t4_delta_s_printed,jetc_comparison_source
PUBLISHED_DATE_2023,sha,2,2,"Fig. 6, 2x2",Table I,5,RAMP/PathSeeker combined,,II_LIMIT_REACHED,11,MAPPED,41.01,3.22,-37.79,,https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=5,41.01,3.22,-37.79,https://arxiv.org/html/2402.12834v2#S5.T4

==> raw_trials.jsonl <==
{"batch_id": "pilot_stage4", "phase": "pilot", "is_full_ra": false, "cohort": "INDEPENDENT_EVALUATION (pilot)", "base_cohort": "INDEPENDENT_EVALUATION", "run_id": "pilot_stage4/pilot-stringsearch1-lite-1", "attempt_id": "pilot-stringsearch1-lite-1", "trial_order": 1, "candidate_id": "stringsearch1", "contract_id": "lite-research-stage4-pre-ra-v2", "mapper": "lite", "cli_tool": "lite", "revision": "65f042e4f1e8cf488b366cbc58a5daeea9a308f4", "binary_sha256": "50e14bc7936e8f529753805891d8dfb140205529dca57b54245ea57ddd68943e", "adapter_sha256": "a9f65acf2d89586ebbc37f0cb2a4e2be0c8207e515625558287d5074305f96ff", "graph_sha256": "7dd8383685e2ae3e44bc841128e2bd10d9c740d66aaa8aae49d3ff43ee11b801", "architecture": "4x4 torus", "adjacency_sha256": "38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc", "R": null, "OR": null, "model": "M_abstract_pre_RA", "sat_time_s": null, "ra_time_s": null, "ra_status": null, "mappings_blocked": null, "validator_scope": "pre-RA M_abstract", "config_sha256": "00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9", "seed": null, "seed_policy": "z3_default_deterministic_no_cli_seed", "timeout_s": 4000, "command": "/usr/bin/python3.10 -I -S -B /home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/docs/overnight/g3/map_candidate.py --candidate=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/docs/overnight/g3/candidate_v2.json --row stringsearch1 --architecture=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/docs/overnight/g3/architecture.json --nodes=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/.pinned/SAT-MapIt-Lite/benchmarks/StringSearch/stringsearch1_nodes --edges=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/.pinned/SAT-MapIt-Lite/benchmarks/StringSearch/stringsearch1_edges --tool lite --mapper-root=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/.pinned/SAT-MapIt-Lite --dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages --trial-id pilot-stringsearch1-lite-1", "vm_identity": "cgra", "environment_sha256": "badbe6a9bedb0a7c3ac0effa50119a7b55c20437fb921c67f871052f5d6467b9", "started_utc": "2026-12-14T03:23:33.128000Z", "ended_utc": "2026-12-14T03:23:36.597000Z", "exit_code": 0, "status": "MAPPED", "II": 2, "LB": null, "UB": 2, "mii": null, "horizon": null, "examined_ii": null, "proof_scope": null, "variables": null, "clauses": null, "SAT_calls": null, "mappings_tested": null, "unsat_calls": null, "wall_s": 3.218672668997897, "cpu_s": 3.20164, "peak_rss_KiB": 67032, "cleanup_s": 0.2173287299956428, "validator_wall_s": 0.032227306997810956, "stop_reason": null, "stdout_sha256": "e80e332c474c396bfc1c4c50ef67bbed6e163d47a9c007e83202acf9a1e30d35", "stderr_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", "witness_sha256": "7a248e4f3fce3420a0359dc7f6467bec9dabe6e789048be0e177004a532a3344", "validation_status": "VALID_PRE_RA_WITNESS", "validator_exit_code": 0, "validator_verdict": {"status": "VALID_PRE_RA_WITNESS", "ii": 2}, "ii_eligible": true, "runtime_eligible": false, "comparison_eligible": true, "manifest_rel": "raw/q-00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9/pilot-stringsearch1-lite-1/run-manifest.json", "validator_sha256": "46f38d50c7591ea868ddcd0570a7d9344235a4c2dde1dfda6fa815e76f936be4"}
{"batch_id": "pilot_stage4", "phase": "pilot", "is_full_ra": false, "cohort": "INDEPENDENT_EVALUATION (pilot)", "base_cohort": "INDEPENDENT_EVALUATION", "run_id": "pilot_stage4/pilot-stringsearch1-research-stage4-1", "attempt_id": "pilot-stringsearch1-research-stage4-1", "trial_order": 2, "candidate_id": "stringsearch1", "contract_id": "lite-research-stage4-pre-ra-v2", "mapper": "research", "cli_tool": "research-stage4", "revision": "120fe154d80eab7caf987bde697bdff957aae1ff", "binary_sha256": "7166bd6b797e5932b853a90eeccc80a0a8c796cf3271761bcb79f68f0291287f", "adapter_sha256": "a9f65acf2d89586ebbc37f0cb2a4e2be0c8207e515625558287d5074305f96ff", "graph_sha256": "7dd8383685e2ae3e44bc841128e2bd10d9c740d66aaa8aae49d3ff43ee11b801", "architecture": "4x4 torus", "adjacency_sha256": "38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc", "R": null, "OR": null, "model": "M_abstract_pre_RA", "sat_time_s": null, "ra_time_s": null, "ra_status": null, "mappings_blocked": null, "validator_scope": "pre-RA M_abstract", "config_sha256": "00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9", "seed": null, "seed_policy": "pysat_g3_deterministic_no_cli_seed", "timeout_s": 4000, "command": "/usr/bin/python3.10 -I -S -B /home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/docs/overnight/g3/map_candidate.py --candidate=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/docs/overnight/g3/candidate_v2.json --row stringsearch1 --architecture=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/docs/overnight/g3/architecture.json --nodes=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/.pinned/SAT-MapIt-Lite/benchmarks/StringSearch/stringsearch1_nodes --edges=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/.pinned/SAT-MapIt-Lite/benchmarks/StringSearch/stringsearch1_edges --tool research-stage4 --mapper-root=/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/.pinned/SAT-MapIt-Research --dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages --trial-id pilot-stringsearch1-research-stage4-1", "vm_identity": "cgra", "environment_sha256": "badbe6a9bedb0a7c3ac0effa50119a7b55c20437fb921c67f871052f5d6467b9", "started_utc": "2026-12-14T03:23:36.797000Z", "ended_utc": "2026-12-14T03:23:38.267000Z", "exit_code": 0, "status": "MAPPED", "II": 2, "LB": 2, "UB": 2, "mii": 2, "horizon": 16, "examined_ii": [2], "proof_scope": "M_abstract_pre_RA_exact_min_ii", "variables": 1712, "clauses": 580212, "SAT_calls": 1, "mappings_tested": null, "unsat_calls": 0, "wall_s": 1.2184218399997917, "cpu_s": 1.177299, "peak_rss_KiB": 146184, "cleanup_s": 0.218985713996517, "validator_wall_s": 0.03169356599391904, "stop_reason": null, "stdout_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", "stderr_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", "witness_sha256": "72bc72b524009689db4e5a1a028dfc658de88a04b1f2ae7a8f0aec330d04e008", "validation_status": "VALID_PRE_RA_WITNESS", "validator_exit_code": 0, "validator_verdict": {"status": "VALID_PRE_RA_WITNESS", "ii": 2}, "ii_eligible": true, "runtime_eligible": false, "comparison_eligible": true, "manifest_rel": "raw/q-00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9/pilot-stringsearch1-research-stage4-1/run-manifest.json", "validator_sha256": "46f38d50c7591ea868ddcd0570a7d9344235a4c2dde1dfda6fa815e76f936be4"}
388b26b6edff583d54ad7501f098a4c3ed7f2e05cfb8ea49720df4f509905a40  SAT_MapIt_Benchmark_Results.xlsx
16e61a20ff4ad1c68ae7a44bbb8bab9cb9432edb920aa3ba64cb866dad3a67a6  benchmark_provenance.csv
c2ce408f32860ecbe62684e3d94b9acaba1533272dbbaa66b6d7756bc18b2cc0  blocked_rows.csv
895f4701f7c822610981c31ba00574138ed72f850082b09615e0c8a0924edc80  comparison_ii.csv
5576a2a6d1b40f696aab06333fc8315582ed514009548190e9339bcc0bfaec37  comparison_runtime.csv
53bbe8cb554536114dfd2375941f5a78dbe029ee3cdd9d15e728525dc204bced  published_date_2023.csv
d6d96d62280fd70f4a08cce8078a0ef748cc667b0cb0813afcc59e3fda0f2270  raw_trials.csv
fa482193f1f0a27367a2d86c70b12c1e3a87dfe6996a2e14f10613427cad7b03  raw_trials.jsonl
620f7c0b9b954fe6f5008cfa5fe457d6b95d631562ad4514fa1b01dfbb786af3  witness_validation.csv

exec
/bin/zsh -lc "cd docs/overnight/results
python3 -B -c 'import csv,json,collections as c,statistics as s
def read(f):return list(csv.DictReader(open(f+'\\''.csv'\\'')))
a=[json.loads(l) for l in open('\\''raw_trials.jsonl'\\'')]
print(c.Counter((x['\\''cohort'\\''],x['\\''status'\\''],x['\\''validation_status'\\'']) for x in a))
print('\\''batches'\\'',len(set(x['\\''batch_id'\\''] for x in a)),len(set(x['\\''batch_id'\\''] for x in a if x['\\''status'\\'']"'!='"'\\''NOT_RUN'\\'')))
for k in ['\\''runtime_eligible'\\'','\\''paper_input_verified'\\'','\\''date_eligibility'\\'','\\''vm_identity'\\'']:print(k,c.Counter(x.get(k,'\\''ABSENT'\\'') for x in a))
b=read('\\''blocked_rows'\\'');d=read('\\''published_date_2023'\\'');print('\\''DATE'\\'',c.Counter((x['\\''benchmark_id'\\''],x['\\''cgra_rows'\\'']+'\\''x'\\''+x['\\''cgra_cols'\\'']) for x in d)==c.Counter((x['\\''benchmark_id'\\''],x['\\''architecture'\\'']) for x in b if x['\\''scope'\\'']=='\\''DATE'\\''),c.Counter((x['\\''scope'\\''],x['\\''status'\\'']) for x in b))
g=c.defaultdict(list)
for x in a:
 g[x['\\''cohort'\\''],x['\\''contract_id'\\''],x['\\''candidate_id'\\''],x['\\''R'\\''],x['\\''mapper'\\'']].append(x)
 if x['\\''status'\\'']=='\\''OOM'\\'':
  m=json.load(open(x['\\''manifest_rel'\\''])); print('\\''OOM'\\'',x['\\''attempt_id'\\''],x['\\''wall_s'\\''],x['\\''peak_rss_KiB'\\''],x['\\''stop_reason'\\''],{k:v for k,v in m.items() if any(t in k for t in ['\\''memory'\\'','\\''oom'\\'','\\''cgroup'\\''])})
for i,r in zip(read('\\''comparison_ii'\\''),read('\\''comparison_runtime'\\'')):
 print(i['\\''cohort'\\''],i['\\''candidate_id'\\''],i['\\''registers'\\''],i['\\''author_minus_research_cycles'\\''],i['\\''improvement_pct'\\''],i['\\''eligible'\\''],r['\\''eligible'\\''],repr(r['\\''author_div_research_speedup'\\'']))
 for side,tool in [('\\''author'\\'','\\''original'\\'' if i['\\''registers'\\''] else '\\''lite'\\''),('\\''research'\\'','\\''research'\\'')]:
  v=g[i['\\''cohort'\\''],i['\\''contract_id'\\''],i['\\''candidate_id'\\''],int(i['\\''registers'\\'']) if i['\\''registers'\\''] else None,tool]; ok=[x for x in v if (x['\\''validation_status'\\''] or '\\'''\\'').startswith('\\''VALID'\\'')]
  def med(f,z):return round(s.median(y),6) if (y:=[x[f] for x in z if x[f] is not None]) else None
  print(side,i[side+'\\''_II'\\''],i[side+'\\''_validated_trials'\\'']+'\\''/'\\''+i[side+'\\''_total_trials'\\''],r[side+'\\''_median_s'\\''],r[side+'\\''_all_attempt_time_s'\\''],i[side+'\\''_vars'\\''],i[side+'\\''_clauses'\\''],i[side+'\\''_SAT_calls'\\''],'\\''raw'\\'',len(ok),len(v),*[med(f,ok) for f in ('\\''wall_s'\\'','\\''peak_rss_KiB'\\'','\\''sat_time_s'\\'','\\''ra_time_s'\\'')])
print('\\''provenance'\\'',len(read('\\''benchmark_provenance'\\'')),c.Counter(x['\\''decision'\\''] for x in read('\\''benchmark_provenance'\\'')))
print('\\''times'\\'',min(x['\\''started_utc'\\''] for x in a if x['\\''started_utc'\\'']),max(x['\\''ended_utc'\\''] for x in a if x['\\''ended_utc'\\'']))'" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
Counter({('INDEPENDENT_EVALUATION (production)', 'MAPPED', 'VALID_PRE_RA_WITNESS'): 94, ('INDEPENDENT_EVALUATION (production)', 'NOT_RUN', 'NOT_EVALUATED'): 63, ('INDEPENDENT_EVALUATION (production, full-RA)', 'MAPPED', 'VALID_PRE_RA_WITNESS'): 42, ('INDEPENDENT_EVALUATION (production, full-RA)', 'NOT_RUN', 'NOT_EVALUATED'): 7, ('INDEPENDENT_EVALUATION (production, full-RA)', 'OOM', 'NOT_EVALUATED'): 4, ('INDEPENDENT_EVALUATION (pilot)', 'MAPPED', 'VALID_PRE_RA_WITNESS'): 3, ('INDEPENDENT_EVALUATION (production)', 'OOM', 'NOT_EVALUATED'): 1, ('INDEPENDENT_EVALUATION (pilot)', 'OOM', 'NOT_EVALUATED'): 1})
batches 16 16
runtime_eligible Counter({False: 215})
paper_input_verified Counter({'ABSENT': 215})
date_eligibility Counter({'ABSENT': 215})
vm_identity Counter({'cgra': 215})
DATE True Counter({('DATE', 'BLOCKED'): 44, ('COMMON_VM', 'BLOCKED'): 1, ('INDEPENDENT_EVALUATION', 'EXCLUDED'): 1})
OOM prod_ra2r_ss10-stringsearch1-research-R10-r01 71.49900221799908 8388608 None {}
OOM prod_ra2r_sh10-sha11-research-R10-r01 76.5859758450024 8388608 None {}
OOM prod2-sha11-research-r01 76.85662198900536 8388608 None {}
OOM prod_ra2r-stringsearch1-research-R4-r01 70.93707242300297 8388608 None {}
OOM pilot-stringsearch1-research-1 78.75709295599518 8388608 None {}
OOM prod_ra2r_sh4-sha11-research-R4-r01 76.50084040700312 8388608 None {}
INDEPENDENT_EVALUATION (pilot) stringsearch1    False False ''
author 2 1/1 3.318 3.318    raw 1 1 3.318069 66740 None None
research  0/1  78.757    raw 0 1 None None None None
INDEPENDENT_EVALUATION (pilot) stringsearch1  0 0.0 True False ''
author 2 1/1 3.219 3.219    raw 1 1 3.218673 67032 None None
research 2 1/1 1.218 1.218 1712 580212 1 raw 1 1 1.218422 146184 None None
INDEPENDENT_EVALUATION (production) bit-count1  0 0.0 True False ''
author 3 10/10 0.46 4.605    raw 10 10 0.46029 40374.0 None None
research 3 10/10 0.21 2.099 448 67477 1 raw 10 10 0.209952 26292.0 None None
INDEPENDENT_EVALUATION (production) gsm1  0 0.0 True False ''
author 4 6/19 4.368 26.112    raw 6 19 4.367954 55454.0 None None
research 4 6/19 896.543 5379.993 3104 6016634 2 raw 6 19 896.54271 1536528.0 None None
INDEPENDENT_EVALUATION (production) reverse-bits1  0 0.0 True False ''
author 3 10/10 0.309 3.099    raw 10 10 0.309264 39250.0 None None
research 3 10/10 0.562 5.662 880 255471 1 raw 10 10 0.561581 69978.0 None None
INDEPENDENT_EVALUATION (production) sha-transform1  0 0.0 True False ''
author 3 11/20 7.07 77.364    raw 11 20 7.0703 73052 None None
research 3 10/20 11.029 110.35 3216 3032290 2 raw 10 20 11.029491 761940.0 None None
INDEPENDENT_EVALUATION (production) sha11    False False ''
author 8 1/10 9.23 9.23    raw 1 10 9.230189 145676 None None
research  0/10  76.857    raw 0 10 None None None None
INDEPENDENT_EVALUATION (production) stringsearch1  0 0.0 True False ''
author 2 10/10 3.267 32.662    raw 10 10 3.26669 66972.0 None None
research 2 10/10 1.213 12.133 1712 580212 1 raw 10 10 1.213195 146308.0 None None
INDEPENDENT_EVALUATION (production, full-RA) bit-count1 4 1 25.0 True False ''
author 4 3/3 0.76 2.281    raw 3 3 0.759979 41900 None None
research 3 3/3 3.07 9.26    raw 3 3 3.06972 363080 0.078052 0.000104
INDEPENDENT_EVALUATION (production, full-RA) bit-count1 10 1 25.0 True False ''
author 4 3/3 0.762 2.284    raw 3 3 0.761907 41892 None None
research 3 3/3 3.114 9.297    raw 3 3 3.114473 363088 0.077359 0.000105
INDEPENDENT_EVALUATION (production, full-RA) gsm1 4   False False ''
author 4 1/1 4.218 4.218    raw 1 1 4.21757 58372 None None
research  0/1      raw 0 1 None None None None
INDEPENDENT_EVALUATION (production, full-RA) gsm1 10   False False ''
author 4 1/1 4.218 4.218    raw 1 1 4.218136 58368 None None
research  0/1      raw 0 1 None None None None
INDEPENDENT_EVALUATION (production, full-RA) reverse-bits1 4 0 0.0 True False ''
author 3 3/3 0.361 1.081    raw 3 3 0.360962 40148 None None
research 3 3/3 14.388 43.175    raw 3 3 14.388229 1641948 0.467526 0.000111
INDEPENDENT_EVALUATION (production, full-RA) reverse-bits1 10 0 0.0 True False ''
author 3 3/3 0.359 1.079    raw 3 3 0.359027 40152 None None
research 3 3/3 14.347 42.977    raw 3 3 14.347143 1641836 0.463842 0.000112
INDEPENDENT_EVALUATION (production, full-RA) sha-transform1 4 0 0.0 True False ''
author 3 3/3 7.327 21.977    raw 3 3 7.326776 77396 None None
research 3 3/4 10.487 31.654    raw 3 4 10.486881 741888 3.604944 0.000176
INDEPENDENT_EVALUATION (production, full-RA) sha-transform1 10 0 0.0 True False ''
author 3 3/3 7.176 21.831    raw 3 3 7.175879 77400 None None
research 3 3/4 10.535 31.706    raw 3 4 10.535485 742012 3.633155 0.000173
INDEPENDENT_EVALUATION (production, full-RA) sha11 4   False False ''
author 8 1/1 9.481 9.481    raw 1 1 9.480867 143660 None None
research  0/2  76.501    raw 0 2 None None None None
INDEPENDENT_EVALUATION (production, full-RA) sha11 10   False False ''
author 8 1/1 9.642 9.642    raw 1 1 9.642417 143636 None None
research  0/2  76.586    raw 0 2 None None None None
INDEPENDENT_EVALUATION (production, full-RA) stringsearch1 4   False False ''
author 2 1/1 3.317 3.317    raw 1 1 3.317307 69064 None None
research  0/1  70.937    raw 0 1 None None None None
INDEPENDENT_EVALUATION (production, full-RA) stringsearch1 10   False False ''
author 2 1/1 3.369 3.369    raw 1 1 3.368803 69052 None None
research  0/2  71.499    raw 0 2 None None None None
provenance 35 Counter({'BLOCKED': 28, 'ELIGIBLE_INDEPENDENT_EVALUATION (DATE BLOCKED)': 6, 'EXCLUDED_MULTIGRAPH_EDGE': 1})
times 2026-12-14T03:09:24.606000Z 2026-12-14T05:44:55.835000Z

codex
The workbook checker passed, and the II and runtime tables reconcile with the trial ledger. I found discrepancies in the report prose and will check the run manifests and source to pin down which claims the evidence supports.
exec
/bin/zsh -lc "rg -n 'runtime_comparable|paper_input_verified|date_eligibility|898\\.36|529410|1961450|oom_kill' docs/overnight/{g3,results,releases/evidence} -g '*.md' -g '*.py' -g '*.json' -g '"'!raw/**'"' --max-count 2 | cut -c1-230 | head -75
rg -n 'def encode_C3|def sufficient_horizon|LEGACY_DOMAIN_PLACEMENTS|legacy_horizon|if .*offset' src/{cgra_corrected,cgra_fixed_ii_verified,cgra_min_ii_verified}.py
git diff --quiet origin/main -- docs/overnight/results/published_date_2023.csv; git diff --stat origin/main -- docs/overnight/results/published_date_2023.csv
ls -a .pinned
find docs/overnight/results/raw -path '*prod2-sha11-research-r01*' | head -25
rg -n '898\\.36|42 historical|149\\.7|529,410' docs/overnight -g '*.md' | cut -c1-260" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
docs/overnight/results/RESULT_ANALYSIS.md:11:5. **Runtime comparability (`runtime_comparable = false`):** All rows in `06_Comparison_Runtime` (`comparison_runtime.csv`) preserve `eligible=False` and blank `author_div_research_spee
docs/overnight/results/test_results_pipeline.py:39:                        "witness_validator": {"entrypoint_sha256": "v"}, "eligibility": {"ii_comparable": True, "runtime_comparable": False},
docs/overnight/results/test_results_pipeline.py:78:                        "witness_validator": {"entrypoint_sha256": "v"}, "eligibility": {"ii_comparable": True, "runtime_comparable": False},
docs/overnight/g3/original_ra_candidate.json:5:  "paper_input_verified": false,
docs/overnight/g3/original_ra_candidate.json:6:  "date_eligibility": "BLOCKED",
docs/overnight/results/ingest_trials.py:183:                "runtime_eligible": bool(elig.get("runtime_comparable")),
docs/overnight/g3/ORIGINAL_RA_COMPARISON_CONTRACT.md:11:- **DATE & PathSeeker status:** `paper_input_verified=false`, `date_eligibility="BLOCKED"`, `pathseeker_eligibility="BLOCKED"`.
docs/overnight/g3/ORIGINAL_RA_COMPARISON_CONTRACT.md:24:     - `runtime_comparable=false` (different solvers Z3 KMS vs PySAT g3, different post-SAT instruction/assembly emission vs exact blocking loop).
docs/overnight/results/prepare_results.py:266:            "runtime_comparable=false in full-RA contract (Original Z3+KMS partial physical RA vs Research PySAT g3 M_abstract full RA)"
docs/overnight/results/prepare_results.py:268:            else "runtime_comparable=false in pre-RA contract (different search algorithms: Lite Z3+KMS vs Research PySAT g3 M_abstract)"
docs/overnight/results/raw/q-1af43767e8d2481f7ace13013813867443c333aee6a00a7ba7e2f4a49f1793f8/release.json:118:        "paper_input_verified": false,
docs/overnight/results/raw/q-1af43767e8d2481f7ace13013813867443c333aee6a00a7ba7e2f4a49f1793f8/release.json:129:        "runtime_comparable": false,
docs/overnight/g3/test_original_ra_contract.py:52:            mutated = dict(contract, runtime_comparable=True)
docs/overnight/g3/test_original_ra_contract.py:53:            with self.assertRaisesRegex(ValueError, "runtime_comparable"):
docs/overnight/results/raw/q-5ef4eaffe0ba6b799209c33ef63c84dcf03ceca0ec841c74112a289d68a61dc7/prod_ra2r_sh10-sha11-research-R10-r01/run-manifest.json:103:      "paper_input_verified": false,
docs/overnight/results/raw/q-5ef4eaffe0ba6b799209c33ef63c84dcf03ceca0ec841c74112a289d68a61dc7/prod_ra2r_sh10-sha11-research-R10-r01/run-manifest.json:114:      "runtime_comparable": false,
docs/overnight/results/raw/q-1af43767e8d2481f7ace13013813867443c333aee6a00a7ba7e2f4a49f1793f8/checkpoint.json:40:          "oom_kill": 1
docs/overnight/results/raw/q-aa953e0799b73d42bb32574978e28fbd8031a150c6bece74f83cfa93d68c8938/prod_ra2r-stringsearch1-research-R4-r01/run-manifest.json:103:      "paper_input_verified": false,
docs/overnight/results/raw/q-aa953e0799b73d42bb32574978e28fbd8031a150c6bece74f83cfa93d68c8938/prod_ra2r-stringsearch1-research-R4-r01/run-manifest.json:114:      "runtime_comparable": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r11/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r11/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/results/raw/q-5ef4eaffe0ba6b799209c33ef63c84dcf03ceca0ec841c74112a289d68a61dc7/prod_ra2r_sh10-sha11-research-R10-r01/result.json:33:      "oom_kill": 1
docs/overnight/results/raw/q-e98e5d724fa47d671ac4b4af305d8b0790fe918d2763794435b5d727ef540d1a/prod_ra2r_sh4-sha11-research-R4-r01/run-manifest.json:103:      "paper_input_verified": false,
docs/overnight/results/raw/q-e98e5d724fa47d671ac4b4af305d8b0790fe918d2763794435b5d727ef540d1a/prod_ra2r_sh4-sha11-research-R4-r01/run-manifest.json:114:      "runtime_comparable": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r06/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r06/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r11/result.json:33:      "oom_kill": 0
docs/overnight/results/raw/q-aa953e0799b73d42bb32574978e28fbd8031a150c6bece74f83cfa93d68c8938/prod_ra2r-stringsearch1-research-R4-r01/result.json:33:      "oom_kill": 1
docs/overnight/results/raw/q-1af43767e8d2481f7ace13013813867443c333aee6a00a7ba7e2f4a49f1793f8/prod_ra2r_ss10-stringsearch1-research-R10-r01/run-manifest.json:103:      "paper_input_verified": false,
docs/overnight/results/raw/q-1af43767e8d2481f7ace13013813867443c333aee6a00a7ba7e2f4a49f1793f8/prod_ra2r_ss10-stringsearch1-research-R10-r01/run-manifest.json:114:      "runtime_comparable": false,
docs/overnight/g3/candidate_v2.json:5:  "paper_input_verified": false,
docs/overnight/g3/candidate_v2.json:6:  "date_eligibility": "BLOCKED",
docs/overnight/results/raw/q-e98e5d724fa47d671ac4b4af305d8b0790fe918d2763794435b5d727ef540d1a/prod_ra2r_sh4-sha11-research-R4-r01/result.json:33:      "oom_kill": 1
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r06/result.json:33:      "oom_kill": 0
docs/overnight/results/raw/q-1af43767e8d2481f7ace13013813867443c333aee6a00a7ba7e2f4a49f1793f8/prod_ra2r_ss10-stringsearch1-research-R10-r01/result.json:33:      "oom_kill": 1
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r10/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r10/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/results/raw/q-5ef4eaffe0ba6b799209c33ef63c84dcf03ceca0ec841c74112a289d68a61dc7/release.json:118:        "paper_input_verified": false,
docs/overnight/results/raw/q-5ef4eaffe0ba6b799209c33ef63c84dcf03ceca0ec841c74112a289d68a61dc7/release.json:129:        "runtime_comparable": false,
docs/overnight/results/raw/q-e98e5d724fa47d671ac4b4af305d8b0790fe918d2763794435b5d727ef540d1a/release.json:118:        "paper_input_verified": false,
docs/overnight/results/raw/q-e98e5d724fa47d671ac4b4af305d8b0790fe918d2763794435b5d727ef540d1a/release.json:129:        "runtime_comparable": false,
docs/overnight/results/raw/q-aa953e0799b73d42bb32574978e28fbd8031a150c6bece74f83cfa93d68c8938/release.json:118:        "paper_input_verified": false,
docs/overnight/results/raw/q-aa953e0799b73d42bb32574978e28fbd8031a150c6bece74f83cfa93d68c8938/release.json:129:        "runtime_comparable": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r10/result.json:33:      "oom_kill": 0
docs/overnight/results/raw/q-e98e5d724fa47d671ac4b4af305d8b0790fe918d2763794435b5d727ef540d1a/checkpoint.json:40:          "oom_kill": 1
docs/overnight/g3/check_ra_witness.py:30:    require(candidate.get("paper_input_verified") is False,
docs/overnight/g3/check_ra_witness.py:31:            "paper_input_verified must remain false")
docs/overnight/results/raw/q-5ef4eaffe0ba6b799209c33ef63c84dcf03ceca0ec841c74112a289d68a61dc7/checkpoint.json:40:          "oom_kill": 1
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r05/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r05/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/results/raw/q-aa953e0799b73d42bb32574978e28fbd8031a150c6bece74f83cfa93d68c8938/checkpoint.json:61:          "oom_kill": 1
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r08/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r08/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r05/result.json:33:      "oom_kill": 0
docs/overnight/results/raw/q-2cbef9b559d95e9ccbb1e47f5e78fe50c913134c69d4e659669f2dadf6739774/release.json:118:        "paper_input_verified": false,
docs/overnight/results/raw/q-2cbef9b559d95e9ccbb1e47f5e78fe50c913134c69d4e659669f2dadf6739774/release.json:129:        "runtime_comparable": false,
docs/overnight/g3/test_contract.py:150:            "paper_input_verified": False,
docs/overnight/g3/test_contract.py:151:            "date_eligibility": "BLOCKED",
docs/overnight/results/raw/q-dabaa6bd01c8ee5300c8ee796ab13445da265aaa73bb2a21ba76d57aeaed369c/release.json:118:        "paper_input_verified": false,
docs/overnight/results/raw/q-dabaa6bd01c8ee5300c8ee796ab13445da265aaa73bb2a21ba76d57aeaed369c/release.json:129:        "runtime_comparable": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r08/result.json:33:      "oom_kill": 0
docs/overnight/results/raw/q-2cbef9b559d95e9ccbb1e47f5e78fe50c913134c69d4e659669f2dadf6739774/checkpoint.json:40:          "oom_kill": 0
docs/overnight/g3/COMPARISON_CONTRACT.md:33:AGY receives this contract for G3 review. The reviewer should check the exact row digests, geometry, conversion, comparator and permitted metric. Codex 2 can bind the approved row to exa
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r11/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r11/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/g3/G3_INDEPENDENT_REVIEW.md:32:- `paper_input_verified: false`, `date_eligibility: "BLOCKED"`, `pathseeker_eligibility: "BLOCKED"`, `cohort: "INDEPENDENT_EVALUATION"`, `runtime_comparable: false`, `reviewable_metric
docs/overnight/g3/G3_INDEPENDENT_REVIEW.md:51:| Row ID | Lite Fixture Paths (`65f042e4`) | Nodes / Edges | SHA-256 Verified | DATE Eligibility (`paper_input_verified`) | Pre-RA G3 Contract Eligibility | Permitted Metric |
docs/overnight/g3/check_contract.py:25:    require(candidate.get("paper_input_verified") is False,
docs/overnight/g3/check_contract.py:26:            "paper_input_verified must remain false")
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-lite-r11/result.json:33:      "oom_kill": 0
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r03/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-5b82292683ce8b0b8a3f2018d5f036b59b0ff38097c4d16a64e25ee8d7682a07/prod2b-sha-transform1-research-r03/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/results/raw/q-00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9/pilot-stringsearch1-lite-1/run-manifest.json:89:      "paper_input_verified": false,
docs/overnight/results/raw/q-00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9/pilot-stringsearch1-lite-1/run-manifest.json:100:      "runtime_comparable": false,
docs/overnight/g3/candidate.json:5:  "paper_input_verified": false,
src/cgra_fixed_ii_verified.py:62:def sufficient_horizon(nodes, edges, II):
src/cgra_min_ii_verified.py:23:LEGACY_DOMAIN_PLACEMENTS = 20_000
src/cgra_min_ii_verified.py:143:        legacy_horizon = sufficient_horizon(nodes, edges, II)
src/cgra_min_ii_verified.py:145:        if legacy_horizon * placement_count <= LEGACY_DOMAIN_PLACEMENTS:
src/cgra_min_ii_verified.py:150:            if II == 1 and len(nodes) <= len(connections) and placement_count > LEGACY_DOMAIN_PLACEMENTS:
src/cgra_corrected.py:453:def encode_C3(L, var_info, edges, connections, II, next_var):
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
 docs/overnight/results/published_date_2023.csv | 45 ++++++++++++++++++++++++++
 1 file changed, 45 insertions(+)
ls: .pinned: No such file or directory
docs/overnight/results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/prod2-sha11-research-r01
docs/overnight/results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/prod2-sha11-research-r01/stderr.log
docs/overnight/results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/prod2-sha11-research-r01/result.json
docs/overnight/results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/prod2-sha11-research-r01/watchdog.log
docs/overnight/results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/prod2-sha11-research-r01/stdout.log
docs/overnight/results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/prod2-sha11-research-r01/run-manifest.json
docs/overnight/FINAL_4H30_REPORT.md:24:**Yes for controlled comparative evaluation (`INDEPENDENT_EVALUATION`), no for DATE 2023 historical identity.** All 6 executed DFGs come directly from the official author repositories at pinned commits `65f042e4` (`Lite`)
docs/overnight/FINAL_4H30_REPORT.md:48:*(Plus Pilot G5 on `stringsearch1`: Stage 2 `solve_fixed_ii` hit `OOM` at `78.757s` / `8 GiB`, while Stage 4 validated `II=2` in `1.218s` / `149.7 MiB` vs Lite `II=2` in `3.219s`.)*
docs/overnight/BOTTLENECK_AND_OOM_ANALYSIS.md:14:| `sha-transform1` | 25 / 29 | 2 | 2 | 2 | 98 | 14 | 113 | 1,808 | 529,410 | **MAPPED II=3** (Pre-RA 10/10: `11.029s`, 743 MiB; Full-RA R=4,10: 3/3 each `10.487s`/`10.535s`, ~725 MiB) |
docs/overnight/BOTTLENECK_AND_OOM_ANALYSIS.md:28:### B. `gsm1` `898.36s` Runtime Bottleneck (`1.50 GiB`, `6.02M` clauses)
docs/overnight/evidence/codex-g7-final-audit.md:264:**Yes for controlled comparative evaluation (`INDEPENDENT_EVALUATION`), no for DATE 2023 historical identity.** All 6 executed DFGs come directly from the official author repositories at pinned commits `65f04
docs/overnight/evidence/codex-g7-final-audit.md:288:*(Plus Pilot G5 on `stringsearch1`: Stage 2 `solve_fixed_ii` hit `OOM` at `78.757s` / `8 GiB`, while Stage 4 validated `II=2` in `1.218s` / `149.7 MiB` vs Lite `II=2` in `3.219s`.)*
docs/overnight/evidence/codex-g7-final-audit.md:367:| `sha-transform1` | 25 / 29 | 2 | 2 | 2 | 98 | 14 | 113 | 1,808 | 529,410 | **MAPPED II=3** (Pre-RA 10/10: `11.029s`, 743 MiB; Full-RA R=4,10: 3/3 each `10.487s`/`10.535s`, ~725 MiB) |
docs/overnight/evidence/codex-g7-final-audit.md:381:### B. `gsm1` `898.36s` Runtime Bottleneck (`1.50 GiB`, `6.02M` clauses)

exec
/bin/zsh -lc "sed -n '453,525p' src/cgra_corrected.py
git diff --exit-code HEAD -- docs/overnight/results/published_date_2023.csv
cd docs/overnight
shasum -a 256 g3/architecture.json
head -45 g3/original_ra_candidate.json
sed -n '1,62p' results/raw/q-668*/prod2-sha11-research-r01/result.json
rg -n '898\\.3|sum_dom|leg_H' -g '*.py' -g '*.json' -g '"'!raw/**'"' g3 results releases --max-count 1 | cut -c1-180 | head -25
rg -n 'def test|sha256' g3/test_original_ra_contract.py" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
def encode_C3(L, var_info, edges, connections, II, next_var):
    clauses = []

    for edge in edges:
        new_clauses, next_var = encode_edge_dependency(edge, L, var_info, connections, II, next_var)

        clauses += new_clauses

    return clauses, next_var

# =====================================================
# 7. SAT SOLVER
# =====================================================

def solve_mapping(clauses, var_info):

    with Solver(name="glucose3", bootstrap_with=clauses) as solver:

        if not solver.solve():
            print("\nUNSAT - Current constraints are unsatisfiable.")
            return None

        print("\nSAT - Current constraints are satisfiable.")

        model = solver.get_model()

        selected_vars = [
            v for v in model
            if v > 0 and v in var_info
        ]

        mapping = {}

        for v in sorted(selected_vars):
            node, pe, cycle, iteration = var_info[v]

            mapping[node] = (
                pe, cycle, iteration
            )

        return mapping


# =====================================================
# 8. MAIN
# =====================================================

if __name__ == "__main__":

    # -------------------------------------------------
    # Input
    # -------------------------------------------------

    II = 3
    T = 4

    nodes = ["a", "b", "c", "d", "e", "f"]

    # (source, destination, iteration distance)
    edges = [
        ("a", "c", 0),
        ("b", "c", 0),
        ("b", "d", 0),
        ("c", "e", 0),
        ("d", "e", 0),
        ("e", "f", 0)
    ]

    latency = {u: 1 for u in nodes}

    connections = {
        0: {0, 1},
        1: {0, 1, 2},
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
perl: warning: Setting locale failed.
perl: warning: Please check that your locale settings:
	LC_ALL = "C.UTF-8",
	LC_CTYPE = "C.UTF-8",
	LANG = "C.UTF-8"
    are supported and installed on your system.
perl: warning: Falling back to the standard locale ("C").
38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc  g3/architecture.json
{
  "contract_id": "original-research-stage4-ra-v1",
  "decision": "APPROVED",
  "cohort": "INDEPENDENT_EVALUATION",
  "paper_input_verified": false,
  "date_eligibility": "BLOCKED",
  "pathseeker_eligibility": "BLOCKED",
  "production_release": false,
  "author": {
    "repository": "https://github.com/CristianTirelli/SAT-MapIt",
    "revision": "4c2b09452f6cfccd708449da9a2630a39fd32833",
    "entrypoint": "Mapper.findMapping + generateInstructions + RegisterAllocator.generateMapping + printAssembly"
  },
  "research": {
    "repository": "https://github.com/PhamPhuongg13/SAT-MapIt-Research",
    "revision": "120fe154d80eab7caf987bde697bdff957aae1ff",
    "entrypoint": "src.cgra_min_ii_verified.solve_minimum_ii",
    "solver": "g3"
  },
  "architecture": {
    "file": "architecture.json",
    "sha256": "38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc"
  },
  "register_counts": [
    4,
    10
  ],
  "outcome_scope": "full-RA mapping (Original partial physical RA+assembly vs Research M_abstract proven-feasible RA)",
  "reviewable_metric": "validated achieved II on dual-success pairs",
  "runtime_comparable": false,
  "maximum_accepted_ii": 50,
  "trial_timeout_seconds": 900,
  "rows": [
    {
      "id": "bit-count1",
      "artifacts": {
        "nodes": {
          "path": "benchmarks/BitCount/bit_count1_nodes",
          "sha256": "49517485a09f76314dcaf04f3cc1f9e610b577d51a8f91d08a1fc66c70e81052",
          "records": 6
        },
        "edges": {
          "path": "benchmarks/BitCount/bit_count1_edges",
          "sha256": "932b77df6737c578af8065837a2fa251fdae5bae75ed4aa44cc6db36a20a5389",
          "records": 7
{
  "adapter_claim": null,
  "adapter_result_sha256": null,
  "cleanup_seconds": 0.11759758799598785,
  "comparison_eligible": false,
  "completed_at": "2026-12-14T03:44:25.989668+00:00",
  "execution_wall_seconds": 76.85662198900536,
  "exit_code": -9,
  "failure": null,
  "release_sha256": "6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433",
  "started_at": "2026-12-14T03:43:09.015401+00:00",
  "status": "OOM",
  "stderr_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "stdout_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "trial_id": "prod2-sha11-research-r01",
  "usage": {
    "cgroup.events": {
      "frozen": 0,
      "populated": 0
    },
    "cpu.stat": {
      "core_sched.force_idle_usec": 0,
      "system_usec": 3308564,
      "usage_usec": 76830102,
      "user_usec": 73521538
    },
    "memory.events": {
      "high": 0,
      "low": 0,
      "max": 35,
      "oom": 1,
      "oom_group_kill": 0,
      "oom_kill": 1
    },
    "memory.peak": 8589934592
  },
  "validated_ii": null,
  "validation": "NOT_EVALUATED",
  "validator_exit_code": null,
  "validator_wall_seconds": null,
  "witness_sha256": null
}
results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/prod2-gsm1-research-r01/result.json:7:  "execution_wall_seconds": 898.3629961289989,
results/raw/q-6685714b946d73c2b8b6a8b189352387e2da45acd101ae204fa451924a8b1433/checkpoint.json:85:      "execution_wall_seconds": 898.3629961289989,
33:    def test_all_42_legacy_artifacts_and_scope_checks(self):
58:    def test_check_ra_witness_for_original_and_research(self):
124:    def test_original_empty_kernel_returns_unknown_and_exit0_fails_closed(self):

exec
/bin/zsh -lc "cd docs/overnight/results
python3 -B -c 'import json,csv,pathlib,collections
a=[json.loads(l) for l in open('\\''raw_trials.jsonl'\\'')]
def seek(o,k):
 if isinstance(o,dict):
  for n,v in o.items():
   if n==k:yield v
   yield from seek(v,k)
 elif isinstance(o,list):
  for v in o:yield from seek(v,k)
for k in ('\\''runtime_comparable'\\'','\\''paper_input_verified'\\'','\\''date_eligibility'\\''):
 print(k,collections.Counter(tuple(seek(json.load(open(x['\\''manifest_rel'\\''])),k)) for x in a if x['\\''status'\\'']"'!='"'\\''NOT_RUN'\\''))
for x in a:
 if x['\\''status'\\'']=='\\''OOM'\\'':
  m=json.load(open(pathlib.Path(x['\\''manifest_rel'\\'']).with_name('\\''result.json'\\'')))
  print(x['\\''attempt_id'\\''], m['\\''exit_code'\\''],m['\\''usage'\\'']['\\''memory.events'\\'']['\\''oom_kill'\\''],m['\\''usage'\\'']['\\''memory.peak'\\''],x['\\''horizon'\\''],x['\\''clauses'\\''])
 if x['\\''candidate_id'\\'']=='\\''gsm1'\\'' and x['\\''mapper'\\'']=='\\''research'\\'' and x['\\''status'\\'']=='\\''MAPPED'\\'': print(x['\\''attempt_id'\\''],x['\\''wall_s'\\''],x['\\''examined_ii'\\''],x['\\''unsat_calls'\\''])
print(collections.Counter(x['\\''candidate_id'\\''].split('\\''/'\\'')[0] for x in csv.DictReader(open('\\''benchmark_provenance.csv'\\''))))
'
cd ..
sed -n '33,58p' g3/test_original_ra_contract.py
ls g3
rg --files | rg 'scale|bottleneck|fixtures' | head -30" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
runtime_comparable Counter({(False,): 145})
paper_input_verified Counter({(False,): 145})
date_eligibility Counter({(): 145})
prod_ra2r_ss10-stringsearch1-research-R10-r01 -9 1 8589934592 None None
prod_ra2r_sh10-sha11-research-R10-r01 -9 1 8589934592 None None
prod2-gsm1-research-r01 898.3629961289989 [3, 4] 1
prod2-sha11-research-r01 -9 1 8589934592 None None
prod2c-gsm1-research-r02 894.9231553530044 [3, 4] 1
prod2c-gsm1-research-r03 906.796681783002 [3, 4] 1
prod2c-gsm1-research-r04 889.9191512699981 [3, 4] 1
prod2c-gsm1-research-r05 891.8290001580026 [3, 4] 1
prod2c-gsm1-research-r06 898.1622640029964 [3, 4] 1
prod_ra2r-stringsearch1-research-R4-r01 -9 1 8589934592 None None
pilot-stringsearch1-research-1 -9 1 8589934592 None None
prod_ra2r_sh4-sha11-research-R4-r01 -9 1 8589934592 None None
Counter({'work': 13, 'DATE': 11, 'benchmarks': 8, 'mappings': 3})
    def test_all_42_legacy_artifacts_and_scope_checks(self):
        contract = json.loads((HERE / "original_ra_candidate.json").read_text())
        arch = HERE / contract["architecture"]["file"]
        rev = "65f042e4f1e8cf488b366cbc58a5daeea9a308f4"
        with tempfile.TemporaryDirectory() as tmp:
            for row in contract["rows"]:
                files = {}
                for role in ROLES:
                    art = row["artifacts"][role]
                    raw = subprocess.check_output(
                        ["git", "-C", str(LITE), "show", f"{rev}:{art['path']}"]
                    )
                    p = Path(tmp) / f"{row['id']}_{role}"
                    p.write_bytes(raw)
                    files[role] = p
                with self.subTest(row=row["id"]):
                    problem = load_ra_problem(contract, row["id"], arch, files)
                    self.assertEqual(len(problem[0]), row["artifacts"]["nodes"]["records"])
                    self.assertEqual(len(problem[1]), row["artifacts"]["edges"]["records"])
            mutated = dict(contract, runtime_comparable=True)
            with self.assertRaisesRegex(ValueError, "runtime_comparable"):
                load_ra_problem(mutated, "bit-count1", arch, files)
            with self.assertRaisesRegex(ValueError, "register_count"):
                load_ra_problem(contract, "bit-count1", arch, files, register_count=5)

    def test_check_ra_witness_for_original_and_research(self):
COMPARISON_CONTRACT.md
G3_INDEPENDENT_REVIEW.md
ORIGINAL_RA_COMPARISON_CONTRACT.md
architecture.json
candidate.json
candidate_v2.json
check_contract.py
check_ra_witness.py
map_candidate.py
map_original_ra.py
original_ra_candidate.json
test_contract.py
test_original_ra_contract.py

exec
/bin/zsh -lc "rg -n 'sha11|898\\.36|76\\.85|96/100|100/100' docs/overnight/releases/evidence docs/overnight/g3 -g '*.md' | cut -c1-220 | head -35
rg -n '4x4|memory.max|pids.max|swap.max|8581C' docs/overnight/results/raw -g '*environment*' --max-count 2 | cut -c1-170 | head
git status --short -- src/ tests/
rg -n 'def offset_time_domains|def encode_edge_dependency' src/{minimum_ii_domain,cgra_corrected}.py
rg -n 'sha-transform1|gsm1' docs/overnight/results/RESULT_ANALYSIS.md | cut -c1-280" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
docs/overnight/g3/ORIGINAL_RA_COMPARISON_CONTRACT.md:10:- **Authoritative public DFGs:** Pinned files from `https://github.com/CristianTirelli/SAT-MapIt-Lite` (`65f042e4f1e8cf488b366cbc58a5daeea9a308f4`) for `bit-count1`
docs/overnight/releases/evidence/g5_gate.md:1:G5 Pilot PASS on cgra (q-00b6aa3e: Lite II=2 in 3.219s, Research Stage 4 II=2 in 1.218s, both VALID_PRE_RA_WITNESS; Stage 2 OOM recorded in q-b3c14e05; Codex G3 v2 96/100 APP
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
src/cgra_corrected.py:419:def encode_edge_dependency(edge, L, var_info, connections, II, next_var):
src/minimum_ii_domain.py:82:def offset_time_domains(nodes, edges, II):
9:3. **`INDEPENDENT_EVALUATION (production)` Pre-RA (`lite-research-stage4-pre-ra-v2`, Codex 96/100 `APPROVED`):** `SAT-MapIt-Lite` (`65f042e4`) vs `Research Stage 4` (`120fe154`) across 6 public DFGs (`bit-count1`, `reverse-bits1`, `stringsearch1`, `sha-transform1`, `gsm1`, `sha
10:4. **`INDEPENDENT_EVALUATION (production, full-RA)` (`original-research-stage4-ra-v1`, Codex 100/100 `APPROVED`):** `SAT-MapIt Original` (`4c2b0945`) vs `Research Stage 4` (`120fe154`, `solve_minimum_ii` under `M_abstract`) at `R in {4, 10}`. Research **beat Original by 1 cycl

exec
/bin/zsh -lc "PYTHONDONTWRITEBYTECODE=1 python3 docs/overnight/results/audit_workbook.py docs/overnight/results
cd docs/overnight/results
python3 -B -c 'import json,csv,collections,statistics
a=[json.loads(l) for l in open('\\''raw_trials.jsonl'\\'')]
for x in a:
 if x['\\''status'\\'']=='\\''MAPPED'\\'' and x['\\''mapper'\\'']=='\\''research'\\'' and x['\\''attempt_id'\\''] in ('\\''prod2-gsm1-research-r01'\\'','\\''pilot-stringsearch1-research-stage4-1'\\''):
  m=json.load(open(__import__('\\''pathlib'\\'').Path(x['\\''manifest_rel'\\'']).with_name('\\''result.json'\\'')))
  print(x['\\''attempt_id'\\''], x['\\''peak_rss_KiB'\\''],m['\\''usage'\\'']['\\''memory.peak'\\''])
print('\\''sha-transform full validator scope'\\'',collections.Counter((x['\\''mapper'\\''],x['\\''validator_scope'\\''],x['\\''proof_scope'\\'']) for x in a if x['\\''is_full_ra'\\''] and x['\\''status'\\'']=='\\''MAPPED'\\''))
print('\\''revisions'\\'',collections.Counter((x['\\''cli_tool'\\''],x['\\''revision'\\'']) for x in a if x['\\''status'\\'']"'!='"'\\''NOT_RUN'\\''))
'
cd ..
sed -n '419,452p' ../../src/cgra_corrected.py
sed -n '62,85p' ../../src/cgra_fixed_ii_verified.py
rg --files -g '*sha11*' | head -20" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 9ms:
{
  "status": "AUDIT_PASS",
  "sheets": 19,
  "published_date_rows": 44,
  "date_blockers": 44,
  "raw_trials": 215,
  "executed_trials": 145,
  "validated_trials": 139,
  "eligible_ii_groups": 12
}
pilot-stringsearch1-research-stage4-1 146184 149692416
prod2-gsm1-research-r01 1534620 1571450880
sha-transform full validator scope Counter({('original', 'original_partial_ra_and_assembly', 'original_first_sat_with_ra_and_assembly'): 24, ('research', 'M_abstract_full_ra_proven_feasible', 'M_abstract_full_ra_exact_min_ii'): 18})
revisions Counter({('lite', '65f042e4f1e8cf488b366cbc58a5daeea9a308f4'): 50, ('research-stage4', '120fe154d80eab7caf987bde697bdff957aae1ff'): 48, ('original', '4c2b09452f6cfccd708449da9a2630a39fd32833'): 24, ('research-stage4-ra', '120fe154d80eab7caf987bde697bdff957aae1ff'): 22, ('research', '120fe154d80eab7caf987bde697bdff957aae1ff'): 1})
def encode_edge_dependency(edge, L, var_info, connections, II, next_var):
    clauses = []

    candidate_pairs = build_candidate_pairs(edge, L, var_info) #timing
    A = build_A(candidate_pairs, var_info, connections) #connectivity
    B = build_B(candidate_pairs, var_info, connections) #connectivity

    #Data preservation

    gamma_terms, new_clauses, next_var = encode_gamma(A, var_info, II, next_var)
    clauses += new_clauses

    zeta1_terms, new_clauses, next_var = encode_zeta1(B, var_info, II, next_var)
    clauses += new_clauses

    zeta2_terms, new_clauses, next_var = encode_zeta2(A, var_info, II, next_var)
    clauses += new_clauses

    literals = []
    for x in gamma_terms:
        literals.append(x)
    for x in zeta1_terms:
        literals.append(x)
    for x in zeta2_terms:
        literals.append(x)

    clauses.append(literals)

    return clauses, next_var

# -----------------------------------------------------
# 6.7. Encode all DFG dependencies
# -----------------------------------------------------

def sufficient_horizon(nodes, edges, II):
    """Finite existence-complete horizon for the stated fixed-II model.

    Componentwise translations by multiples of II preserve every modulo slot
    and every edge delay.  A component with tree bound B can therefore be
    translated so its root lies in [B, B+II-1], placing all nodes inside
    [0, 2B+II-1].
    """
    nodes = list(nodes)
    if not nodes:
        return 0
    bounds = component_tree_bounds(nodes, edges, II)
    return max(2 * bound + II for _, bound in bounds)


def build_complete_time_domain(nodes, edges, II):
    """Return every integer time in the proven sufficient horizon."""
    horizon = sufficient_horizon(nodes, edges, II)
    return {node: list(range(horizon)) for node in nodes}, horizon


def build_fixed_ii_problem(nodes, edges, connections, II):
    """Build the complete-domain CNF and its mapping-literal metadata."""
    nodes = list(nodes)
releases/prod_ra2r_sha11_4.json
releases/prod_ra2r_sha11_10.json
releases/row_reviews/prod2-sha11-lite-r06.json
releases/row_reviews/prod2-sha11-lite-r10.json
releases/row_reviews/prod2-sha11-research-r01.json
releases/row_reviews/prod2-sha11-lite-r07.json
releases/row_reviews/prod_ra2r-sha11-research-R4-r01.json
releases/row_reviews/prod2-sha11-research-r10.json
releases/row_reviews/prod2-sha11-research-r06.json
releases/row_reviews/prod2-sha11-research-r07.json
releases/row_reviews/prod2-sha11-lite-r01.json
releases/row_reviews/prod_ra2r_sh4-sha11-research-R4-r01.json
releases/row_reviews/prod2-sha11-research-r04.json
releases/row_reviews/prod_ra2o-sha11-original-R4-r01.json
releases/row_reviews/prod2-sha11-lite-r02.json
releases/row_reviews/prod2-sha11-research-r08.json
releases/row_reviews/prod_ra2r_sh10-sha11-research-R10-r01.json
releases/row_reviews/prod2-sha11-research-r09.json
releases/row_reviews/prod2-sha11-lite-r03.json
releases/row_reviews/prod2-sha11-research-r05.json

codex
**Score 89/100 · Verdict NOT APPROVED · 0 HIGH, 0 CRITICAL**

The workbook and trial ledger passed the core checks. Report discrepancies and unsupported diagnostic claims put the deliverables below the 90-point threshold.

### Verified

- Ran `python3 docs/overnight/results/audit_workbook.py docs/overnight/results` with bytecode writes disabled. It returned `AUDIT_PASS` for 19 sheets. Audited the checked-out `agy/overnight-20261214` working tree, including its local changes. No files were modified.
- `git diff origin/main -- src/ tests/` returned zero diff output and exit 0. `origin/main` resolves to the accepted Stage 4 commit `120fe154d80eab7caf987bde697bdff957aae1ff`.
- All nine SHA-256 values in the final report matched `SHA256SUMS` and the actual files. The separately cited `architecture.json` digest also matched.
- Independently counted 16 queues and 215 rows. Of 145 executed trials, 139 were validated `MAPPED` and six were `OOM`. The other 70 were `NOT_RUN`. The comparison CSVs each contain 20 rows.
- Recomputed the reported successful-run wall-time medians from JSONL. The II results reconcile to five pre-RA production ties and six full-RA production comparisons with two wins and four ties. Both wins are `bit-count1`, `4 → 3` at `R=4` and `R=10`, a one-cycle or 25% reduction. The eligible pilot tie is separate.
- All 20 runtime speedup cells are blank and all 20 runtime rows are ineligible. All 215 ledger rows have `runtime_eligible=false`, and all 145 executed manifests have `runtime_comparable=false`. The reports claim no computed runtime speedup ratio.
- All six OOM result files record exit `-9`, `oom_kill=1`, and a peak of 8,589,934,592 bytes. Times in seconds are Stage 2 pilot `stringsearch1` **78.757**, full-RA `stringsearch1` **70.937 / 71.499**, pre-RA `sha11` **76.857**, and full-RA `sha11` **76.501 / 76.586**. Research full-RA `gsm1` is `NOT_RUN` at both register counts.
- All 44 published DATE configurations join one-to-one to `BLOCKED` rows by benchmark and geometry. The DATE CSV is unchanged from branch `HEAD`. PathSeeker is separately `BLOCKED`, and `isqrt321` is `EXCLUDED`. DATE, pilot, production pre-RA, and production full-RA remain distinct. Provenance records reconcile to 11 historical inputs and 24 public candidates, with six executed benchmarks.

### Findings

- **MEDIUM · OOM attribution and scaling evidence (−5).** The OOM files establish the kills, but contain no adapter result identifying the failing function. The source supports the `stringsearch1` fallback explanation. The exact `sha11` failure site in `encode_C3`, per-II scaling values absent from the ledger, and the promised threshold-change fix remain unverified. The analysis also gives `sufficient_horizon` as `2 * sum(tree_bounds) + II`; the source takes `max(2 * bound + II)` across components.
- **MEDIUM · Trial interpretation (−4).** The final report attributes `sat_s=0.078` and `ra_s=0.0001` to Original `bit-count1` at `R=4`. Those are Research medians, and Original has nulls for both fields. The bottleneck table’s Research counts use `10/10` for pre-RA `sha-transform1`, `3/3` per full-RA register count, and `6/6` for pre-RA `gsm1`. The ledger totals are `10/20`, `3/4` per register count, and `6/19`. `898.363s` is a single `gsm1` trial; the median is `896.543s`.
- **LOW · Units and provenance wording (−2).** The Stage 4 pilot peak of 149,692,416 bytes is **142.76 MiB**, not 149.7 MiB. The provenance ledger has **11** unresolved historical input records, while the final report’s “42 historical IR/loop-provenance gaps” count has no corresponding ledger count. The 42-file test checks Lite bytes against contract digests; both upstream trees were unavailable for an independent byte-by-byte rehash. The 145 executed manifests carry `paper_input_verified=false`, while `date_eligibility=BLOCKED` is recorded at contract and blocker level rather than as a per-trial field.
tokens used
41,068
**Score 89/100 · Verdict NOT APPROVED · 0 HIGH, 0 CRITICAL**

The workbook and trial ledger passed the core checks. Report discrepancies and unsupported diagnostic claims put the deliverables below the 90-point threshold.

### Verified

- Ran `python3 docs/overnight/results/audit_workbook.py docs/overnight/results` with bytecode writes disabled. It returned `AUDIT_PASS` for 19 sheets. Audited the checked-out `agy/overnight-20261214` working tree, including its local changes. No files were modified.
- `git diff origin/main -- src/ tests/` returned zero diff output and exit 0. `origin/main` resolves to the accepted Stage 4 commit `120fe154d80eab7caf987bde697bdff957aae1ff`.
- All nine SHA-256 values in the final report matched `SHA256SUMS` and the actual files. The separately cited `architecture.json` digest also matched.
- Independently counted 16 queues and 215 rows. Of 145 executed trials, 139 were validated `MAPPED` and six were `OOM`. The other 70 were `NOT_RUN`. The comparison CSVs each contain 20 rows.
- Recomputed the reported successful-run wall-time medians from JSONL. The II results reconcile to five pre-RA production ties and six full-RA production comparisons with two wins and four ties. Both wins are `bit-count1`, `4 → 3` at `R=4` and `R=10`, a one-cycle or 25% reduction. The eligible pilot tie is separate.
- All 20 runtime speedup cells are blank and all 20 runtime rows are ineligible. All 215 ledger rows have `runtime_eligible=false`, and all 145 executed manifests have `runtime_comparable=false`. The reports claim no computed runtime speedup ratio.
- All six OOM result files record exit `-9`, `oom_kill=1`, and a peak of 8,589,934,592 bytes. Times in seconds are Stage 2 pilot `stringsearch1` **78.757**, full-RA `stringsearch1` **70.937 / 71.499**, pre-RA `sha11` **76.857**, and full-RA `sha11` **76.501 / 76.586**. Research full-RA `gsm1` is `NOT_RUN` at both register counts.
- All 44 published DATE configurations join one-to-one to `BLOCKED` rows by benchmark and geometry. The DATE CSV is unchanged from branch `HEAD`. PathSeeker is separately `BLOCKED`, and `isqrt321` is `EXCLUDED`. DATE, pilot, production pre-RA, and production full-RA remain distinct. Provenance records reconcile to 11 historical inputs and 24 public candidates, with six executed benchmarks.

### Findings

- **MEDIUM · OOM attribution and scaling evidence (−5).** The OOM files establish the kills, but contain no adapter result identifying the failing function. The source supports the `stringsearch1` fallback explanation. The exact `sha11` failure site in `encode_C3`, per-II scaling values absent from the ledger, and the promised threshold-change fix remain unverified. The analysis also gives `sufficient_horizon` as `2 * sum(tree_bounds) + II`; the source takes `max(2 * bound + II)` across components.
- **MEDIUM · Trial interpretation (−4).** The final report attributes `sat_s=0.078` and `ra_s=0.0001` to Original `bit-count1` at `R=4`. Those are Research medians, and Original has nulls for both fields. The bottleneck table’s Research counts use `10/10` for pre-RA `sha-transform1`, `3/3` per full-RA register count, and `6/6` for pre-RA `gsm1`. The ledger totals are `10/20`, `3/4` per register count, and `6/19`. `898.363s` is a single `gsm1` trial; the median is `896.543s`.
- **LOW · Units and provenance wording (−2).** The Stage 4 pilot peak of 149,692,416 bytes is **142.76 MiB**, not 149.7 MiB. The provenance ledger has **11** unresolved historical input records, while the final report’s “42 historical IR/loop-provenance gaps” count has no corresponding ledger count. The 42-file test checks Lite bytes against contract digests; both upstream trees were unavailable for an independent byte-by-byte rehash. The 145 executed manifests carry `paper_input_verified=false`, while `date_eligibility=BLOCKED` is recorded at contract and blocker level rather than as a per-trial field.
