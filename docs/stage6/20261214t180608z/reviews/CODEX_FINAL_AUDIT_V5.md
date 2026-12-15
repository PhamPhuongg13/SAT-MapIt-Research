## SAT-MapIt Stage 6 & Research V3 — Independent re-audit

**Score 89/100 against §8.4**  
**Verdict `CHANGES_REQUIRED`**  
**Pinned SHA** `24a4a27362e22d2550fc4ac26ab05955b492850d` — verified clean checkout.

| §8.4 category | Score | Basis |
|---|---:|---|
| Correctness & proof boundaries | 22/25 | The master report preserves the proof guard. The D14 and G05 dossier pseudocode needs correction to match it and the implementation. |
| Fair experiment & provenance | 18/20 | Bundled, native, fallback, and physical-partial evidence is scoped explicitly. Four sampled dossiers lack matched baseline deltas. |
| Reproducibility & raw evidence | 18/20 | All 2,227 listed checksums passed. The trial tables reconcile to 231 validated mappings and 39 OOMs across 270 V2 trials, plus 81/81 shared-cohort oracle passes. |
| Analysis & ranking honesty | 15/15 | §8.1 intervals remain provisional, novelty and combinability are unscored, and the R9 comparison is explicitly inconclusive. |
| Readable Vietnamese, diagrams & clear tables | 13/15 | The Vietnamese reports and tables are readable. Sampled dossier explanations still mix Vietnamese headings with English technical prose. |
| Artifact consistency | 3/5 | Operational state agrees across the five files. The register still has a pending MEDIUM-04 status, and the G05 labels obscure the actual control. |

### Finding status

| Finding | Status | Result |
|---|---|---|
| HIGH-01–05 | **CLOSED** | Prior closures retained. |
| MEDIUM-01 | **CLOSED** | I02 and I04 identify their measured Z3 fallbacks and separate native controls. |
| MEDIUM-02 | **OPEN** | The six dossiers have method-specific formulations, pseudocode, concrete examples, and scoped verdicts. The evidence and algorithm gaps below remain. |
| MEDIUM-03 | **CLOSED** | Prior closure retained. |
| MEDIUM-04 | **CLOSED on the requested checks** | The ledger has no stale “currently running” text. `START_HERE_VI.md`, `HANDOFF.md`, `GATE_STATUS.json`, `HEARTBEAT.json`, and `RUN_QUEUE.json` agree on `cgra TERMINATED`, V2 `270/270`, and V3 `51/51`. The queue has zero pending continuation. |
| MEDIUM-05 | **CLOSED** | The register says `CLOSED`. Both V3 reports cover seven Adaptive RecMII graph classes and retain the inconclusive R9 verdict. |
| HIGH-V3-01–03 | **CLOSED** | Prior closures retained. |
| V4 Low | **CLOSED** | All six sampled dossiers have removed wording that implies the V2 campaign is pending. |

### Remaining findings

- **Medium — MEDIUM-02.** D14 reports a traceable bundled S2 delta, but its pseudocode omits the retained pairwise clauses and its complexity claim overstates what occupancy sharing reduces. G05 reports both search-limited timings and correctly withholds a speedup claim. Its pseudocode omits the proven-infeasibility guard and full-map fallback, and the `g05_off` branch still uses G05 as the R9 control. A01, I02, I04, and L01 provide concrete oracle or fixture results and explicitly report that a matched delta is unavailable. The requested baseline comparison remains unfulfilled for those four. [D14 implementation](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v5/src/cgra_encoding_stage6.py:229), [R9 control branch](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v5/src/cgra_v3_research.py:504)
- **Low — Register bookkeeping.** MEDIUM-04 still reads `FIX_APPLIED_PENDING_FINAL_AUDIT`. Record its verified closure in the register. [Remediation register](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit-v5/docs/stage6/20261214t180608z/FINALIZATION_REMEDIATION_REGISTER.csv)

**Remaining totals** 0 Critical, 0 High, 1 Medium, 1 Low.

**`NOT_CHECKED`** Independent benchmark reruns, workbook recalculation, rendered PDF/DOCX parity, and a fresh source-level correctness audit beyond the sampled implementation checks.