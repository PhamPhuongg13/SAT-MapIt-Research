# Independent audit — Stage 6 & Research V3

**Pinned SHA:** `9938d974aa5d52196ba91077b384a81f85ac8cda` — checkout matches.  
**Verdict: CHANGES_REQUIRED** — score is below the §8.4 target of 90, and MEDIUM-02 and MEDIUM-04 remain open.

| §8.4 category | Score |
|---|---:|
| Correctness & proof boundaries | 23/25 |
| Fair experiment & provenance | 18/20 |
| Reproducibility & raw evidence | 18/20 |
| Analysis & ranking honesty | 15/15 |
| Readable Vietnamese, diagrams & clear tables | 13/15 |
| Artifact consistency | 2/5 |
| **Total** | **89/100** |

## Finding status

| Finding | Status |
|---|---|
| HIGH-01..05 | **CLOSED** |
| MEDIUM-01 | **PASS** |
| MEDIUM-02 | **OPEN** |
| MEDIUM-03 | **CLOSED** |
| MEDIUM-04 | **OPEN** |
| MEDIUM-05 | **CLOSED** |
| HIGH-V3-01..03 | **CLOSED** |

## Requested checks

- **MEDIUM-04 — fail.** The benchmark totals and `cgra TERMINATED` state agree across the handoff, start page, gate, heartbeat, and run queue. There is no `97.6` or manual-workbook score claim in the checked state files. However, the remediation register still marks MEDIUM-02/04/05 `FIX_APPLIED_PENDING_FINAL_AUDIT`, and the ledger says Codex is currently running an older task even though that task is marked `DONE`. The queue’s `pending_continuation` values are zero. See [CROSS_AGENT_LEDGER.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v4/docs/stage6/20261214t180608z/CROSS_AGENT_LEDGER.md), [RUN_QUEUE.json](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v4/docs/stage6/20261214t180608z/RUN_QUEUE.json), and [FINALIZATION_REMEDIATION_REGISTER.csv](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v4/docs/stage6/20261214t180608z/FINALIZATION_REMEDIATION_REGISTER.csv).

- **MEDIUM-05 — pass.** Both V3 documents include the seven-class Adaptive RecMII comparison. They frame the gain as a microbenchmark result, and describe R9/G05 as inconclusive without claiming speedup. See [V3_RESULTS_VI.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v4/docs/stage6/20261214t180608z/V3_RESULTS_VI.md) and [CORE_METHOD_SELECTION_VI.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v4/docs/stage6/20261214t180608z/CORE_METHOD_SELECTION_VI.md).

- **MEDIUM-02 — fail for the sample set.** D14 and G05 provide tailored formulations, pseudocode, examples, deltas, and scope limits. A01, I02, I04, and L01 include examples and explicitly avoid unsupported performance claims, but their mathematical model and pseudocode are generic templates rather than formulations or algorithms specific to those methods. Several also retain next-step text that implies the completed V2 campaign is still pending. See the [sample dossiers](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v4/docs/stage6/20261214t180608z/experiments/).

## Remaining findings

- **Critical: 0**
- **High: 0**
- **Medium: 2** — MEDIUM-02, MEDIUM-04
- **Low: 1** — stale campaign-next-step wording in sample dossiers

Source-level correctness and independent regeneration of benchmark results were **NOT_CHECKED**.