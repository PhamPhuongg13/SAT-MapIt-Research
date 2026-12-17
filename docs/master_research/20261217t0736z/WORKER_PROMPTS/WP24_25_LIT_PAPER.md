# WORKER PROMPT — WP24+25 (Literature, Mathematical Proofs & Paper Readiness)

1. **Worker role:** Senior Formal Methods & CGRA Literature Researcher (`gpt-6-luna`, `reasoning_effort=high`).
2. **Research context:** We have completed Waves 0–3 (`WP16`–`WP23`) on `agy/overnight-opt-20261215`:
   - `o6_sb_twin` (`SB-Twin` linear $O(k \cdot m)$ ladder) solved **39/39** matched trials (`mean PAR-2 = 1.2845s`, `0` invalid witnesses), cutting `near_star-24` `II=5` SAT solve from **1,000.03s (`11.47M` conflicts)** to **`0.00104s` (`4` conflicts)**, and solving `7/16` `WP20` cases (only variant solving `famA_med_shared_consumer_24`).
   - `dir_g` solved **39/39** (`mean PAR-2 = 1.3977s`), fastest on `high_fanout-24` (`0.0319s`) and `SHA2` (`1.3932s`).
   - `dir_i` solved `sparse_recurrence-24` at `II=24` (`0.1422s`) via general `ceil(L / D)` cycle bound + verified placement.
   - `dir_h_pairwise` was shown inferior to `sb_twin_ladder` (`1.86x` clauses on `long_preservation-24`).
3. **Exact base commit & worktree:** Current HEAD after committing `WP22-23`, branch `mr/wp24-lit-paper`, isolated clone `/tmp/mr_wp24`.
4. **Source files & raw evidence to read:**
   - `src/cgra_symmetry_breaking.py`, `src/cgra_direction_g_selective.py`, `src/cgra_direction_h_quotient.py`, `src/cgra_direction_i_decomp.py`.
   - `docs/master_research/20261217t0736z/wp16_causal_profiling.json`, `results_wp22_23_ablation.json`, `results_wp22_23_generalization.json`, `PROFILING_REPORT_VI.md`, `ABLATION_REPORT_VI.md`, `GENERALIZATION_REPORT_VI.md`, `NEGATIVE_RESULTS_VI.md`.
5. **Deliverables (all in `docs/master_research/20261217t0736z/`):**
   - `NOVELTY_MATRIX_V2_VI.md`: Deep primary-literature comparison (SAT-MapIt DATE 2023 & JETC 2024 by Tirelli et al., MonoMap, HiMap2, MapZero, Rau 1994 modulo scheduling, Crawford et al. 1996 / Aloul et al. SAT symmetry breaking, LBBD). Explicitly separate prior art from defensible project contributions.
   - `MATHEMATICAL_PROOFS_VI.md`: Complete formal proofs for `SB-Twin` (C1–C4 & A1 RA interference invariance + ladder correctness), `SB-Stab` orthogonality, Direction G selective soundness, and Direction I `ceil(L / D)` recurrence bound.
   - `PAPER_READINESS_ASSESSMENT_VI.md`: Claim-by-claim table (7 candidate claims) with proof/code/ablation/oracle/prior-art/limitations/threats-to-validity, and an **honest verdict** (do NOT force `publication-ready` if gaps remain, e.g., non-twin `scale_24` CNF bottleneck, Linux VM confirmation of `o6_sb_twin`/`dir_g`, `sqrt` input contract).
6. **Constraints:** Do NOT touch historical `docs/`, frozen V3 holdout, or start VM `cgra`. Bundle to `/tmp/mr_wp24.bundle`. Max 20 min.
