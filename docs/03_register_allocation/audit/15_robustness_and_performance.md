# RA-15 — Robustness and Performance Characterization

## 1. Environment & Versions

- **Host:** `Darwin` arm64 (`Apple M1`), macOS kernel `23.6.0`
- **Python:** `3.15.2` (`.venv`)
- **Packages:** `z3-solver == 5.4.1`, `python-sat == 1.9.dev25`, `pytest == 9.2.0`

---

## 2. Measured Performance (`evidence/performance_characterization.json`)

| Case | Nodes | Edges | II | R | Status | Verified RA Time (ms) |
|---|---|---|---|---|---|---|
| `sparse_10` | 10 | 8 | 12 | 4 | `SAT` | `0.063` |
| `dense_10` | 10 | 25 | 12 | 4 | `INFEASIBLE` | `0.064` |
| `sparse_20` | 20 | 35 | 22 | 4 | `INFEASIBLE` | `0.132` |
| `dense_20` | 20 | 92 | 22 | 4 | `INFEASIBLE` | `0.205` |
| `large_40_1pe` | 40 | 139 | 42 | 6 | `INFEASIBLE` | `0.595` |
| `multi_pe_3x3_36` | 36 | 17 | 6 | 4 | `SAT` | `0.077` |
| `hard_unsat_k8_r7` (coloring) | 8 ($K_8$) | 28 | — | 7 | `UNSAT` | `0.023` |

---

## 3. Timeout & Robustness Semantics

- `color_interference_graph(..., timeout_seconds=...)` and `register_allocation(..., timeout_seconds=...)` enforce monotonic deadline checks inside backtracking.
- Expiration returns `{"status": "TIMEOUT", "success": None, "failure_reason": "COLORING_TIMEOUT"}` — **never** misclassifying timeout as `INFEASIBLE` / `False` (`test_graph_coloring.py`, `test_input_contract.py`).
- No `sys.exit()` / `exit(0)` calls exist anywhere in `src/register_allocator_verified.py`.
- No global or class-level mutable state is retained across calls.
