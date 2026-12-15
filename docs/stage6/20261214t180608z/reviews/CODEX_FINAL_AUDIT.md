## Independent audit — pinned SHA `1ce3f14ef12c97fe75e286e6233ed425be6f40e4`

**Score: 76/100**  
**Verdict: CHANGES_REQUIRED**

### §8.4 score

| Category | Score |
|---|---:|
| Correctness and proof boundaries | 22/25 |
| Fair experiment and provenance | 17/20 |
| Reproducibility and raw evidence | 18/20 |
| Analysis and ranking honesty | 5/15 |
| Vietnamese, tables, and readability | 13/15 |
| Artifact consistency | 1/5 |
| **Total** | **76/100** |

### Coverage and claims checked

- **Coverage:** 115/115 directions appear in the matrix. The raw V2 table contains 270 planned trials: 231 `MAPPED`, 39 `OOM`, zero `NOT_RUN`; 231 mapped trials have validator results. The shared cohort has 81/81 `PASS` with oracle true. `I02` and `I04` are honestly identified as Z3 fallbacks, with separate native SciPy and OR-Tools fixture controls. `L01–L03` are labeled `PHYSICAL_PARTIAL`, with the 7/7 mutation checks scoped to physical validation.
- **Runtime attribution:** The `v2_all` entry in the runtime manifest explicitly lists `K10`, `F08`, `J12`, `E02`, and `K02` as not invoked. The final candidate decision repeats that limitation.
- **§8.1 ranking:** `EXPERIMENT_RANKING.md` and `ranking_official_8_1.csv` use the specified weights, bounded signed effects, and provisional intervals with Novelty and Combinability blank. However, the master report still publishes incompatible scores as §8.1 results.
- **V3 evidence:** Raw comparisons support the reported R8 results and the R10 negative result: adaptive is about 3.9× slower than eager on `sha11` and times out at 90 seconds on `scale_24`, where eager takes 16.369 seconds. R7 has targeted feasibility and overhead results. Adaptive RecMII records show matching values on seven small fixtures, supporting a limited equivalence check. R9’s targeted comparison is inconclusive: both `g05_on` and `g05_off` hit `SEARCH_LIMIT_REACHED` with 244 RA calls and 244 reported cuts, so it does not establish a benefit.
- **Literature dates:** The citations identify SAT-MapIt at DATE 2023 and its JETC article in 2024; MonoMap is DATE 2025. These dates and publication details agree with the [DATE 2023 proceedings](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf), [JETC article record](https://search.usi.ch/en/publications/67638), and [MonoMap conference citation](https://github.com/CristianTirelli/MonoMap).

### Remediation register status

| Finding | Status |
|---|---|
| HIGH-01 | **OPEN** — coverage/raw totals are complete, but D14 and G05 sample reports still say only 113/270 ran and 158 remain. |
| HIGH-02 | **OPEN** — `MASTER_REPORT_VI.md` still claims 97.6/95.2/94.7/87.1 scores as §8.1 rankings, conflicting with the provisional official table. |
| HIGH-03 | **CLOSED** — runtime manifest and candidate decision clearly exclude the five features from `v2_all`. |
| HIGH-04 | **CLOSED** — this independent final audit has been performed; its verdict is changes required. |
| HIGH-05 | **CLOSED** — the shutdown report documents the external stop command and supporting timeline. |
| MEDIUM-01 | **OPEN** — `EXPERIMENT_RANKING.md` misassigns fallback/backend labels for I02–I04. |
| MEDIUM-02 | **OPEN** — sampled experiment reports retain stale blocker text and do not reflect the completed campaign consistently. |
| MEDIUM-03 | **CLOSED** — the novelty matrix now uses qualified categories and the cited literature dates are accurate. |
| MEDIUM-04 | **NOT_CHECKED** — the listed state files were outside the requested deliverables. |
| MEDIUM-05 | **OPEN** — R9 evidence is inconclusive; the V3 claims should bound its result accordingly. |

### Remaining findings

- **High — Ranking contradiction:** Replace the obsolete §8.1 scores and ranking claim in [MASTER_REPORT_VI.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit/docs/stage6/20261214t180608z/MASTER_REPORT_VI.md) with the official provisional results.
- **High — Completion contradiction:** Update stale 113/270 blocker text in [D14.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit/docs/stage6/20261214t180608z/experiments/D14.md) and [G05.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit/docs/stage6/20261214t180608z/experiments/G05.md).
- **Medium — Backend labels:** Correct the I02–I04 fallback and native-control description in [EXPERIMENT_RANKING.md](/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/codex-final-audit/docs/stage6/20261214t180608z/EXPERIMENT_RANKING.md).
- **Medium — R9 conclusion:** Describe the targeted R9 result as inconclusive or add evidence that distinguishes `g05_on` from `g05_off`.

**Critical findings: 0. High findings remaining: 2.** Under §8.4, either unresolved High finding blocks approval.