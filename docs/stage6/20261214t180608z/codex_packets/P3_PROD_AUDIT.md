# CODEX PACKET — P3 (TASK-CODEX-04)

- **Task ID:** `TASK-CODEX-04` (`P3`)
- **Assigned agent & model:** Codex CLI (`0.172.0`), default model, `model_reasoning_effort=high`
- **Pinned input SHA:** `<post-V2-harvest SHA>` (fill after `TASK-AGY-01` harvests V2 270 trials)
- **Worktree:** detached read-only worktree
- **Allowed write file (ONLY):** `docs/stage6/20261214t180608z/reviews/CODEX_P3.md`
- **Python venv:** `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python`

## Objective
Final scientific audit of harvested Linux production results (`raw/screen-r1/`, `raw/v2-confirm/`), cohort batch results, `V2_RESULTS_VI.md`, optimality/II claims, ranking formulas (§8.1), and VM shutdown verification (`VM_SHUTDOWN_REPORT.md`).

## Acceptance Criteria & Required Checks
- Verify raw manifest/SHA/validator parity across all harvested production trials (confirm no unvalidated `MAPPED` trial enters comparable denominators, no `TIMEOUT`/`OOM` dropped from denominators, and no cross-contract speedup claim).
- Audit every claimed min-II optimality proof (`validated_ii` vs `RecMII`/`ResMII` and lower-II UNSAT proof boundary).
- Check `MASTER_REPORT_VI.md` / `EXPERIMENT_RANKING.md` / `EXPERIMENT_WORKBOOK.xlsx` consistency against raw CSVs/JSONs using rubric §8.4 (target >= 90/100, 0 unresolved high/critical).
- Write `docs/stage6/20261214t180608z/reviews/CODEX_P3.md` with JSON verdict (`decision`, `score`, `critical`, `high`, `findings`).

## Stop Condition
Single `codex exec` run; read-only on repo files other than `CODEX_P3.md`.
