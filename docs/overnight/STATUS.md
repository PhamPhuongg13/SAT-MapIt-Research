# SAT-MapIt Overnight & Controlled Comparative Evaluation Status

**As of:** 14 December 2026, ~12:55 ICT (`05:55 UTC`). **Orchestration Branch:** `agy/overnight-20261214`.
**Accepted Stage 4 Baseline (`src/`, `tests/`):** `120fe154d80eab7caf987bde697bdff957aae1ff` (unmodified; verified `git diff origin/main -- src/ tests/` empty).

| Gate | Status | Evidence / Reviewer / Score |
|---|---|---|
| G0 VM & Access | **PASS (`APPROVED`)** | Delegated cgroup v2 `user@1002.service/app.slice` (`memory.max=8 GiB`, `memory.swap.max=0`, `pids.max=64`, `cpu_id=0`); zero lingering cgroup dirs after every batch (`evidence/cgroup-preflight-delegated-2026-12-14.txt`). |
| G1 DATE Identity & PathSeeker | **BLOCKED (Track Preserved)** | All 44 DATE 2023 configs remain `BLOCKED` pending run-linked IR/loop extraction; `PathSeeker` remains `BLOCKED`. Scope shifted per owner update to controlled comparative evaluation on `cgra`. |
| G2 Environment | **PASS (`PASS_G2_SCOPE`, 92/100)** | Commit `6700048d2b7d597d9f98631a5532988383aacdd1`; 33/33 VM tests. |
| G3 Pre-RA Contract (v1 & v2) | **APPROVED (93/100 & 96/100)** | AGY `research` review `93/100`; Codex CLI review `96/100` (`G3_V2_CODEX_INDEPENDENT_REVIEW.md`, `candidate_v2.json`, 6 benchmarks; `isqrt321` excluded). |
| G3 Full-RA Contract (`Original 4c2b0945`) | **APPROVED (100/100)** | Codex CLI review `100/100` on `02a5d16` (`G3_ORIGINAL_RA_CODEX_REVIEW_V4.md`, `original_ra_candidate.json`, `R in {4, 10}`, 42 legacy files verified, 3/3 unittest OK). |
| G4 Supervisor & External Validator | **APPROVED (95/100)** | AGY `research` review `95/100` on `42ac7685` (`RUNNER_INDEPENDENT_REVIEW.md`), 47/47 supervisor tests + 8/8 pre-RA contract tests on `cgra`. |
| G5 Pilot | **PASS** | `q-00b6aa3e` Stage 4 (`II=2`, `1.218s`) vs Lite (`II=2`, `3.219s`); `q-b3c14e05` Stage 2 `OOM` (`78.757s`) preserved (`PILOT_REPORT.md`). |
| G6 Production Controlled Evaluation | **COMPLETED WITHIN WINDOW** | 16 executed queues, 145 executed trials, 139 `VALID_PRE_RA_WITNESS`, 6 OOMs preserved; 11 production matched II comparison groups (**2 Research wins, 9 ties, 0 losses**). Dispatch stopped cleanly at `12:44:55 ICT`. |
| G7 Workbook, Reports & Final Audit | **AUDIT_PASS / CODEX FINAL AUDIT IN PROGRESS** | 19-sheet `SAT_MapIt_Benchmark_Results.xlsx` + 8 exports + `SHA256SUMS` pass `audit_workbook.py` cleanly; see `FINAL_4H30_REPORT.md`. |
