# SAT-MapIt Stage 6 & Research V3 re-audit

**Score 92/100 against §8.4 · Verdict `APPROVED`**  
Verified clean checkout at `984f24055595da4e76e05d53ba37f4366457d5ea`. The score meets the 90-point threshold, with zero open Critical or High findings.

| §8.4 category | Score | Basis |
|---|---:|---|
| Correctness & proof boundaries | 24/25 | D14 and G05 pseudocode matches the audited source paths. Some design wording still overstates the implemented mechanisms. |
| Fair experiment & provenance | 18/20 | D14 identifies the bundled S2 comparison. G05 scopes the R9 result as inconclusive. Four dossiers still lack matched baseline comparisons. |
| Reproducibility & raw evidence | 18/20 | All 2,228 listed checksums passed. The tables reconcile to 231 validated mappings and 39 OOMs across 270 V2 trials, plus 81/81 shared-cohort oracle passes. |
| Analysis & ranking honesty | 15/15 | §8.1 rankings remain provisional, novelty and combinability remain unscored, and the R9 study claims no speedup. |
| Readable Vietnamese, diagrams & clear tables | 13/15 | Reports and tables are readable. Sampled dossiers mix Vietnamese headings with English explanations. |
| Artifact consistency | 4/5 | Operational records agree, and MEDIUM-04 is recorded as closed. Some dossier terminology still needs alignment with the source. |

### Finding status

| IDs | Status |
|---|---|
| HIGH-01–05 | **CLOSED** |
| MEDIUM-01, MEDIUM-03, MEDIUM-05 | **CLOSED** |
| MEDIUM-02 | **PARTIALLY CLOSED**. Both requested source checks pass. The V5 matched-baseline gap remains open. |
| MEDIUM-04 | **CLOSED**. The register records `CLOSED` and cites `reviews/CODEX_FINAL_AUDIT_V5.md`. |
| HIGH-V3-01–03 | **CLOSED** |

### Source checks

- **D14 passes.** Empty slots emit no preservation clause. Singleton slots retain the direct ternary clause. Multi-writer slots use `W + Q` preservation-related clauses in place of `Q × W`. C3 still emits timing/topology support or pairwise forbidden-placement clauses, so the preservation savings leave the quadratic worst case for pairwise C3 intact. [D14 dossier](docs/stage6/20261214t180608z/experiments/D14.md) · [Encoder](src/cgra_encoding_stage6.py#L229)
- **G05 passes.** Cut extraction requires `STATUS_PROVEN_INFEASIBLE` and `proven_infeasible is True`. The G05 extractor uses `build_blocking_clause` for the full-map fallback. `g05_on` selects the R9 wrapper, which delegates to G05, and `g05_off` calls G05 directly. Both runs reached `SEARCH_LIMIT_REACHED` after 244 RA calls and 244 cuts. [G05 dossier](docs/stage6/20261214t180608z/experiments/G05.md) · [V3 solver](src/cgra_v3_research.py#L257) · [G05 extractor](src/cgra_search_stage6.py#L303)

### Remaining findings

- **Medium — MEDIUM-02.** A01, I02, I04, and L01 provide oracle or fixture evidence and disclose that matched baseline comparisons are unavailable. Their standalone performance effect remains unmeasured.
- **Low — Dossier terminology.** D14’s design summary still says “Tseitin equivalences” although the occupancy encoding uses one-way writer-to-occupancy links. G05’s “certified RA core” label should say explicitly that the R9 wrapper delegates to G05 in this revision.

**Totals:** 0 Critical, 0 High, 1 Medium, 1 Low.  
**`NOT_CHECKED`** Independent benchmark reruns, workbook recalculation, rendered PDF/DOCX parity, and a fresh correctness audit outside the requested source paths.