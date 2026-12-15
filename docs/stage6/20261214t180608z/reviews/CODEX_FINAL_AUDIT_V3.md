## Independent audit — SAT-MapIt Stage 6 & Research V3

**Pinned SHA:** `27f5dfae1b7c25237e1544e0d8d80cfe29f044fe` — checkout matches.

**Score: 87/100 against §8.4**  
**Verdict: CHANGES_REQUIRED** — §8.4 sets a 90-point target; three Medium findings remain.

| §8.4 category | Score |
|---|---:|
| Correctness & proof boundaries | 23/25 |
| Fair experiment & provenance | 18/20 |
| Reproducibility & raw evidence | 18/20 |
| Analysis & ranking honesty | 14/15 |
| Readable Vietnamese, diagrams & clear tables | 13/15 |
| Artifact consistency | 1/5 |
| **Total** | **87/100** |

**Scope note:** This was a documentation and state audit. Source-level correctness and independent regeneration of benchmark results are **NOT_CHECKED**.

## Requested checks

- **Registry — PASS:** 30 rows report `270/231/270` (attempted/valid/comparable); no stale count in those rows. ([EXPERIMENT_REGISTRY.csv](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v3/docs/stage6/20261214t180608z/EXPERIMENT_REGISTRY.csv))
- **Handoff/report — PASS:** zero occurrences of obsolete `97.6/95.2/94.7/87.1` scores in either file. The handoff and ranking table use provisional bounds `[71.2, 86.2]`. ([HANDOFF.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v3/docs/stage6/20261214t180608z/HANDOFF.md), [MASTER_REPORT_VI.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v3/docs/stage6/20261214t180608z/MASTER_REPORT_VI.md), [ranking_official_8_1.csv](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v3/docs/stage6/20261214t180608z/tables/ranking_official_8_1.csv))
- **Cross-agent ledger — PARTIAL:** no stale `113/270` continuation text; its VM row reports V2 `270/270`, shared cohort `81/81`, R8/V3 `20/20`, and `cgra TERMINATED`. However, its task table still has queued/pending entries.
- **§8.4 materials — PARTIAL:** the rubric preserves the required weights, correctness hard gate, provisional ranking policy, and proof boundaries. V3 results appropriately label the R9 comparison inconclusive and avoid claiming a speedup. The remediation register still shows stale pending-review statuses for earlier findings.

## Finding status

| Finding | Status | Audit result |
|---|---|---|
| HIGH-01 | **CLOSED** | All 30 measured registry rows now show 270/231/270. |
| HIGH-02 | **CLOSED** | The handoff and report use provisional §8.1 bounds; obsolete scores are absent. |
| HIGH-03 | **CLOSED** | The final decision discloses which features `v2_all` does not invoke. |
| HIGH-04 | **CLOSED** | This final independent audit addresses the missing audit requirement. |
| HIGH-05 | **CLOSED** | A root-cause report exists and documents the external stop and later completion. |
| MEDIUM-01 | **PASS** | Ranking documentation distinguishes backend fallbacks from native solver controls. |
| MEDIUM-02 | **OPEN** | Experiment dossiers such as D14 and G05 remain brief and do not meet the register’s promised 25-item evidence depth. |
| MEDIUM-03 | **CLOSED** | Novelty categories are qualified and compared against the cited literature and MonoMap. |
| MEDIUM-04 | **OPEN** | State artifacts conflict: `START_HERE_VI.md` says the campaign is complete, then repeats stale open findings and claims workbook scores were manually entered; the cross-agent ledger retains queued tasks. |
| MEDIUM-05 | **OPEN — PARTIAL** | R7/R8/R10 are discussed with measured outcomes, but R9 remains inconclusive and no Adaptive RecMII experiment is documented in the reviewed results. |
| HIGH-V3-01 | **CLOSED** | Register marks it closed; no contrary issue found in the reviewed results. |
| HIGH-V3-02 | **CLOSED** | Register marks it closed; results describe independent validation. |
| HIGH-V3-03 | **CLOSED** | Ranking uses bounded signed-effect scores and provisional intervals. |

## Remaining findings

- **Critical: 0; High: 0.**
- **Medium: 3** — MEDIUM-02, MEDIUM-04, MEDIUM-05.
- **Low: 0.**