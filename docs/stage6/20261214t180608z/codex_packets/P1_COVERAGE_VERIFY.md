# CODEX PACKET — P1 (TASK-CODEX-02)

- **Task ID:** `TASK-CODEX-02` (`P1`)
- **Assigned agent & model:** Codex CLI (`0.172.0`), default model, `model_reasoning_effort=medium`
- **Pinned input SHA:** `<post-coverage SHA>` (fill from `CROSS_AGENT_LEDGER.md` when `TASK-DEVIN-01` completes)
- **Worktree:** detached read-only worktree
- **Allowed write file (ONLY):** `docs/stage6/20261214t180608z/reviews/CODEX_P1.md`
- **Python venv:** `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python`

## Objective
Audit `COVERAGE_MATRIX.csv` and `COVERAGE_MATRIX_VI.md` against the actual codebase (`src/`, `tests/`, `docs/overnight/supervisor/`, `docs/stage6/20261214t180608z/raw/`, `EXPERIMENT_REGISTRY.csv`) for all 115 S/A codes (`40 S + 75 A`).

## Acceptance Criteria & Required Checks
- Verify deterministic script `scripts/build_coverage_matrix.py` reproduces `COVERAGE_MATRIX.csv` with 115 unique S/A IDs (`40 S + 75 A`).
- Spot-check and validate `implementation_level` classifications (`FULL_SPEC`, `PROTOTYPE`, `HELPER_ONLY`, `BASELINE_CONTROL`, `NONE`): confirm no ID is over-claimed as `FULL_SPEC` if it only wraps a helper or lacks a key spec obligation (e.g., `I02/I04` Z3 fallbacks, `L01–L03` `PHYSICAL_PARTIAL`).
- Confirm all gap cohorts (`R`, `H`, `P_PARTIAL`, `I/J`, `M`) are accurately identified.
- Write `docs/stage6/20261214t180608z/reviews/CODEX_P1.md` with JSON verdict (`decision`, `score`, `critical`, `high`, `findings`).

## Stop Condition
Single `codex exec` run; read-only on `src/`, `tests/`, `COVERAGE_MATRIX.csv`.
