# SAT-MapIt Morning Report (`2026-12-14`)

**Window:** `2026-12-14 09:00:29–13:30:29 ICT` (`02:00:29Z–06:30:29Z`).
All engineering gates (`G0`, `G2`, `G3`, `G3 Full-RA`, `G4`, `G5`), production controlled evaluations (`G6`), and 19-sheet workbook exports (`G7`) completed cleanly inside the authorized window without touching `src/`, `tests/` (`120fe154`), `main`, or the read-only reference Google Sheet.

## Key Takeaways

1. **Controlled Full-RA Evaluation (`Original 4c2b0945` vs `Research Stage 4 120fe154`, `R in {4, 10}`):**
   - Research **beats Original (`II=3` vs `II=4`, `-25.0%`)** on `bit-count1` at both `R=4` and `R=10` (3/3 matched reps each, `VALID_PRE_RA_WITNESS`).
   - Research **ties Original (`II=3`)** on `reverse-bits1` and `sha-transform1` at both `R=4` and `R=10` (3/3 matched reps each).
   - `Original` maps `stringsearch1` (`II=2`), `gsm1` (`II=4`), and `sha11` (`II=8`) cleanly in `3.3–9.6s`; `Research Stage 4 solve_minimum_ii` hits cgroup `OOM` (8 GiB) on `stringsearch1` (`70.9–71.5s`, caused by `LEGACY_DOMAIN_PLACEMENTS = 20_000` fallback in `src/cgra_min_ii_verified.py:145`) and `sha11` (`76.5–76.6s`), while `gsm1` full-RA remains `NOT_RUN`.
2. **Controlled Pre-RA Evaluation (`Lite 65f042e4` vs `Research Stage 4 120fe154`):**
   - Research **ties Lite** on all 5 dual-validated rows: `bit-count1` (`II=3`, 10/10), `reverse-bits1` (`II=3`, 10/10), `stringsearch1` (`II=2`, 10/10), `sha-transform1` (`II=3`, 10/11), `gsm1` (`II=4`, 6/6, `896.543s` median due to `6,016,634` Python clauses), and hits `OOM` (`76.857s`) on `sha11` (`off_H=88`).
3. **Full Details & Raw Artifacts:** See [`FINAL_4H30_REPORT.md`](FINAL_4H30_REPORT.md), [`BOTTLENECK_AND_OOM_ANALYSIS.md`](BOTTLENECK_AND_OOM_ANALYSIS.md), [`GITHUB_EVIDENCE_INDEX.md`](GITHUB_EVIDENCE_INDEX.md), and [`results/SAT_MapIt_Benchmark_Results.xlsx`](results/SAT_MapIt_Benchmark_Results.xlsx).
