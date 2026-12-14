# Quantitative Bottleneck & OOM Analysis (`SAT-MapIt-Research` Stage 2 & Stage 4)

All measurements below were observed directly on VM `cgra` (8 GiB cgroup v2 `memory.max`, `memory.swap.max=0`, `cpu_id=0`) or deterministically computed from `src/cgra_fixed_ii_verified.py`, `src/minimum_ii_domain.py`, and `src/cgra_min_ii_verified.py` at accepted Stage 4 commit `120fe154d80eab7caf987bde697bdff957aae1ff` (source unmodified).

---

## 1. Exact Scaling Table Across the 6 Official Public DFGs

| Benchmark | N / E | ResMII | RecMII | MII | Stage 2 `leg_H(MII)` | Stage 4 `off_H(MII)` | Stage 4 `sum_dom(MII)` | Stage 4 `pvars(MII)` | Stage 4 `clauses(MII)` | Observed VM Outcome (8 GiB Cap) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `bit-count1` | 6 / 7 | 1 | 3 | 3 | 21 | 9 | 28 | 448 | 67,477 | **MAPPED II=3** (10/10) |
| `reverse-bits1` | 9 / 10 | 1 | 3 | 3 | 31 | 12 | 55 | 880 | 255,471 | **MAPPED II=3** (10/10) |
| `stringsearch1` | 15 / 17 | 1 | 2 | 2 | 58 | 16 | 107 | 1,712 | 580,212 | **Stage 2: OOM (78.76s, 8 GiB)** · **Stage 4: MAPPED II=2 (1.22s, 143 MiB)** |
| `sha-transform1` | 25 / 29 | 2 | 2 | 2 | 98 | 14 | 113 | 1,808 | 529,410 | **MAPPED II=3** (`II=2` UNSAT; 10/10, 10.88s, 743 MiB) |
| `gsm1` | 14 / 20 | 1 | 3 | 3 | 81 | 18 | 134 | 2,144 | 1,961,450 | **MAPPED II=4** (`II=3` UNSAT -> `II=4` SAT: 6,016,634 clauses, **898.36s, 1.50 GiB**) |
| `sha11` | 25 / 33 | 2 | 8 | 8 | 384 | 88 | 1,131 | 18,096 | **>8 GiB OOM** | **Stage 4: OOM at `II=8` (76.86s, 8 GiB cgroup kill)** |

---

## 2. Root Causes

### A. Stage 2 `OOM` on `stringsearch1` (`78.76s`, `8 GiB`)
- `src/cgra_fixed_ii_verified.py:sufficient_horizon` sets `horizon = 2 * sum(tree_bounds) + II`. Even for `stringsearch1` (15 nodes), at `II=1` `leg_H=29` and at `II=2` `leg_H=58`.
- `encode_C3` (`src/cgra_corrected.py`) enumerates all cross-PE neighbor pairs across every `(t_u, t_v)` pair in `[0, H) × [0, H)`, creating $O(|E| \cdot |\text{PEs}| \cdot 4 \cdot H^2 \cdot \overline{\text{delay}})$ Python clause-list objects.
- Stage 4's `offset_time_domains` (`src/minimum_ii_domain.py`) reduces `H` from `58` to `16` and per-node domain widths from `58` to `~7.1` slots/node (`1,712` placement vars, `580,212` clauses, `143 MiB` peak, `1.22s`).
- **Important threshold note in `cgra_min_ii_verified.py:23,145`:** `solve_fixed_ii_with_ra` only switches from `build_fixed_ii_problem` to `offset_time_domains` when `legacy_horizon * len(nodes) * len(connections) > LEGACY_DOMAIN_PLACEMENTS (20_000)`. For `stringsearch1` at `II=2`, `58 * 15 * 16 = 13,920 <= 20,000`, so `solve_fixed_ii_with_ra` ALSO falls into Stage 2 `build_fixed_ii_problem` (and OOMs at 8 GiB) unless `offset_time_domains` is used unconditionally or `LEGACY_DOMAIN_PLACEMENTS` is lowered in a future versioned variant!

### B. `gsm1` `898.36s` Runtime Bottleneck (`1.50 GiB`, `6.02M` clauses)
- Even though `gsm1` only has 14 nodes (`N=14 < 15` in `stringsearch1`), its `RecMII = 3` (`II=3`) and dense 20 edges widen `offset_time_domains` (`sum_dom = 134` at `II=3`, `sum_dom = 194` at `II=4`).
- `II=3` generates **1,961,450** clauses and requires a full **UNSAT proof** across `M_abstract` (`sat_calls=2, unsat_calls=1`), followed by constructing **6,016,634** Python integer-list clause objects at `II=4` (`pvars=3,104`).
- In pure Python, building and passing 6.02M clause lists into `pysat.Solver(bootstrap_with=...)` dominates memory (`1.50 GiB`) and wall time (`898s`), whereas Z3/KMS in `SAT-MapIt-Lite` uses compact bit/modulo constraints with an ASAP/ALAP mobility window and reaches `II=4` in `4.37s` (`54.1 MiB`).

### C. `sha11` `OOM` at `II=8` (`76.86s`, `8 GiB` cgroup kill)
- `sha11` (`N=25, E=33`) has an 8-cycle with distance 1, forcing `RecMII = 8` (`MII = 8`).
- At `II=8`, `offset_time_domains` spans `off_H = 88` cycles with `sum_dom = 1,131` (~45.2 candidate time slots per node!) because a single BFS spanning-tree offset propagation adds `II - 1 = 7` slack per edge along longest undirected tree paths (accumulating `~45` cycles of slack instead of tightening via ASAP/ALAP or all-pairs shortest-path / SCC bounds!).
- With `18,096` placement variables and `~45 × 45` `(t_u, t_v)` pairs per edge across 33 edges, `encode_C3` attempts to materialize **tens of millions of Python list-of-int clauses**, exhausting 8 GiB RAM (`memory.events.oom_kill = 1`) in `76.86s` before `Solver.solve()` even finishes!

---

## 3. Separately Versioned Future Optimization Hypotheses (Accepted Stage 4 Untouched)

Per owner policy, `120fe154` Stage 4 `src/` was NOT modified. Future isolated, separately-reviewed research variants (`v2`) can address these bottlenecks directly without relaxing exactness:
1. **Unconditional `offset_time_domains` + tight ASAP/ALAP / Floyd-Warshall cycle bounds:** Replacing BFS spanning-tree slack (`II - 1` per edge) with exact all-pairs shortest-path / recurrence-tightened intervals $[L_v, U_v]$ shrinks `sum_dom` on high-II graphs like `sha11` (`II=8`) dramatically while preserving existence-completeness.
2. **Direct auxiliary-variable or Tseitin/ladder encoding for `C3` preservation:** Instead of explicitly enumerating all $O(H_u \cdot H_v \cdot \text{delay})$ triples in Python clauses, encode per-cycle PE-liveness / output-preservation state variables (`busy(pe, c)` / `occupied(pe, c)`), reducing `C3` clause complexity from $O(|E| \cdot |\text{PEs}| \cdot H^3)$ to $O(|E| \cdot |\text{PEs}| \cdot H + |\text{PEs}| \cdot II)$ and eliminating multi-million-clause Python memory blowups!
3. **Incremental / streaming `add_clause` without holding a 6M-element Python `list[list[int]]` in RAM**, plus fixing `LEGACY_DOMAIN_PLACEMENTS` (`20,000` -> `0`) so `solve_minimum_ii` never falls back to Stage 2's `sufficient_horizon` on graphs like `stringsearch1` and `gsm1`.
