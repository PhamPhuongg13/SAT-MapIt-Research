Follow-up to NIGHT-WP02+03 (branch night/wp02, worktree wt-night-wp02, current commit e1737a2b03174b495d63d1e7f00d1efd9c1c1ea1).
You reported that /scratch/overnight_refs was unavailable. Here are the EXACT absolute paths on this machine:
- Author kernels (7 kernels): /private/tmp/stage6-sat-mapit-original/benchmarks/ (BitCount, GSM, ReverseBits, SHA1, SHA2, StringSearch, sqrt)
- Canonical 7 JSONs: docs/official_experimental_campaign/20261216t0443z/inputs/ (sha11.json, long_pres_16.json, high_fanout.json, scale_24.json, long_preservation-24.json, high_fanout-24.json, sparse_recurrence-24.json)
- Near-star fixture: /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight_refs/wp06_repro/wp6_check/near_star_input.json
- B3 independent repro reference: /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight_refs/b3_repro/b3_experiment/b3_probe.py

Tasks:
1. Run B3-P (src/cgra_b3p_phase_lifted.py) with strict_ra_validator / stage6_validator verification on ALL of:
   - SHA2/sha11 at fixed II=8: closure ON vs closure OFF (5 timing repeats, alternating order, 0.75s search budget, R=4).
   - near_star-24 (from near_star_input.json) and connected near_star-24 (add edge (17,18,0)): verify R=0 and R=4 at II=5.
   - All 7 author kernels in /private/tmp/stage6-sat-mapit-original/benchmarks/ (A1 R=4, bounded timeout e.g. 5s/kernel).
   - scale_24, long_preservation-24, high_fanout-24, sparse_recurrence-24, plus parameterized connected hub-chain, multi-hub, shared-consumer, high-fanout SCC, and register-pressure families (with node-ID & edge-order permutations).
2. Compare against O6 frozen and O6+B on the same inputs and budgets (separating Fixed-II vs End-to-End Minimum-II!).
3. Update docs/autonomous_overnight/20261216t1630z/results_b3p.json, B3P_RESEARCH_REPORT_VI.md, GENERALIZED_MAPPING_REPORT_VI.md with all measured numbers, witness validation counts, and negative results.
4. Run pytest on tests/minimum_ii/test_night_b3p_phase_lifted.py.
5. Update /tmp/night_wp02_repo from e1737a2b03174b495d63d1e7f00d1efd9c1c1ea1 (or re-clone branch night/wp02 from /tmp/night_wp02.bundle), apply updated allowed files, commit, and rebuild verified /tmp/night_wp02.bundle.
