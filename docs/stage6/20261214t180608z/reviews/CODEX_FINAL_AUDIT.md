# §8.4 Independent Scientific Audit

**Target:** SAT-MapIt Stage 6 & Research V3 at `88edf837a5595af2cd1901e09cf265b7a0ca80e3`  
**Verdict: APPROVED — 91/100.** No unresolved Critical or High findings. Two Medium findings remain; neither blocks approval under §8.4.

| §8.4 category | Score | Audit result |
|---|---:|---|
| Correctness & proof boundaries | **24/25** | The V2 results report all 231 mapped runs passing validation; the 39 OOM runs are marked not evaluated. V3 reports 18/18 production runs as `PROVEN_FEASIBLE`. `RUNTIME_FEATURE_MANIFEST.json` explicitly says K10, F08, and J12 were not invoked by `v2_all`, consistent with the ranking’s scope. |
| Fair experiment & provenance | **19/20** | V2 and V3 results are distinguished by cohort and resource context; OOM remains in the success denominator. The early shutdown has a documented external-stop cause and continuation history. |
| Reproducibility & raw evidence | **18/20** | Found 113 V2 result records in `raw/v2-confirm` and 158 in `raw/v2-cont`: 271 records total because the historical `WATCHDOG_LOST` run is retained alongside its retry. That yields 270 planned trials: 231 mapped and 39 OOM. V3 has 51 result rows. The workbook has 19 sheets and 75 formula cells, all with cached values; no cached formula errors found. |
| Analysis & ranking honesty | **14/15** | `EXPERIMENT_RANKING.md` gives the specified §8.1 weights and labels the 50/30/20 measure as auxiliary. The novelty matrix uses qualified categories and states the evidence limits. |
| Readable Vietnamese, diagrams & clear tables | **14/15** | The reviewed Vietnamese reports use structured tables and clearly state cohort, status, and claim boundaries. |
| Artifact consistency | **2/5** | The headline status files agree on 270 V2 trials, 51 V3 trials, and VM termination. However, the run queue retains the initial partial batch summary, and three SHA manifest entries point to absent files. |

## Findings

- **Medium — Run queue does not reflect the completed continuation.** `RUN_QUEUE.json` reports overall completion but lists only the initial partial V2 batch (`100 MAPPED`, `12 OOM`, `1 WATCHDOG_LOST`, `157 NOT_RUN`) and has no continuation or V3 batch entry. This conflicts with the raw continuation records and the completion claims in `HANDOFF.md`, `GATE_STATUS.json`, and `HEARTBEAT.json`.
- **Medium — SHA256 manifest has three missing-file entries.** Verification failed for `scripts/__pycache__/build_all_deliverables.cpython-315.pyc`, `run_cohort_benchmarks.cpython-315.pyc`, and `run_focused_ablation.cpython-315.pyc`. The other checked entries passed. These appear to be transient cache artifacts, but the manifest is not fully verifiable as written.

## Checks and limits

The requested claims were checked in [EXPERIMENT_RANKING.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit/docs/stage6/20261214t180608z/EXPERIMENT_RANKING.md), [RUNTIME_FEATURE_MANIFEST.json](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit/docs/stage6/20261214t180608z/RUNTIME_FEATURE_MANIFEST.json), the named raw cohorts, shutdown reports, novelty matrix, workbook, checksums, and state files.

**NOT_CHECKED:** I did not rerun the experiments or independently re-prove every solver theorem and implementation across all 115 candidates. The workbook’s formulas and cached values were inspected in the XLSX files; a spreadsheet application recalculation was not performed.