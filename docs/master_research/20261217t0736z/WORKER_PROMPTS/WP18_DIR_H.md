# WORKER PROMPT — WP18 (Direction H: Advanced Symmetry Quotient)

1. **Worker role:** Principal SAT Encoding & Symmetry Quotient Researcher (`gpt-6-luna`, `reasoning_effort=high`).
2. **Research context:** Direction F (`SB-Twin`) currently uses an $O(k \cdot m)$ prefix-sum ordering ladder on structural twin groups. We want to test whether deeper symmetry reduction (Direction H) beats `SB-Twin` in variables, clauses, literals, SAT conflicts, peak RSS, or runtime — or establish honest negative results.
3. **Exact base commit & worktree:** `f4af7deac14d9b201c9588935251f7b95c61c404` (post-WP16), branch `mr/wp18-dir-h`, isolated clone `/tmp/mr_wp18`.
4. **Source files:** `src/cgra_symmetry_breaking.py`, `src/cgra_compact_o456.py`, `src/cgra_v3_research.py`, `src/cgra_bounded_oracle.py`.
5. **Research scope (`src/cgra_direction_h_quotient.py`):**
   - **H1 — Improved twin encoding:** Implement and compare on `near_star-24`, `high_fanout-24`, `long_preservation-24`, `sha11`:
     1. Current `SB-Twin` ladder.
     2. Compact `pe`-first / `time`-projected lex-leader or cumulative/cardinality counter encoding (e.g., breaking symmetry on `(pe, cycle, iter)` vs direct pairwise / binary-tree / sequential counter).
     Quantify primary vars, auxiliary vars, CNF clauses, literal occurrences, SAT conflicts, propagations, and runtime!
   - **H2 — Anonymous twin-group representation:** Investigate representing a twin group $G$ of size $k$ by multiplicity / occupancy variables + reconstruction of individual node placements. **Either prove soundness/completeness/C3/A1-RA invariance and verify against oracle, OR explicitly document why C3/RA reconstruction breaks or adds overhead as an honest exploratory negative result.**
   - **H3 — Beyond exact twins (Repeated chains / motifs / DFG automorphisms):** Detect exact automorphic repeated chains/subgraphs (NEVER use Weisfeiler-Lehman hash or graph similarity for hard-pruning without exact isomorphism verification!) and add proven canonical ordering across isomorphic components/chains.
   - **H4 — Joint spatial-temporal symmetry:** Evaluate modulo time translation / spatial stabilizer interaction; stop early with negative result if overhead > gain.
6. **Testing & Deliverables:**
   - Write `tests/minimum_ii/test_mr_wp18_direction_h.py` (differential oracle vs `cgra_bounded_oracle.py` >= 20 cases + adversarial non-twin near-isomorphic controls + `stage6_validator` checks).
   - Save benchmark/encoding metrics to `docs/master_research/20261217t0736z/results_wp18_dir_h.json` and write `docs/master_research/20261217t0736z/DIRECTION_H_ADVANCED_SYMMETRY_VI.md`.
   - Bundle to `/tmp/mr_wp18.bundle`.
7. **Constraints:** Do NOT touch historical `docs/`, frozen V3 holdout, or start VM `cgra`. Max 20 min.
