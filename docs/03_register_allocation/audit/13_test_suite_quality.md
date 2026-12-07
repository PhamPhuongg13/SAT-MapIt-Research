# RA-13 — Mutation Testing and Test Suite Quality

## 1. Mutation Testing Protocol (`tests/register_allocation/run_mutations.py`)

Each of the 24 mandatory mutations from Section 18 was injected into an isolated temporary copy of `src/register_allocator_verified.py` (never modifying repository source) and executed against the `tests/register_allocation/` core & mutation-target test suite.

---

## 2. Mutant Classification Results (`evidence/mutation_results.json`)

| # | Mutant | Status |
|---|---|---|
| 1 | `M01_drop_modulo_intermediate` | `KILLED` |
| 2 | `M02_wrong_intermediate_range` | `KILLED` |
| 3 | `M03_need_register_return_false` | `KILLED` |
| 4 | `M04_drop_same_pe_check` | `KILLED` |
| 5 | `M05_use_cycle_d_on_wrap` | `KILLED` |
| 6 | `M06_merge_min_instead_of_max` | `KILLED` |
| 7 | `M07_no_live_range_merge` | `KILLED` |
| 8 | `M08_overlap_current_period_only` | `KILLED` |
| 9 | `M09_drop_prev_period_shift` | `KILLED` |
| 10 | `M10_drop_next_period_shift` | `KILLED` |
| 11 | `M11_non_strict_overlap_inequality` | `KILLED` |
| 12 | `M12_drop_interference_edge` | `KILLED` |
| 13 | `M13_add_false_interference_edge` | `KILLED` |
| 14 | `M14_one_way_interference_edge` | `KILLED` |
| 15 | `M15_allow_reg_equal_count` | `KILLED` |
| 16 | `M16_ignore_neighbor_color` | `KILLED` |
| 17 | `M17_drop_backtracking` | `KILLED` |
| 18 | `M18_degree_plus_1_as_chromatic` | `KILLED` |
| 19 | `M19_wrong_assigned_source_reg` | `KILLED` |
| 20 | `M20_wrong_iteration_delay_sign` | `KILLED` |
| 21 | `M21_drop_register_write_outreg` | `KILLED` |
| 22 | `M22_always_assign_or_drop_ir_read` | `KILLED` |
| 23 | `M23_shared_mutable_allocation_state` | `KILLED` |
| 24 | `M24_return_success_with_uncolored_vertex` | `KILLED` |

- **Total Mutants:** 24
- **Killed:** **24 / 24 (100.0%)**
- **Survived / Invalid / Timeout:** 0 / 0 / 0

---

## 3. Code & Branch Coverage on `src/register_allocator_verified.py`

Measured via Python `trace.Trace` + AST analysis (`evidence/mutation_results.json`):
- **Executable lines covered:** **270 / 273 (98.9%)**
  *(The 3 uncovered lines `[332, 350, 355]` are: `332` `nonlocal timed_out`, `350` early-unwind `return False` inside backtracking when timeout triggers mid-search, and `355` unreachable internal postcondition guard `raise AssertionError("Internal error: produced invalid coloring")`.)*
- **Branch-header lines (`if`/`for`/`while`) executed:** **96 / 96 (100.0%)** *(Note: `trace.Trace` measures execution of each branch-header statement, not independent two-outcome branch coverage; specifically, line `349`'s `if timed_out:` true outcome `350` is not triggered because the timeout test triggers before recursion via negative deadline.)*
