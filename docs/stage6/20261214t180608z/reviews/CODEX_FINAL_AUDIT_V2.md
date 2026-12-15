## Independent audit — pinned SHA `89927a05c63fde42f545da88f638b061ca4cb4be`

**Score: 82/100** against §8.4  
**Verdict: CHANGES_REQUIRED**

| §8.4 category | Score |
|---|---:|
| Correctness and proof boundaries | 24/25 |
| Fair experiment and provenance | 16/20 |
| Reproducibility and raw evidence | 18/20 |
| Analysis and ranking honesty | 10/15 |
| Vietnamese and readability | 13/15 |
| Artifact consistency | 1/5 |
| **Total** | **82/100** |

The checkout matches the pinned SHA. The report uses the bounded signed-effect results from `ranking_official_8_1.csv`; I found none of the obsolete §8.1 scores in `MASTER_REPORT_VI.md`. However, the registry still contains old run counts, and the handoff repeats the obsolete scores.

## Finding status

| Finding | Status | Audit result |
|---|---|---|
| HIGH-01 | **OPEN** | D14/G05 prose and `blocked_rows.csv` state 270/270 V2 and 81/81 cohort completion. But 30 registry rows still show 113 attempted, 100 valid, and 112 comparable. |
| HIGH-02 | **PARTIAL — OPEN** | `MASTER_REPORT_VI.md` passes; `HANDOFF.md` still presents 97.6/95.2/94.7/87.1 as official §8.1 scores, contradicting the provisional table. |
| HIGH-03 | **CLOSED** | `FINAL_CANDIDATE_DECISION_VI.md` discloses the V2 features not invoked in production. |
| HIGH-04 | **CLOSED** | This final independent audit has been performed. |
| HIGH-05 | **CLOSED** | The early VM shutdown has a root cause report. |
| MEDIUM-01 | **PASS** | `EXPERIMENT_RANKING.md` correctly labels I02–I05 and distinguishes fallback solvers from native SciPy/OR-Tools controls. |
| MEDIUM-02 | **PARTIAL — OPEN** | D14/G05 reports no longer contain the stale 113/270 claim and state completed totals. Registry numeric fields remain stale. |
| MEDIUM-03 | **PASS** | `NOVELTY_MATRIX_VI.md` uses qualified novelty categories and notes the limits on R9 evidence. |
| MEDIUM-04 | **PARTIAL** | `GATE_STATUS.json`, `HANDOFF.md`, `HEARTBEAT.json`, and `RUN_QUEUE.json` agree on campaign completion and VM termination. The handoff’s ranking and remaining-issues text is outdated. |
| MEDIUM-05 | **PASS** | V3 results and core selection label the targeted R9 comparison inconclusive and retain `SAFE_FALLBACK_TO_G05`. |
| HIGH-V3-01 | **CLOSED** | Listed as closed in the remediation register. |
| HIGH-V3-02 | **CLOSED** | Listed as closed in the remediation register. |
| HIGH-V3-03 | **CLOSED** | Listed as closed in the remediation register. |

## Remaining findings

- **High — Registry completion counts are stale.** `EXPERIMENT_REGISTRY.csv` reports 113 attempted and 100 valid for D14/G05 and 28 other rows, while its blocker text says the full campaign completed. Update the counts or clearly label them as an earlier snapshot.
- **High — Handoff publishes obsolete §8.1 scores.** `HANDOFF.md` calls the old scores official, conflicting with the bounded, provisional results in the rubric and master report.
- **Medium — Operational ledger is stale.** `CROSS_AGENT_LEDGER.md` still describes the VM as having completed only 113/270 trials and awaiting a decision on continuation.

**Critical findings: 0. High findings remaining: 2.**

Scope was the requested Stage 6 documentation and state evidence; I did not re-audit source-code correctness or independently regenerate benchmark results.