# CODEX P3 Production Re-audit

**Pinned SHA:** `a17c88ed0328f9adf4bfda7ca72f7d62e0317335` (matches `HEAD`)

## Result

**APPROVED — 96/100; zero critical and zero high findings.** The V2 facts reconcile to the checkpoint and trial artifacts. Ranking and minimum-II claims are supported within their stated scope. The V2 results are correctly presented as Round-1 single-repeat screening, not three-repeat confirmation.

## Checks

- **Raw parity:** Reconciled all 60 `raw/screen-r1/` rows and all 270 `raw/v2-confirm/` queue rows. Every harvested row’s recorded manifest, result, and adapter-result SHA matched its file; no hash mismatch was found. Screen-R1 reports 41 `MAPPED`, 3 `TIMEOUT`, and 16 `OOM`; V2 reports 100 `MAPPED`, 12 `OOM`, 1 `WATCHDOG_LOST`, and 157 `NOT_RUN`.
- **Validator and denominators:** All 41 Screen-R1 `MAPPED` records and all 100 V2 `MAPPED` records carry passing witness validation. V2’s mapped split is 33 `VALID_PRE_RA_WITNESS` and 67 `VALID_M_ABSTRACT_RA_WITNESS`; its 12 OOM plus one watchdog-lost trial are `NOT_EVALUATED`. No unvalidated `MAPPED` row was found. The 12 OOM and one lost trial are retained in the full V2 status counts; ranking success uses the explicitly stated 16 matched Round-1 blocks.
- **All 21 `sha11` rows:** `checkpoint.json` has 7 `a0-sha11` trial rows (one `WATCHDOG_LOST`, six `NOT_RUN`) and 14 `a1-sha11` rows (R=4 and R=10). In A1, 8 are `MAPPED` at II=8 with `VALID_M_ABSTRACT_RA_WITNESS` and 6 are OOM. This matches `V2_RESULTS_VI.md`, `EXPERIMENT_RANKING.md`, and `MASTER_REPORT_VI.md`.
- **Screening disclosure:** All three reports state 113/270 executed, 16/18 complete seven-variant cells, and single-repeat Round-1 screening. They report 157 `NOT_RUN`; the unmatched work is not described as completed evidence. `V2_RESULTS_VI.md` also states 100/100 mapped validator passes and 13 `NOT_EVALUATED` outcomes.
- **MII and optimality:** All 16 rows in `tables/v2_mii_components.csv` match the corresponding adapter results for `ResMII`, `RecMII`, `mII`, and `validated_ii`. For rows where the returned II is above `mII`, the V2 adapter records its `certified_lower_bound` and per-II search; `gsm1` records II=3 UNSAT before II=4 SAT. `sha-transform1` has a certified bound of 3 despite `mII=2`, and its search starts at II=3. Rows starting at `mII` rely on that lower bound and a validated feasible witness at the same II. The independent validator certifies feasibility at returned II; it is not presented as an independent lower-II UNSAT checker. No claim exceeds the reviewed-search/certified-bound evidence found.
- **Ranking and cross-contract scope:** Recomputed the geometric mean wall and peak-memory ratios on matched MAPPED variant/baseline pairs from the 16 complete blocks. Displayed ratios and scores in `EXPERIMENT_RANKING.md` reproduce (rounding to display precision), including `v2_all` 99.99, `v2_cd19` 98.04, and `v2_cegar` 96.49. Speedup ratios compare each variant only with `c03_d12` in the same matched block; the documents keep cgroup production, local cohort diagnostics, Z3 fallbacks, and physical-partial evidence on separate tiers.
- **Workbook:** Inspected the live OOXML in `Overview` and `Ranking_Formula`. Overview counts all 270 rows by status; Ranking formulas use the 16-cell mapped count and the same score expression and normalization constants as §8.1. The GM ratios are stored as inputs, matching the ranking table. Formula cells have empty cached `<v>` values, so a viewer that does not recalculate may display blanks until recalculation.
- **Shutdown:** `VM_SHUTDOWN_REPORT.md` reports the V2 production VM as terminated after the 113-row dispatch stop and again after the short harvest session; its referenced status evidence is consistent with the reported terminal state and timestamps.

## Finding

- **LOW — Workbook preview may show blank formula results.** The formula cells in `Overview` and `Ranking_Formula` contain formulas but no cached values. Spreadsheet applications that recalculate will evaluate them; a static preview or parser relying on cached values may not. Saving recalculated cached values would make previews more reliable.

The referenced §8.4 scoring rubric was not present in this worktree; the score applies the supplied acceptance threshold and the checks above. No other tracked files were modified.

```json
{
  "task_id": "TASK-CODEX-04",
  "pinned_sha": "a17c88ed0328f9adf4bfda7ca72f7d62e0317335",
  "decision": "APPROVED",
  "score": 96,
  "critical": 0,
  "high": 0,
  "medium": 0,
  "low": 1,
  "findings": [
    {
      "id": "CODEX-P3-LOW-01",
      "severity": "low",
      "location": "docs/stage6/20261214t180608z/EXPERIMENT_WORKBOOK.xlsx (Overview, Ranking_Formula)",
      "summary": "Formula cells have no cached results, so static previews may show blanks until recalculation."
    }
  ]
}
```
