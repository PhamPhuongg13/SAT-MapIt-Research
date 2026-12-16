1. Worker role: Principal Algorithm Engineer — Phase-Lifted Constructive Mapping (NIGHT-WP02+03: B3-P).
2. Research context: Independent B3 research (/scratch/overnight_refs/b3_repro/b3_experiment/b3_probe.py) proved SHA2/sha11 min II=8 (closure ON 5/5 median 125.7ms vs OFF 0/5 750ms) and connected near_star-24 min II=5.
3. Exact base commit & worktree: a95cb8237710920564c1be8def0c37279bbdd298, branch night/wp02, worktree wt-night-wp02.
4. Source files & functions: Reference b3_probe.py (lift, temporal_possible, search with Floyd-Warshall U[u,v] & phase-residue consistency), src/cgra_bounded_oracle.py, src/cgra_compact_o456.py (O6 fallback), stage6_validator.py / strict_ra_validator.py.
5. Problem statement: Productionize and generalize B3-P into src/cgra_b3p_phase_lifted.py (solve_b3p_fixed_ii, solve_b3p_min_ii) with weighted potential DSU+rollback, Floyd-Warshall closure, partial-component interval/residue checks, first-overwrite-aware slot selection, OR-first + adaptive IR-aware RA, and EXACT same-II O6 fallback within reserved budget.
6. Existing evidence: b3_repro/b3_experiment/{results.json,sha2_repeated.json,diagnostics.json,generalization.json}.
7. Mathematical assumptions: t_v = phi_v + k_v * II, k_v - k_u = [phi_v <= phi_u] - d_uv for 1 <= t_v + d*II - t_u <= II; lifted times shifted per component by integer multiple of II.
8. Correctness invariants: Constructive failure NEVER proves UNSAT; failed RA NEVER proves II infeasible; timeout returns UNKNOWN at unresolved II; exact fallback to O6 at same II when budget permits.
9. Research hypotheses: B3-P with temporal closure + same-II O6 fallback solves SHA2, near_star-24 (II=5), connected near_star-24 (II=5), and connected nonstar families faster than standalone O6 while preserving exact min II.
10. Implementation scope: Allowed files ONLY (src/cgra_b3p_phase_lifted.py, tests/minimum_ii/test_night_b3p_phase_lifted.py, B3P_MATHEMATICAL_PROOF_VI.md, B3P_RESEARCH_REPORT_VI.md, GENERALIZED_MAPPING_REPORT_VI.md, results_b3p.json).
11. Experiment design: Reproduce SHA2 II=8 closure ON/OFF (5 repeats), near_star-24 (II=5), connected near_star-24 (II=5), 7 author kernels, scale_24, long_preservation-24, register_pressure, and connected hub-chain/multi-hub/shared-consumer/SCC families (node-ID & edge-order permutations).
12. Baselines: Closure OFF, O6 frozen, O6+B.
13. Acceptance criteria: 120/120 brute-force phase-lift crosscheck PASS, >=50 A0/A1 bounded oracle crosscheck 0 mismatches, all feasible witnesses pass strict_ra_validator / stage6_validator.
14. Adversarial tests: Multiple recurrence distances, temporal inconsistency, disconnected components, directed topology, isolated PE, RA coloring failure, deadline interruption, non-contiguous node IDs.
15. Deliverables: Proof, research & generalization reports in Vietnamese + results_b3p.json + verified /tmp/night_wp02.bundle.
16. Stop conditions: Use ponytail; never modify historical dirs or start VM.
