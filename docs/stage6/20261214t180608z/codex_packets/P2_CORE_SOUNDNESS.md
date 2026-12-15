# CODEX PACKET — P2 (TASK-CODEX-03)

- **Task ID:** `TASK-CODEX-03` (`P2`)
- **Assigned agent & model:** Codex CLI (`0.172.0`), default model, `model_reasoning_effort=high`
- **Pinned input SHA:** `a2bdf30aafe14c2f522b1c9b6b69e47d59241429`
- **Worktree:** detached read-only worktree on `a2bdf30`
- **Allowed write file (ONLY):** `docs/stage6/20261214t180608z/reviews/CODEX_P2.md`
- **Python venv:** `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python`

## Objective
Deep mathematical soundness and completeness audit of the 4 highest-impact Stage 6 V2 algorithms running in production:
1. **`G05` localized RA conflict cuts** (`extract_ra_conflict_clause` & `solve_fixed_ii_lazy_ra_cuts` in `src/cgra_search_stage6.py`): prove/fuzz that blocking only IR producers + same-PE consumers + intervening writers on failing PE `pe*` never excludes any `R`-colorable mapping, and `STATUS_UNKNOWN`/`STATUS_TIMEOUT` never emit cuts.
2. **`D14 + D21` factorized `occ[pe, cycle]` preservation encoding** (`iter_factorized_c3_clauses` in `src/cgra_encoding_stage6.py`): verify primary-variable equisatisfiability when `occ[pe, cycle]` only has forward implication `writer -> occ` and appears only negatively in preservation clauses `[-src, -dst, -occ]`, including multi-writer wraparound and `II=1`.
3. **`K01` streaming CNF** (`stream_solve_fixed_ii` in `src/cgra_encoding_stage6.py` + `stage6_v2_adapter.py`): verify exact logical equivalence vs materialized CNF.
4. **`D17 / I08` lazy preservation CEGAR** (`solve_lazy_c3_cegar` in `src/cgra_encoding_stage6.py`): verify termination and exact UNSAT/SAT equivalence.

## Acceptance Criteria & Required Checks
- Run `.venv/bin/python -m pytest tests/minimum_ii/test_stage6_s2_encoding.py tests/minimum_ii/test_stage6_s3_search_ra.py -q`.
- Write and run targeted formal/fuzz checks on multi-component high-pressure RA instances (`R=0,1,2`), wraparound `occ[pe, cycle]`, and CEGAR cut convergence.
- Write `docs/stage6/20261214t180608z/reviews/CODEX_P2.md` with explicit proof audit and JSON verdict (`decision`, `score`, `critical`, `high`, `findings`).

## Stop Condition
Single `codex exec` run; read-only on repo files other than `CODEX_P2.md`.
