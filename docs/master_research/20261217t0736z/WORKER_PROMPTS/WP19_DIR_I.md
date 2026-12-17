# WORKER PROMPT — WP19 (Direction I: Structural & Temporal Decomposition)

1. **Worker role:** Principal Algorithm & Decomposition Researcher (`gpt-6-luna`, `reasoning_effort=high`).
2. **Research context:** Symmetry breaking (`SB-Twin`) solves fanout/twin-heavy graphs (`near_star-24`, `high_fanout-24`, `long_preservation-24`), but non-twin graphs (`sparse_recurrence-24` with certified `II=24`, `scale_24`, or multi-component graphs) need structural & temporal decomposition independent of symmetry.
3. **Exact base commit & worktree:** `f4af7deac14d9b201c9588935251f7b95c61c404` (post-WP16), branch `mr/wp19-dir-i`, isolated clone `/tmp/mr_wp19`.
4. **Source files:** `src/cgra_b3p_phase_lifted.py`, `src/cgra_compact_o456.py`, `src/cgra_domain_stage6.py`, `src/cgra_bounded_oracle.py`, `src/register_allocator_verified.py`.
5. **Research scope (`src/cgra_direction_i_decomp.py`):**
   - **I1 — Exact recurrence-chain/cycle construction:** Prove and implement a general fast-path theorem for single-SCC / simple directed recurrence cycles under homogeneous CGRA models (e.g., when a DFG is a single directed cycle of length $L$ with total distance $D$ and $1 \le D \le L$ or simple recurrence-dominated SCC, compute exact constructive placement + RA verification without hardcoding `sparse_recurrence-24` or `II=24`!). Always verify with `register_allocation` and fall back to exact `O6` if preconditions fail or RA rejects.
   - **I2 — Component-aware mapping:** Analyze weakly connected components (`near_star-24` has star + 6-node chain + isolated node); investigate exact resource packing / joint PE-cycle occupancy across components without falsely assuming component independence.
   - **I3 — Corrected phase-lifted constructive search + exact fallback:** Build a clean, bounded-budget `O6` fallback wrapper (`solve_direction_i_min_ii`) that NEVER treats constructive budget exhaustion (`UNKNOWN`) as `UNSAT`.
6. **Testing & Deliverables:**
   - Register `dir_i` in `src/cgra_a1_official_runner.py`.
   - Write `tests/minimum_ii/test_mr_wp19_direction_i.py` (differential oracle vs `cgra_bounded_oracle.py` >= 20 cases including cycles, disconnected components, self-edges, `A0`/`A1`, plus `sparse_recurrence-24` with `max_ii=26` and `stage6_validator.py` verification!).
   - Run matched comparison vs `O6` on `sparse_recurrence-24` (`max_ii=26`), `scale_24`, `near_star-24`, `long_preservation-24`, `sha11`, and 6 author kernels; save to `docs/master_research/20261217t0736z/results_wp19_dir_i.json` and write `docs/master_research/20261217t0736z/DIRECTION_I_DECOMPOSITION_VI.md`.
   - Bundle to `/tmp/mr_wp19.bundle`.
7. **Constraints:** Never hardcode `II=24` or benchmark names; do NOT touch historical `docs/`, frozen V3 holdout, or start VM `cgra`. Max 20 min.
