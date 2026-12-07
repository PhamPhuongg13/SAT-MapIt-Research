# RA-13 — Mutation Testing and Test Suite Quality

## 1. Mutation Testing Protocol (`tests/register_allocation/run_mutations.py`)

Before running any mutant, `run_mutations.py` runs the unmodified `src/register_allocator_verified.py` baseline inside the same isolated temporary sandbox (`tempfile.TemporaryDirectory`) and verifies both `returncode == 0` (`49 passed`) and `__file__` resolution inside that temporary directory. Each of the 26 critical mutations (`M01`–`M26`) is then injected into the isolated copy (AST-checked before execution; collection, syntax, import, and path-mismatch errors classified as `INVALID`/`INFRA_ERROR`, never `KILLED`), preserving failed pytest node IDs and assertion evidence for every killed mutant.

---

## 2. Mutant Classification Results (`evidence/mutation_results.json`)

| # | Mutant | Status | Killed By (Primary Test Node) |
|---|---|---|---|
| 1 | `M01_drop_modulo_intermediate` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 2 | `M02_wrong_intermediate_range` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 3 | `M03_need_register_return_false` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 4 | `M04_drop_same_pe_check` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_coloring_and_assignment` |
| 5 | `M05_use_cycle_d_on_wrap` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 6 | `M06_merge_min_instead_of_max` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 7 | `M07_no_live_range_merge` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 8 | `M08_overlap_current_period_only` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_overlap_and_symmetry` |
| 9 | `M09_drop_prev_period_shift` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_overlap_and_symmetry` |
| 10 | `M10_drop_next_period_shift` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_overlap_and_symmetry` |
| 11 | `M11_non_strict_overlap_inequality` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 12 | `M12_drop_interference_edge` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 13 | `M13_add_false_interference_edge` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 14 | `M14_one_way_interference_edge` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 15 | `M15_allow_reg_equal_count` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 16 | `M16_ignore_neighbor_color` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 17 | `M17_drop_backtracking` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_coloring_and_assignment` |
| 18 | `M18_degree_plus_1_as_chromatic` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_coloring_and_assignment` |
| 19 | `M19_wrong_assigned_source_reg` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 20 | `M20_wrong_iteration_delay_sign` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_coloring_and_assignment` |
| 21 | `M21_drop_register_write_outreg` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_coloring_and_assignment` |
| 22 | `M22_always_assign_or_drop_ir_read` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 23 | `M23_shared_mutable_allocation_state` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 24 | `M24_return_success_with_uncolored_vertex` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_intermediate_and_merging` |
| 25 | `M25_general_single_dest_drop_ir_nonclobber` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_coloring_and_assignment` |
| 26 | `M26_conservative_reject_as_proven_infeasible` | `KILLED` | `test_mutation_targets.py::test_mutation_targets_coloring_and_assignment` |

- **Total Mutants:** 26
- **Killed:** **26 / 26 (100.0%)** (`baseline_unmodified = PASSED`, `imported_path_verified = True`)
- **Survived / Invalid / Infra Error / Timeout:** 0 / 0 / 0 / 0

---

## 3. Code & Two-Outcome Branch Coverage on `src/register_allocator_verified.py`

Measured via **Python 3.15 stdlib `sys.monitoring` (`LINE`, `BRANCH_LEFT`, `BRANCH_RIGHT`) + `dis.get_instructions`**, scoped strictly to code objects defined in `src/register_allocator_verified.py` (`coverage.py` is not installed in the offline sandbox environment; exact raw outcome lists stored in `evidence/mutation_results.json`):
- **Executable lines covered:** **382 / 396 (96.46%)** (`49 passed` during instrumented full `tests/register_allocation` run).
  - Uncovered lines (`[38, 39, 40, 41, 354, 372, 377, 495, 508, 516, 517, 518, 529, 568]`): dataclass attribute annotations executed prior to listener attachment (`38–41`), mid-search timeout callback/unwind (`354, 372, 516–518, 529`), internal unreachable postcondition guards (`377, 568`), and two minor WBR-general corner lines (`495, 508`).
- **True two-outcome bytecode branch coverage:** **353 / 400 branch outcomes covered (88.25%)** across `200` conditional bytecode instructions (`400` total `LEFT`/`RIGHT` outcomes):
  - **Partially covered branch instructions (1 outcome missing):** `35` (primarily defensive short-circuit compound conditions such as `if not _is_strict_int(x) or x <= 0:` when callers trigger the outer validator first, positive length guards in `is_overlap`, and `validate_edges:212` `not hw.ir_preserves_or` under `WBR`).
  - **Uncovered branch instructions (both outcomes missing):** `6` (lines `34` `@dataclass` `__annotate__`, `507` `w == u` in `_solve_general_single_destination`, `512` `with PySatSolver(...)` exception exit path, `525` `if timer is not None:`, `533–534` `STATUS_TIMEOUT` vs `STATUS_UNKNOWN` ternary inside `_solve_general_single_destination` mid-solve interrupt).
