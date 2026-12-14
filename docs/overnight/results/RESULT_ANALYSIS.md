# Result Analysis for the Controlled Comparative Evaluation (`2026-12-14`)

Workbook data and CSV/JSONL exports were generated at final closeout (`docs/overnight/results/SHA256SUMS`) and verified with `audit_workbook.py` (`AUDIT_PASS`: **19 sheets**, **44 published DATE rows**, **44 DATE blockers**, **215 raw trial rows**, **145 executed trials**, **139 `VALID_PRE_RA_WITNESS` validations**, **6 preserved OOM kills**, **70 `NOT_RUN`**, **12 eligible matched II comparison groups** [11 production + 1 pilot]).

## Cohort Separation & Comparison Rules

1. **`PUBLISHED_DATE_2023` (`02_Published_DATE_2023`):** All 44 published DATE 2023 rows remain isolated and untouched; all 44 remain `BLOCKED` for exact historical reproduction (`14_Blockers`).
2. **`INDEPENDENT_EVALUATION (pilot)`:** Stage 2 `solve_fixed_ii` (`q-b3c14e05`, `OOM` at `78.757s`) and Stage 4 `offset_time_domains` (`q-00b6aa3e`, `II=2` in `1.218s` vs Lite `II=2` in `3.219s`) on `stringsearch1`.
3. **`INDEPENDENT_EVALUATION (production)` Pre-RA (`lite-research-stage4-pre-ra-v2`, Codex 96/100 `APPROVED`):** `SAT-MapIt-Lite` (`65f042e4`) vs `Research Stage 4` (`120fe154`) across 6 public DFGs (`bit-count1`, `reverse-bits1`, `stringsearch1`, `sha-transform1`, `gsm1`, `sha11`; `isqrt321` excluded for `dup=1`). Research tied Lite on all 5 dual-validated rows (`II=3, 3, 2, 3, 4`) and hit an 8 GiB cgroup `OOM` on `sha11` (`76.857s`, `off_H=88`).
4. **`INDEPENDENT_EVALUATION (production, full-RA)` (`original-research-stage4-ra-v1`, Codex 100/100 `APPROVED`):** `SAT-MapIt Original` (`4c2b0945`) vs `Research Stage 4` (`120fe154`, `solve_minimum_ii` under `M_abstract`) at `R in {4, 10}`. Research **beat Original by 1 cycle (`II=3` vs `II=4`, `-25.0%`)** on `bit-count1` at both `R=4` and `R=10`, **tied Original (`II=3`)** on `reverse-bits1` and `sha-transform1` at both `R=4` and `R=10`, hit `OOM` (`70.937s`/`71.499s`, source-inferred `LEGACY_DOMAIN_PLACEMENTS = 20_000` fallback in `src/cgra_min_ii_verified.py:145`) on `stringsearch1`, and hit `OOM` (`76.501s`/`76.586s`) on `sha11`; `gsm1` Research full-RA remained `NOT_RUN`.
5. **Runtime comparability (`runtime_comparable = false`):** All rows in `06_Comparison_Runtime` (`comparison_runtime.csv`) preserve `eligible=False` and blank `author_div_research_speedup`, reporting raw median/IQR wall times and peak RSS (`memory.peak`) honestly.

## Regeneration & Audit

```bash
./docs/overnight/results/generate_results.sh . docs/overnight/results "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
python3 docs/overnight/results/audit_workbook.py docs/overnight/results
```
