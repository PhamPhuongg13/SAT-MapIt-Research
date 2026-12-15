# CODEX PACKET — P0 (TASK-CODEX-01)

- **Task ID:** `TASK-CODEX-01` (`P0`)
- **Assigned agent & model:** Codex CLI (`0.172.0`), default model, `model_reasoning_effort=high`
- **Pinned input SHA:** `a2bdf30aafe14c2f522b1c9b6b69e47d59241429`
- **Worktree:** detached read-only worktree on `a2bdf30`
- **Allowed write file (ONLY):** `docs/stage6/20261214t180608z/reviews/CODEX_P0.md` (do NOT modify `src/`, `tests/`, or `docs/overnight/supervisor/`)
- **Python venv:** `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python`

## Objective
Independently re-audit all **55 `REVIEW_REQUIRED` `[A]` IDs** (`A01,A04,A06,A07,A09,B01,B03,B06,B07,B08,C05,C08,C09,C11,G02,G03,G06,G07,G11,G12,G13,G14,H01,H02,H03,H05,H07,H08,H09,H10,I01,I02,I03,I04,I05,I07,I09,I10,J01,J02,J03,K04,K05,K06,K09,L04,L05,L06,L07,M02,M03,M04,M05,M09,M10`), focusing on the fixes for the 4 findings from `AGY_S1_S4_A_APPROVAL_REVIEW.md` in `src/cgra_a_wave1_stage6.py`, `src/cgra_a_wave3_stage6.py`, `src/cgra_a_wave4_stage6.py`, and hunt for any remaining soundness/completeness counterexamples.

## Relevant Prior Findings & Reproducers (from `AGY_S1_S4_A_APPROVAL_REVIEW.md`)
1. **`[AW-H01]` (`src/cgra_a_wave1_stage6.py`, `A06` `decompose_dfg_exact`):**
   - Previously compared folded `sep_cyc` against absolute `used_slots` (`t % II`), causing false `UNSAT` when `horizon % II != 0` on 2-component separator graph (`nodes=(0..11)`, `H=5, II=3`). Verify `inverse_fold(sep_cyc, sep_it, II, horizon) % II` fix and fuzz additional `H % II != 0` separator graphs.
2. **`[AW-H02]` (`src/cgra_a_wave3_stage6.py` `H03/H07/H08`, `src/cgra_a_wave4_stage6.py` `M05`):**
   - Previously emitted false `PROVEN_INFEASIBLE` due to: (a) greedy non-backtracking `find_multihop_spacetime_routes` inside CEGAR loop (10-node 6-PE `II=2, max_hops=2` reproducer), and (b) clamped horizon `len(nodes) * max_hops * II + 2 * II` when `d > max_hops` (`d=6, II=2, max_hops=2` reproducer). Verify backtracking router, budget-exhaustion returning `STATUS_UNKNOWN` (never `PROVEN_INFEASIBLE`), and unclamped difference-constraint horizon.
3. **`[AW-M01]` (`src/cgra_a_wave4_stage6.py`, `I02`/`I04`):**
   - Previously mislabeled `backend` as `"SCIPY_MILP"` / `"ORTOOLS_CPSAT"` if `_has_package` returned `True` while running `z3.Solver()`. Verify unconditional `"Z3_MILP_FALLBACK"` / `"Z3_PB_CP_FALLBACK"` labeling.
4. **`[AW-L01]` (`src/cgra_a_wave4_stage6.py`, `L05` `solve_multicycle_ops`):**
   - Previously skipped `step = du - 1` on cross-PE `ROUT` check when `pipelined=True`, allowing simultaneous completion `ROUT` conflicts.
5. **`[REV-01]` (`src/cgra_a_wave4_stage6.py` lines 1451–1835, `M02/M03/M04/M09/M10`):**
   - Previously `_solve_min_makespan_core` blocked mappings whenever `register_allocation` failed to return `PROVEN_FEASIBLE` (including `STATUS_UNKNOWN`/`STATUS_TIMEOUT`), `minimize_registers_fixed_ii` skipped non-feasible `R`, and `M09`/`M10` skipped unresolved `(II, R)` before claiming exact optimality / Pareto frontier. Verify the `REV-01` fix (`test_REV01_unknown_ra_never_claimed_optimal_or_infeasible` in `tests/minimum_ii/test_stage6_a_wave34.py`) propagates `STATUS_UNKNOWN` properly.

## Acceptance Criteria & Required Tests
- Run `.venv/bin/python -m pytest tests/minimum_ii/test_stage6_a_wave12.py tests/minimum_ii/test_stage6_a_wave34.py -q`.
- Run independent adversarial counterexample checks (in `/tmp` scratch or `python -c`) on all 4 prior reproducers plus fresh randomized tests on `A06`, `H03/H07/H08/M05`, `L04–L07`, `M02–M10`, `I01–I10`, `G02–G14`.
- Write `docs/stage6/20261214t180608z/reviews/CODEX_P0.md` ending with a machine-readable JSON verdict block: `{"task_id": "TASK-CODEX-01", "pinned_sha": "a2bdf30...", "decision": "APPROVED"|"CHANGES_REQUIRED", "score": <0-100>, "critical": <int>, "high": <int>, "medium": <int>, "low": <int>, "findings": [...]}`.

## Stop Condition
Single `codex exec` run; report findings honestly and stop. Do not touch VM `cgra`.
