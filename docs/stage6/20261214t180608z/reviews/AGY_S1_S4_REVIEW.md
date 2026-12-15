# Stage 6 Independent Review — S1–S4 Implementations (`agy-s1-s4-review-20261215`)

- **Reviewer:** `agy-independent-reviewer-pro`
- **Target Worktree:** `/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6`
- **Pinned HEAD SHA:** `8590524a254673f639214e313a1d88d05a428ba2` (branch `agy/stage6-20261215`)
- **Scope:** Independent scientific and engineering verification of Stage 6 S1–S4 implementations (`src/cgra_domain_stage6.py`, `src/cgra_encoding_stage6.py`, `src/cgra_search_stage6.py`, `src/cgra_physical_stage6.py`).
- **Verdict:** **`CHANGES_REQUIRED`**
- **Score:** **84 / 100** (`critical: 0`, `high: 1`, `medium: 3`, `low: 3`)

---

## 1. Reviewed Artifacts & Pinned Digests (`HEAD = 8590524a254673f639214e313a1d88d05a428ba2`)

Zero diffs were verified between disk and `8590524a254673f639214e313a1d88d05a428ba2` across all 4 reviewed modules and their test suites:

| Module | Experiment Codes | SHA-256 Digest |
|---|---|---|
| `src/cgra_domain_stage6.py` | `C01, C02, C04, C10, C12, B02, F01` | `cbe298f0e62de5f929fbe3708bbf4cabbd6240acd8c952995e740c556b247e37` |
| `src/cgra_encoding_stage6.py` | `D01, D02, D09, D10, D14, D17, D21, I08, K01, K02, K03, K10` | `6791c0c36f0fab77a6eeacc124500390e649b91e0bfbb6b1b2587adc06d42110` |
| `src/cgra_search_stage6.py` | `E01, E02, E13, F08, F09, G04, G05, J12` | `5e4f67e88bd04c1bcc84db30b3eb4a93186f99d1367dad9e57596153368475f2` |
| `src/cgra_physical_stage6.py` | `L01, L02, L03` | `398eeb57b83feb56e06c17849e4e63cd6d2ceeafa9d5538eb9a5898747c77294` |

*(Note: Untracked files `src/cgra_a_wave1_stage6.py` and `src/cgra_a_wave2_stage6.py` appeared in the shared worktree at 13:05–13:06 from parallel activity; neither was modified or included in this review.)*

---

## 2. Independent Verification Commands & Observed Outputs

### 2.1 Stage 6 S1–S4 & Baseline Pytest Suites

1. **Command:**
   ```zsh
   cd /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6 && \
   /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest \
     tests/minimum_ii/test_stage6_s1_domain.py \
     tests/minimum_ii/test_stage6_s2_encoding.py \
     tests/minimum_ii/test_stage6_s3_search_ra.py \
     tests/minimum_ii/test_stage6_s4_physical.py -v
   ```
   **Observed output:** `148 passed in 26.30s` (Python 3.15.2, pytest 9.2.0).

2. **Command:**
   ```zsh
   cd /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6 && \
   /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest \
     tests/minimum_ii/test_stage6_encoding.py \
     tests/minimum_ii/test_stage6_propagation.py -v
   ```
   **Observed output:** `18 passed in 0.11s`.

### 2.2 Independent Adversarial Verification Scripts (`/tmp/` scratch)

Executed `/tmp/stage6_s1_s4_adv_check.py`, `/tmp/stage6_s1_s4_adv_extra.py`, and an inline `L02` `horizon=None` probe against `PYTHONPATH=.` with `.venv/bin/python`:

1. **`S1` (`tight_offset_time_domains` + `C10` + `certified_lower_bound`):**
   - Verified `is_vertex_transitive_torus` and `symmetry_anchor_candidates` return `False` / `(var_info, None)` on asymmetric topologies (`1x3_mesh`, `3x3_mesh`, `2x3_mesh`, `4x4_mesh`, directed asymmetric `2x2`, `2x2` torus minus 1 edge, disconnected unequal components, PE set missing `0`, and a non-vertex-transitive 3-regular 8-node graph).
   - Verified `tight_offset_time_domains` + `build_sparse_placements` + `symmetry_anchor_candidates` + `prune_placements("combined")` matches both `solve_fixed_ii(..., domain_policy="offset")` and `exhaustive_witness` across disconnected components with `d>0` (`d=1, 2`) cycles, equal-size components, self-loops, and cross-component phase offsets.
   - Verified `certified_lower_bound <= exact minimum_ii` across 30 random graphs.
   - **Detected `M02`:** On a `2x2` torus with `allowed_pes={0: [0, 1], 1: [3]}` and edge `(0, 1, 0)`, `symmetry_anchor_candidates` anchored node `0` to `PE 0`, turning a `SAT` instance (`sat_before=True`) into `UNSAT` (`sat_after=False`).

2. **`S2` (`iter_factorized_c3_clauses` primary-variable equisatisfiability):**
   - Verified exact primary-variable model projection equivalence (`_project_models`) between `c1 + c2 + iter_factorized_c3_clauses` (`occ[pe, cycle]`) and `c1 + c2 + encode_C3` across all 4 modes (`support`, `forbidden`, `adaptive`, `bidirectional`), including multi-writer same-PE wraparound edges with up to `1374` projected models (`occ_vars` up to `9`), `0`-model preservation-induced UNSAT, `II=1`, and an explicit minimal `occ[0, 0]` multi-writer wraparound instance (`occ_vars=1`).
   - **Detected `M03`:** `stream_solve_fixed_ii((0, 1), ((0, 1, 0),), {0: [1], 1: [0]}, 2)` crashed with `TypeError: unsupported operand type(s) for -: 'list' and 'set'` in `extract_structural_features`.

3. **`S3` (`extract_ra_conflict_clause` + `solve_fixed_ii_lazy_ra_cuts` + `E02/E13/F08/F09/J12`):**
   - Verified `extract_ra_conflict_clause` returns `None` for `STATUS_UNKNOWN`, `STATUS_TIMEOUT`, `STATUS_CONSERVATIVE_REJECT`, `STATUS_UNSUPPORTED`, `STATUS_PROVEN_FEASIBLE`, and `STATUS_PROVEN_INFEASIBLE` with `proven_infeasible != True`.
   - Verified via monkeypatched RA in `solve_fixed_ii_lazy_ra_cuts` that `STATUS_TIMEOUT`, `STATUS_UNKNOWN`, and `STATUS_CONSERVATIVE_REJECT` emit `0` cuts (`mappings_blocked == 0`, `cut_sizes == []`) and preserve the unresolved status.
   - Exhaustively enumerated all `C1+C2+C3` mappings across 8 tricky multi-component / fanout / wraparound-cycle graphs at `R in {0, 1, 2}`: verified `111` (`39 + 72`) localized cuts (`extract_ra_conflict_clause`) against **every** RA-feasible mapping (`0` unsound cuts).
   - Verified parity of `solve_fixed_ii_lazy_ra_cuts(..., preprocess=True)`, `solve_same_ii_incremental_vs_rebuild` (`identical_outcome=True`), and `solve_hybrid_min_ii` vs `solve_minimum_ii`.
   - **Detected `M01`:** Passing `mapping={}` with `selected_literals=[1, 2, 3]` to `extract_ra_conflict_clause` returned `cut=[]` (empty UNSAT clause); `_resolve_mapping_literals(..., horizon=None)` resolved `{"A": (0, 0), "B": (0, 1)}` to `{4, 5}` instead of `{1, 2}` when `horizon=4` literals also matched `H=2`.

4. **`S4` (`validate_physical_assembly` + `validate_physical_register_file` + `L02`):**
   - Verified baseline `prod_ra1-bit-count1-original-R4-r01` witness + `stdout.log` passes both `validate_physical_assembly` and `validate_physical_register_file` with `scope == "PHYSICAL_PARTIAL"`.
   - Verified all 7 targeted mutations on `bit-count1` (`LWD R999`, `LWD R1 -> NOP`, `SADD ROUT, ROUT, 999`, `SADD ROUT, ZERO, 1`, `BNE -> BEQ`, `LAND ROUT, R0, ROUT`, and altered Init immediate `SADD ROUT, -1, 0 -> SADD ROUT, -1, 999`) raise `PhysicalValidationError`.
   - **Detected `H01`:** Two concrete reproducers where `validate_physical_assembly` (without `reference_inputs`) and `validate_physical_register_file` returned `valid=True` (`scope="PHYSICAL_PARTIAL"`) despite live-in `LWD R0` clobbering and kernel tail live-out `R0`/`R1` overwriting (`simulate_physical_assembly` returned `{(0, 'R0'): 999}` / `{(0, 'R1'): 999}`).
   - **Detected `L01`–`L03`:** `encode_branch_cycle_constraint(..., horizon=None)` forced branch node `1` to `cycle 0` instead of `II - 1 = 2` when `H=4, II=3`; `parse_assembly_sections` accepted `Init: 2 - 1` silently with `init_cycles=[]`; constant operand slot in witness `registers` is not checked against `"CONST"`/literal when `src in dfg_spec.constants`.

---

## 3. Detailed Findings

### High (`1`)

#### `[H01]` `validate_physical_register_file` (`src/cgra_physical_stage6.py`) omits `active` cycles for `max_delay == 0` `REG` writes and ignores live-out `REG` tail clobbering before `Fini`
- **Locations:** [cgra_physical_stage6.py#L790-L792](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_physical_stage6.py#L790-L792) and [cgra_physical_stage6.py#L807-L824](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_physical_stage6.py#L807-L824)
- **Root Cause:**
  1. Line 790 guards `if out_kind == "REG" and max_delay > 0:`, so any node `u` with `outgoing[u] == []` (`max_delay == 0`, e.g., a live-out producer or terminal op) that writes `R_k` never adds `(pu, out_val)` to `reg_live_cycles`. It can overwrite an active `Init: LWD R_k` live-in (`{0..II-1}`) or an overlapping kernel live range undetected.
  2. Line 818 checks `if out_kind == "ROUT" and kernel_last_cycle is not None:` for tail writers in `range(cyc_s + 1, kernel_last_cycle + 1)`, omitting `out_kind == "REG"`. Even when `max_delay > 0`, a later kernel instruction on the same PE can overwrite `R_k` before `Fini: SWD R_k`.
- **Concrete Reproducers (verified):**
  - *Reproducer A (`max_delay == 0` live-in + live-out clobber):* 1-PE `II=2`, `Init: LWD R0`, `Kernel: T=1 SADD R0, R0, 1 (node 0, livein+liveout), T=2 SADD R0, 0, 999 (node 1)`, `Fini: SWD R0`. `validate_physical_assembly` returned `valid=True`, while `simulate_physical_assembly` output `{(0, 'R0'): 999}`.
  - *Reproducer A2 (`max_delay > 0` live-out `R1` tail clobber):* 1-PE `II=4`, `edges=((0,1,0),(2,3,0))`, `liveout=((0, 99),)`, `node 0@cyc0` writes `R1` (`node 1@cyc1` reads `R1`), `node 2@cyc2` writes `R1=999` (`node 3@cyc3` reads `R1`), `Fini: SWD R1`. `validate_physical_assembly` returned `valid=True`, while `simulate_physical_assembly` output `{(0, 'R1'): 999}`.
- **Required Fix:** Always reserve at least `{(tu % ii)}` (`range(0, max(1, max_delay))`) in `reg_live_cycles` whenever `out_kind == "REG"`, and check tail writers to the same `(pe_s, out_val)` register across `range(cyc_s + 1, kernel_last_cycle + 1)` for `liveout_edges` with `out_kind == "REG"`.

---

### Medium (`3`)

#### `[M01]` `extract_ra_conflict_clause` (`src/cgra_search_stage6.py`) returns `[]` when `mapping` omits `selected_literals` nodes and `_resolve_mapping_literals(..., horizon=None)` is iteration-ambiguous
- **Locations:** [cgra_search_stage6.py#L270-L289](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_search_stage6.py#L270-L289) and [cgra_search_stage6.py#L364-L365](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_search_stage6.py#L364-L365)
- **Detail:** Line 364 iterates `mapping` (`[n for n in mapping if n in conflict_nodes]`) instead of `node_to_lit`. Passing `selected_literals=[1, 2, 3]` with `mapping={}` returned `[]` (empty clause). Additionally, when `horizon=None`, `_resolve_mapping_literals` picks the smallest matching candidate horizon (`H=2` over `H=4`), resolving `{"A": (0, 0), "B": (0, 1)}` to `{4, 5}` instead of `{1, 2}` when domains exceed `II` (internal callers pass both `selected_literals` and `horizon`, preventing impact in `solve_fixed_ii_lazy_ra_cuts`).
- **Required Fix:** Build `ordered_nodes` from `node_to_lit` (or enforce `set(mapping) == set(node_to_lit)`), and require `horizon` when `selected_literals` is omitted unless unambiguous.

#### `[M02]` `symmetry_anchor_candidates` (`src/cgra_domain_stage6.py`) does not verify uniform PE availability across nodes before anchoring to `PE 0`
- **Location:** [cgra_domain_stage6.py#L330-L349](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_domain_stage6.py#L330-L349)
- **Detail:** `by_pe` only checks that the PEs *present* in `placements[anchor_node]` share identical `(cycle, iteration)` pairs and include `0`. It does not verify `set(by_pe.keys()) == set(connections.keys())` or PE-uniformity of all other nodes' domains. On a `2x2` torus with `edges=((0, 1, 0),)` and `allowed_pes={0: [0, 1], 1: [3]}`, anchoring node `0` to `PE 0` destroyed the sole valid placement (`0@PE1 -> 1@PE3`), flipping `SAT` (`True`) to `UNSAT` (`False`). (`certified_lower_bound` and `S3` callers only apply C10 on full/degree-symmetric domains before propagation, so their results remain sound.)
- **Required Fix:** Require `all(set(node_by_pe) == set(connections) and all(coords == node_by_pe[0] for coords in node_by_pe.values()) for node in nodes)` before enabling C10 anchoring.

#### `[M03]` `extract_structural_features` (`src/cgra_encoding_stage6.py`) raises `TypeError` on list/tuple adjacency values in `connections`
- **Location:** [cgra_encoding_stage6.py#L516](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/agy-stage6/src/cgra_encoding_stage6.py#L516)
- **Detail:** `len(nbrs - {pe})` assumes `nbrs` is a `set`. Calling `stream_solve_fixed_ii((0, 1), ((0, 1, 0),), {0: [1], 1: [0]}, 2)` crashed with `TypeError: unsupported operand type(s) for -: 'list' and 'set'`, whereas `cgra_domain_stage6.py`, `cgra_min_ii_verified.py`, and `_iter_source_compatible_dests` support any iterable.
- **Required Fix:** Replace `nbrs - {pe}` with `set(nbrs) - {pe}`.

---

### Low (`3`)

1. **`[L01]` (`src/cgra_physical_stage6.py#L445-L449`):** `encode_branch_cycle_constraint(..., horizon=None)` falls back to raw folded `cycle`, which equals `(t - horizon) % II != t % II` when `horizon % II != 0`. Verified on `((0, 1), ((0, 1, 0),), {0: {1}, 1: {0}}, II=3)` (`H=4`): `horizon=None` placed branch node `1` at `t % 3 == 0` instead of `2`.
2. **`[L02]` (`src/cgra_physical_stage6.py#L334-L336`):** `parse_assembly_sections` checks `k_end >= k_start` and `f_end >= f_start` for `Kernel` and `Fini`, but omits `i_end >= i_start` for `Init`, silently yielding `init_cycles=[]` on `Init: 2 - 1`.
3. **`[L03]` (`src/cgra_physical_stage6.py#L977-L980`):** When a DFG operand is a declared constant (`src in dfg_spec.constants`), `validate_physical_assembly` reads `dfg_spec.constants[src]` for `ordered_expected` without verifying that the witness `registers` entry is `"CONST"` or matches the constant literal (only checking `reg_slots` length).

---

## 4. Scope & Proof Boundaries Verified

- **S1–S3 (`M_abstract`):** All abstract solver, domain, encoding, propagation, preprocessing, and RA-cut paths (`cgra_domain_stage6.py`, `cgra_encoding_stage6.py`, `cgra_search_stage6.py`) operate strictly within the unit-latency, direct-connectivity, `M_abstract` contract (`always_write_or`, `read_before_write`), preserving exact equisatisfiability with baseline `cgra_min_ii_verified.py` / `fixed_ii_reference.py` / `register_allocator_verified.py` across all tested cases. `greedy_incumbent_mapper` (`J12`) never claims `UNSAT` (returns `STATUS_UNKNOWN`).
- **S4 (`PHYSICAL_PARTIAL`):** Both `validate_physical_register_file` and `validate_physical_assembly` explicitly tag outputs with `scope = "PHYSICAL_PARTIAL"` and `scope_limitations` clarifying that full hardware RTL and prologue/epilogue phi muxing are not certified. However, `[H01]` must be fixed before `L03` / `validate_physical_assembly` can be relied upon as a standalone live-in/live-out physical RF validator without simulation vectors.

---

## 5. Machine-Readable Summary

```json
{
  "reviewer": "agy-independent-reviewer-pro",
  "review_id": "agy-s1-s4-review-20261215",
  "pinned_head_sha": "8590524a254673f639214e313a1d88d05a428ba2",
  "decision": "CHANGES_REQUIRED",
  "score": 84,
  "critical": 0,
  "high": 1,
  "medium": 3,
  "low": 3,
  "scope": {
    "S1_domain_bounds": "APPROVED_WITH_MINOR_FIX",
    "S2_encoding_streaming": "APPROVED_WITH_MINOR_FIX",
    "S3_search_ra_cuts": "APPROVED_WITH_MINOR_FIX",
    "S4_physical_isa_rf": "CHANGES_REQUIRED"
  },
  "findings": [
    {
      "id": "H01",
      "severity": "high",
      "module": "src/cgra_physical_stage6.py",
      "summary": "validate_physical_register_file skips reg_live_cycles when max_delay == 0 and omits kernel-tail clobber check for liveout_edges using REG (R_k)"
    },
    {
      "id": "M01",
      "severity": "medium",
      "module": "src/cgra_search_stage6.py",
      "summary": "extract_ra_conflict_clause returns [] if mapping omits selected_literals keys; _resolve_mapping_literals(horizon=None) can select wrong iteration horizon"
    },
    {
      "id": "M02",
      "severity": "medium",
      "module": "src/cgra_domain_stage6.py",
      "summary": "symmetry_anchor_candidates does not check full PE coverage or non-anchor node symmetry, causing false UNSAT under asymmetric allowed_pes"
    },
    {
      "id": "M03",
      "severity": "medium",
      "module": "src/cgra_encoding_stage6.py",
      "summary": "extract_structural_features crashes with TypeError on list/tuple adjacency values in connections"
    },
    {
      "id": "L01",
      "severity": "low",
      "module": "src/cgra_physical_stage6.py",
      "summary": "encode_branch_cycle_constraint(horizon=None) enforces raw cycle instead of t % II when H % II != 0"
    },
    {
      "id": "L02",
      "severity": "low",
      "module": "src/cgra_physical_stage6.py",
      "summary": "parse_assembly_sections accepts inverted Init range (end < start) silently"
    },
    {
      "id": "L03",
      "severity": "low",
      "module": "src/cgra_physical_stage6.py",
      "summary": "validate_physical_assembly ignores witness registers token in constant operand position"
    }
  ]
}
```
