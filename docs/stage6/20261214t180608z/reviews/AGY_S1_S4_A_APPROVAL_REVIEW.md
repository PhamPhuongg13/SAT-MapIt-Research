# Stage 6 Independent Verification & Approval Audit — S1–S4 Fixes & A-Wave 1–4 (`agy-s1-s4-a-approval-20261215`)

- **Reviewer:** `agy-independent-reviewer-pro`
- **Target Worktree:** `/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6`
- **Pinned HEAD SHA:** `46cbc68c1376cad7a338d4185563740403164c7a` (branch `agy/stage6-20261215`)
- **Scope:**
  1. Re-verification of all 7 prior findings (`H01`, `M01`, `M02`, `M03`, `L01`, `L02`, `L03`) from `AGY_S1_S4_REVIEW.md` across `src/cgra_domain_stage6.py`, `src/cgra_encoding_stage6.py`, `src/cgra_search_stage6.py`, and `src/cgra_physical_stage6.py`.
  2. Full Stage 6 test suite verification (`tests/minimum_ii/test_stage6_*.py`).
  3. Exactness, scope/proof honesty (`A0/A1/R/H/Q/P_PARTIAL`, optional dependency fallback labels), and independent adversarial oracle audit of `src/cgra_a_wave1_stage6.py`, `src/cgra_a_wave2_stage6.py`, `src/cgra_a_wave3_stage6.py`, and `src/cgra_a_wave4_stage6.py` (including `A06`, `A09`, `D03/D04/D05`, `G03`, `I01`, `I07`, `I10`, `M10`).
- **Verdict:** **`CHANGES_REQUIRED`**
- **Score:** **78 / 100** (`critical: 0`, `high: 2`, `medium: 1`, `low: 1`)

---

## 1. Audited Artifacts & Pinned Digests (`HEAD = 46cbc68c1376cad7a338d4185563740403164c7a`)

Clean worktree confirmed at `46cbc68c1376cad7a338d4185563740403164c7a` before review write:

| Module | Scope / Role | SHA-256 Digest |
|---|---|---|
| `src/cgra_domain_stage6.py` | S1 domains, symmetry, bounds (`A0`) | `6bc483904fb6200a834d3bf8a648b9b71c960327b721a04603ec203657a392fa` |
| `src/cgra_encoding_stage6.py` | S2 C3 factorization, streaming (`A0`) | `a370dc4ee49807f165024e9b1a4bf919cca057c91a775ce26863b4f0a891180a` |
| `src/cgra_search_stage6.py` | S3 CDCL/lazy RA cuts/incumbent (`A0/A1/Q`) | `09b93587497c8ce27d9a7cd6579001e76be3e2326e40141214e2e4115d298065` |
| `src/cgra_physical_stage6.py` | S4 physical ISA, branch, RF (`PHYSICAL_PARTIAL`) | `9880b47986d59da93d62c1fcff6162b2d67de19db8775c72125beaa483b77c41` |
| `src/cgra_a_wave1_stage6.py` | Wave 1 (18 IDs: `A*, B*, C*, K*`) | `c8916471fca9bcf454bd85477f1612d934ea27af9113b7d27e8dd9186a8bb2fb` |
| `src/cgra_a_wave2_stage6.py` | Wave 2 (20 IDs: `D*, E*, F*`) | `73640bffaa214cc497224ef1c0106dcdeae3f04a17b3f8fb07614eb0b6e2bc65` |
| `src/cgra_a_wave3_stage6.py` | Wave 3 (16 IDs: `G02–G14, H01–H10`) | `1f2ca062845f0083389101ea53151467509b13da9185c259b85bf189a9586887` |
| `src/cgra_a_wave4_stage6.py` | Wave 4 (21 IDs: `I*, J*, L04–L07, M*`) | `0c281c99f0b6d9827f189668638bf444f2023b1110671adf640bed2ae126616f` |

*(Installed Python environment: Python 3.15.2, pytest 9.2.0, `pysat 1.9.dev25`, `z3`, `networkx 3.7`; `scipy` and `ortools` not installed.)*

---

## 2. Verification Commands & Observed Outputs

### 2.1 Full Stage 6 Pytest Suite

**Command:**
```zsh
WT="/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6" && \
cd "$WT" && \
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest tests/minimum_ii/test_stage6_*.py -v
```
**Observed Output:**
`248 passed in 28.71s` (all tests across `test_stage6_a_wave12.py`, `test_stage6_a_wave34.py`, `test_stage6_encoding.py`, `test_stage6_propagation.py`, `test_stage6_s1_domain.py`, `test_stage6_s2_encoding.py`, `test_stage6_s3_search_ra.py`, and `test_stage6_s4_physical.py` passed).

---

### 2.2 Re-verification of Prior S1–S4 Review Findings (`H01`, `M01`–`M03`, `L01`–`L03`)

All 7 findings from `AGY_S1_S4_REVIEW.md` were re-tested against their exact reproducers via inline `PYTHONPATH="$WT" .venv/bin/python - <<'EOF'` scripts:

| Finding | Module & Fix Location | Exact Reproducer Check & Observed Output | Status |
|---|---|---|---|
| `H01` | [cgra_physical_stage6.py#L790-L830](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_physical_stage6.py#L790-L830) | Reproducer A (`max_delay==0` live-in + live-out `R0` clobber, both `"R0"` and canonical `0` dst) raised `PhysicalValidationError: physical RF conflict on PE 0 R0: livein:0:R0 and node:0 overlap at cycles [0]`. Non-livein `max_delay==0` live-out tail clobber raised `PhysicalValidationError: live-out R0 from node 0 on PE 0 clobbered at kernel cycle 1`. Reproducer A2 (`max_delay>0` live-out `R1` tail clobber) raised `PhysicalValidationError: live-out R1 from node 0 on PE 0 clobbered at kernel cycle 2`. Clean non-clobbering witness passed with `simulation_cases_passed=1`. | **VERIFIED FIXED** |
| `M01` | [cgra_search_stage6.py#L285-L385](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_search_stage6.py#L285-L385) | `extract_ra_conflict_clause` rejected `mapping={}` + `selected_literals` (`ValueError: mapping keys must match selected_literals nodes`), subset mapping (`ValueError`), duplicate node lits (`ValueError`), and both empty (`ValueError: cannot extract RA conflict clause from empty mapping`). `_resolve_mapping_literals(..., horizon=None)` rejected ambiguous `H=2`/`H=4` (`ValueError: ambiguous mapping literals across candidate horizons [2, 4]; pass explicit horizon`), while explicit `horizon=4` resolved to `{'A': 4, 'B': 5}`. | **VERIFIED FIXED** |
| `M02` | [cgra_domain_stage6.py#L317-L349](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_domain_stage6.py#L317-L349) | On `2x2` torus with `allowed_pes={0: [0, 1], 1: [3]}` (anchor asymmetric) and `{0: [0, 1, 2, 3], 1: [0, 1, 3]}` (non-anchor asymmetric), `symmetry_anchor_candidates` returned `anchor=None` and preserved all `var_info`. On fully symmetric `allowed_pes`, returned `anchor=0` (`16 -> 10` vars). | **VERIFIED FIXED** |
| `M03` | [cgra_encoding_stage6.py#L516](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_encoding_stage6.py#L516) | `stream_solve_fixed_ii((0, 1), ((0, 1, 0),), {0: [1], 1: [0]}, 2)` succeeded (`sat=True`, `mapping={0: (0, 1), 1: (0, 2)}`); `extract_structural_features` succeeded on `list` values. | **VERIFIED FIXED** |
| `L01` | [cgra_physical_stage6.py#L438-L452](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_physical_stage6.py#L438-L452) | `encode_branch_cycle_constraint(..., horizon=None)` raised `PhysicalValidationError: explicit non-negative integer horizon required, got None`; `horizon=4` at `II=3` emitted 12 unit clauses leaving only `inverse_fold(cycle, it, 3, 4) % 3 == 2`. | **VERIFIED FIXED** |
| `L02` | [cgra_physical_stage6.py#L334-L337](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_physical_stage6.py#L334-L337) | `parse_assembly_sections("Init: 2 - 1\n...", pe_count=1)` raised `PhysicalValidationError: invalid Init range 2 - 1`. | **VERIFIED FIXED** |
| `L03` | [cgra_physical_stage6.py#L983-L993](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_physical_stage6.py#L983-L993) | Constant operand witness slot containing `"R0"`, `"ZERO"`, `"ROUT"`, `999`, `"BOGUS_TOK"`, or `True` all raised `PhysicalValidationError`; `"CONST"`, `5`, `"5"` passed. | **VERIFIED FIXED** |

---

### 2.3 Independent Adversarial Oracle Checks on A-Wave 1–4

1. **`D03/D04/D05` (`iter_commander_amo`, `iter_binary_amo`, `iter_product_amo`):**
   - Exhaustive $2^n$ truth-table projection equivalence for $n \in \{0, \dots, 10\}$ with non-contiguous/signed literals (`[-(10+i) if i%2 else (10+i)]`), including Commander `group_size in (2, 3, 4)` and exact `_commander_aux_count` equality: **PASSED** (0 mismatches).
2. **`A09` (`retime_dfg_abstract`, `lift_retimed_mapping`):**
   - 80 equisatisfiability + `validate_mapping` lifting checks across 40 random cyclic/acyclic graphs (`II in {2, 3}`, positive/negative retiming labels): **PASSED** (0 mismatches).
3. **`G02 / G03 / I01 / I02 / I03 / I04 / I05 / I07 / I10` (`A0` and `M_abstract` `A1` exactness sweep):**
   - 40 randomized diverse DFGs (with `d=0`, `d=1`, `d=2`, self-loops, disconnected/ring/mesh/torus topologies, `II in {1, 2, 3}`): **PASSED 280 `A0` solver checks and 327 `A1` (`M_abstract`) solver checks** against `solve_fixed_ii(..., domain_policy="offset")` and `solve_fixed_ii_with_ra`, with every SAT mapping independently verified by `validate_mapping` and `register_allocation(..., iteration_convention="absolute")`.
4. **`G06` (`minimize_storage_lifetime_fixed_ii`), `B03 / B07 / F03 / F07`, `G11 / G12`, `C11`, `M09 / M10` (`enumerate_pareto_frontier`):**
   - `G06`: **PASSED 20** exhaustive brute-force comparisons across `objective in ("total", "max")`.
   - `B03 / B07 / F03 / F07`: **PASSED 30** `minimum_ii_oracle` checks (`R in {0, 1}`).
   - `G11 / G12`: **PASSED 75** random graph coloring comparisons (`R in {1, 2, 3}`) + `verify_coloring`.
   - `C11`: **PASSED 20** equisatisfiability checks on symmetric/mixed graphs.
   - `M09 / M10`: Exact Pareto frontier match against independent brute-force `permutations` + `register_allocation` oracle on both a 4-node multi-component DFG (`[(3, 0, 3)]`) and a 3-node cyclic DFG (`[(3, 0, 3)]`).
5. **`A06` (`decompose_dfg_exact`), `H03` (`solve_sat_routing_bounded`), `M05` (`minimize_routing_hops`), `I02 / I04` fallback guard:**
   - **Detected `[AW-H01]`** (`A06` false UNSAT on 2-component graph with `H=5, II=3`), **`[AW-H02]`** (`H03`/`M05` false UNSAT via both horizon cap truncation on `d=6` and greedy non-backtracking route trap on 10-node 6-PE graph, propagating to `H07`/`H08`), and **`[AW-M01]`** (`I02`/`I04` backend string misreporting when `_has_package` returns `True`).

---

## 3. Detailed Findings

### Critical (`0`)
None.

### High (`2`)

#### `[AW-H01]` `decompose_dfg_exact` (`A06`, `src/cgra_a_wave1_stage6.py`) compares folded `sep_cyc` against absolute `used_slots` (`t % II`), producing false `UNSAT` when `horizon % II != 0`
- **Location:** [cgra_a_wave1_stage6.py#L410-L425](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave1_stage6.py#L410-L425)
- **Root Cause:** `_mapping_interface` ([L301](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave1_stage6.py#L301)) and `_solve_piece_cnf` (`slot_lits`, [L331-L332](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave1_stage6.py#L331-L332)) key modulo slots by `(pe, abs_t % II)`. However, `_iter_component_with_separator` ([L411-L413](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave1_stage6.py#L411-L413)) takes `sep_cyc = sep_info[2]` (folded coordinate `(t - horizon) % II`) and sets `sep_slot = (sep_pe, sep_cyc)`, skipping `sep_lit_a` whenever `(sep_pe, sep_cyc) in used_slots | used_protected`. When `horizon % II != 0`, `(sep_pe, sep_cyc) != (sep_pe, abs_t % II)`, so valid separator placements are erroneously pruned.
- **Concrete Reproducer (verified):**
  ```python
  nodes = (0, 1, 2, 3, 4, 5, 10, 11, 6, 7, 8, 9)
  edges = (
      (0,1,0),(1,2,0),(2,0,1), (3,4,0),(4,5,0),(5,3,1),
      (10,11,0),(11,5,0),(5,10,1), (0,4,0),(4,2,0),(10,4,0),
      (8,7,0),(7,6,0),(6,8,1), (8,9,0),(9,8,1),
  )
  conns = {0: {1}, 1: {0, 2, 3}, 2: {0}, 3: {1, 2}}
  # H = 5, II = 3 (H % II == 2)
  # solve_fixed_ii(..., domain_policy="offset") -> sat=True (validate_mapping: True)
  # decompose_dfg_exact(..., use_separators=False) -> sat=True (validate_mapping: True)
  # decompose_dfg_exact(..., use_separators=True) -> sat=False (FALSE UNSAT!)
  ```
- **Required Fix:** Compute `sep_abs_cyc = inverse_fold(sep_cyc, sep_it, II, horizon) % II` and set `sep_slot = (sep_pe, sep_abs_cyc)` at line 412.

#### `[AW-H02]` `solve_sat_routing_bounded` (`H03`, `src/cgra_a_wave3_stage6.py`) and `minimize_routing_hops` (`M05`, `src/cgra_a_wave4_stage6.py`) emit false `PROVEN_INFEASIBLE` due to non-backtracking greedy CEGAR routing and `horizon` cap truncation (`d > max_hops`)
- **Locations:**
  - [cgra_a_wave3_stage6.py#L1270-L1318](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave3_stage6.py#L1270-L1318), [L1411-L1413](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave3_stage6.py#L1411-L1413), [L1470-L1486](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave3_stage6.py#L1470-L1486), [L1591](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave3_stage6.py#L1591), [L1635](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave3_stage6.py#L1635)
  - [cgra_a_wave4_stage6.py#L1637-L1638](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave4_stage6.py#L1637-L1638), [L1705-L1708](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave4_stage6.py#L1705-L1708)
- **Root Cause:**
  1. **Non-exact CEGAR routing subsolver:** `find_multihop_spacetime_routes` greedily routes each edge sequentially using shortest path in `sorted(connections[pe])` order with zero backtracking. Inside the exact CEGAR loops of `solve_sat_routing_bounded` (`L1474`) and `minimize_routing_hops` (`L1705`), a greedy conflict on a fixed placement blocks the entire placement (`solver.add_clause([-v for v in selected])`) rather than retrying alternate edge paths, causing false `PROVEN_INFEASIBLE` in `H03`, `H07` (`solve_joint_place_and_route`), `H08` (`solve_adaptive_routing`), and `M05`.
  2. **Truncated horizon cap for `d > max_hops`:** Both `H03` (`L1412`) and `M05` (`L1638`) cap `horizon = max(II, min(2 * max(0, len(nodes) - 1) * max_step + II, len(nodes) * max_hops * II + 2 * II))`. When `d > max_hops`, `t_u - t_v >= (d - max_hops) * II` can exceed `len(nodes) * max_hops * II + 2 * II`, excluding all feasible schedules.
- **Concrete Reproducers (verified):**
  - *Reproducer 1 (Greedy non-backtracking false UNSAT):* `conns = {0:{1,2}, 1:{0,3}, 2:{0,3}, 3:{1,2}, 4:{1}, 5:{0}}`, `II=2, max_hops=2`, `nodes = ("n0".."n9")`, `edges = (("n3","n0",0),("n0","n3",1),("n3","n2",0),("n2","n3",1),("n3","n4",0),("n4","n3",1),("n5","n1",0),("n1","n5",1),("n5","n2",0),("n2","n5",1),("n5","n4",0),("n4","n5",1),("n7","n6",0),("n6","n7",1),("n6","n2",0),("n9","n8",0),("n8","n9",1),("n8","n0",0),("n0","n1",1),("n2","n1",1))`. Valid mapping `{"n0":(0,2),"n1":(3,2),"n2":(1,2),"n4":(2,2),"n7":(4,0),"n6":(4,1),"n9":(5,0),"n8":(5,1),"n3":(0,1),"n5":(3,1)}` with `("n0","n1",1): [(0,2),(2,3),(3,4)]` and `("n2","n1",1): [(1,2),(1,3),(3,4)]` passes `validate_spacetime_routes(..., II=2, max_hops=2) == (True, [])`. Yet `find_multihop_spacetime_routes` fails on `('n2', 'n1', 1)`, and `solve_sat_routing_bounded` (`H03`), `solve_joint_place_and_route` (`H07`), and `solve_adaptive_routing` (`H08`) all return **`PROVEN_INFEASIBLE`**.
  - *Reproducer 2 (Horizon cap false UNSAT):* `nodes=(0,1,2,3)`, `edges=((0,1,6),(1,2,6),(2,3,6))`, `conns={0:{1},1:{0,2},2:{1,3},3:{2}}`, `II=2, max_hops=2`. Mapping `{0:(0,33), 1:(1,22), 2:(2,11), 3:(3,0)}` with 1-hop routes passes `validate_spacetime_routes == (True, [])`, while both `solve_sat_routing_bounded` (`H03`) and `minimize_routing_hops` (`M05`) compute `horizon=20 < 33` and return **`PROVEN_INFEASIBLE`**.
- **Required Fix:** Use an exact multi-edge backtracking/SAT router inside `H03`/`M05` (or return `STATUS_UNKNOWN` rather than `PROVEN_INFEASIBLE` when the greedy subsolver rejects a candidate), and derive the horizon directly from difference-constraint APSP/Bellman-Ford bounds without clamping at `len(nodes) * max_hops * II + 2 * II`.

---

### Medium (`1`)

#### `[AW-M01]` `solve_milp_fixed_ii` (`I02`) and `solve_cpsat_fixed_ii` (`I04`, `src/cgra_a_wave4_stage6.py`) mislabel `backend` as `"SCIPY_MILP"` / `"ORTOOLS_CPSAT"` if those packages are installed while still invoking Z3
- **Locations:** [cgra_a_wave4_stage6.py#L229-L234](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave4_stage6.py#L229-L234) and [cgra_a_wave4_stage6.py#L495-L523](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_a_wave4_stage6.py#L495-L523)
- **Detail:** In the current `.venv` (`scipy` and `ortools` absent), `backend` accurately reports `"Z3_MILP_FALLBACK"` and `"Z3_PB_CP_FALLBACK"`. However, neither function contains a SciPy MILP or OR-Tools CP-SAT implementation: mocking `_has_package` to `True` produced `backend="SCIPY_MILP"` and `backend="ORTOOLS_CPSAT"` while unconditionally running `z3.Solver()`.
- **Required Fix:** Implement actual `scipy.optimize.milp` / `ortools.sat.python.cp_model` solver paths when present, or always label `backend` as `"Z3_MILP_FALLBACK"` / `"Z3_PB_CP_FALLBACK"` when Z3 executes.

---

### Low (`1`)

1. **`[AW-L01]` (`src/cgra_a_wave4_stage6.py#L1310-L1316` & `src/cgra_physical_stage6.py#L818`):**
   - In `solve_multicycle_ops(..., pipelined=True)`, cross-PE `ROUT` preservation checks `step in range(du, II + du - 1)`, which starts one cycle after `u`'s completion cycle `t_u + du - 1` and therefore does not forbid another heterogeneous-duration op on `pe_u` from completing/writing `ROUT` on the exact same cycle `t_u + du - 1 (mod II)`.
   - In `validate_physical_register_file`, `kernel_last_cycle` defaults to `None`; direct callers omitting `kernel_last_cycle=ii - 1` bypass the live-out tail-clobber check (though `validate_physical_assembly` always passes `kernel_last_cycle=ii - 1`).

---

## 4. Scope & Proof Honesty Summary

- **S1–S4:** All 7 prior findings (`H01`, `M01`–`M03`, `L01`–`L03`) are fixed and verified; `PHYSICAL_PARTIAL` scope tags and `scope_limitations` are preserved.
- **Wave 1–4 Scope Honesty:**
  - `Q_HEURISTIC` functions (`A07` `cluster_dfg_heuristic`, `J01` `solve_greedy_q`, `J02` `local_search_refine`, `J03` `large_neighborhood_search`) never claim `UNSAT` (emit `STATUS_UNKNOWN`).
  - `K09` (`memory_budget_solve`) returns `"UNKNOWN_RESOURCE"` (`sat=None`) when exceeding `max_bytes`.
  - `F05` (`adaptive_timeout_ii_search`) returns `STATUS_UNKNOWN` rather than `PROVEN_INFEASIBLE` on timed-out IIs.
  - `R` (`H01–H09`, `M05`) and `H_HARDWARE` (`L04–L07`) helpers declare their scope explicitly, though `[AW-H01]`, `[AW-H02]`, and `[AW-M01]` must be resolved before final `APPROVED` certification.

---

## 5. Machine-Readable Summary

```json
{
  "reviewer": "agy-independent-reviewer-pro",
  "review_id": "agy-s1-s4-a-approval-20261215",
  "pinned_head_sha": "46cbc68c1376cad7a338d4185563740403164c7a",
  "decision": "CHANGES_REQUIRED",
  "score": 78,
  "critical": 0,
  "high": 2,
  "medium": 1,
  "low": 1,
  "prior_findings_reverified": {
    "H01": "VERIFIED_FIXED",
    "M01": "VERIFIED_FIXED",
    "M02": "VERIFIED_FIXED",
    "M03": "VERIFIED_FIXED",
    "L01": "VERIFIED_FIXED",
    "L02": "VERIFIED_FIXED",
    "L03": "VERIFIED_FIXED"
  },
  "scope": {
    "S1_S4_fixes": "APPROVED",
    "A_wave2": "APPROVED",
    "A_wave1_wave3_wave4": "CHANGES_REQUIRED"
  },
  "findings": [
    {
      "id": "AW-H01",
      "severity": "high",
      "module": "src/cgra_a_wave1_stage6.py",
      "summary": "decompose_dfg_exact (A06) checks folded sep_cyc against absolute used_slots (t % II), causing false UNSAT when horizon % II != 0"
    },
    {
      "id": "AW-H02",
      "severity": "high",
      "module": "src/cgra_a_wave3_stage6.py, src/cgra_a_wave4_stage6.py",
      "summary": "solve_sat_routing_bounded (H03) and minimize_routing_hops (M05) emit false PROVEN_INFEASIBLE from greedy non-backtracking CEGAR routing and horizon cap truncation when d > max_hops (propagating to H07/H08)"
    },
    {
      "id": "AW-M01",
      "severity": "medium",
      "module": "src/cgra_a_wave4_stage6.py",
      "summary": "solve_milp_fixed_ii (I02) and solve_cpsat_fixed_ii (I04) label backend SCIPY_MILP/ORTOOLS_CPSAT if packages are present while still executing z3.Solver()"
    },
    {
      "id": "AW-L01",
      "severity": "low",
      "module": "src/cgra_a_wave4_stage6.py, src/cgra_physical_stage6.py",
      "summary": "solve_multicycle_ops(pipelined=True) skips write-completion cycle du-1 check for heterogeneous-duration ROUT contention; validate_physical_register_file defaults kernel_last_cycle to None for direct callers"
    }
  ]
}
```
