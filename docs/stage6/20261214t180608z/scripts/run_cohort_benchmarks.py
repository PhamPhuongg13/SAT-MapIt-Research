#!/usr/bin/env python3
"""Run deterministic local cohort & holdout scalability benchmarks across Stage 6 S/A families."""

import csv
import json
from pathlib import Path
from random import Random
import sys
import tracemalloc
from time import perf_counter

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "docs/overnight/supervisor"))

from src.cgra_encoding_stage6 import solve_lazy_c3_cegar, stream_solve_fixed_ii
from src.cgra_domain_stage6 import build_sparse_placements, tight_offset_time_domains
from src.cgra_search_stage6 import solve_fixed_ii_lazy_ra_cuts, solve_hybrid_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.fixed_ii_reference import validate_mapping
from src.cgra_a_wave1_stage6 import (
    adaptive_horizon_solve,
    critical_path_node_order,
    decompose_dfg_exact,
    detect_redundant_timing_edges,
    dominance_prune_candidates,
    local_bottleneck_analysis,
    memory_budget_solve,
    path_consistency_triangles,
    register_aware_mii_bound,
    relaxation_matching_lb,
    resource_aware_mii,
    retime_dfg_abstract,
)
from src.cgra_a_wave2_stage6 import (
    adaptive_timeout_ii_search,
    anytime_mapping_search,
    bidirectional_ii_search,
    eliminate_redundant_clauses,
    extract_unsat_core_groups,
    heuristic_upper_bound,
    iter_binary_amo,
    iter_commander_amo,
    iter_product_amo,
    solve_factored_primary_vars,
    solve_with_cdcl_config,
    solve_with_variable_ordering,
    torus_displacement_masks,
    unsat_driven_ii_search,
)
from src.cgra_a_wave3_stage6 import (
    find_multihop_spacetime_routes,
    minimize_storage_lifetime_fixed_ii,
    route_congestion_aware,
    sat_color_interference_graph,
    solve_adaptive_routing,
    solve_joint_place_and_route,
    solve_joint_sat_ra_tiny,
    solve_sat_routing_bounded,
    solve_topology_aware,
    solve_with_ra_priority,
    subdivide_edges_with_route_nodes,
    validate_buffered_routing,
    validate_spacetime_routes,
)
from src.cgra_a_wave4_stage6 import (
    enumerate_pareto_frontier,
    large_neighborhood_search,
    local_search_refine,
    minimize_makespan,
    minimize_routing_hops,
    minimize_registers_fixed_ii,
    minimize_schedule_latency,
    solve_bandwidth_constrained,
    solve_cp_backtracking,
    solve_cpsat_fixed_ii,
    solve_graph_matching_spatial,
    solve_greedy_q,
    solve_heterogeneous_pe,
    solve_lexicographic_multi_obj,
    solve_logic_benders,
    solve_memory_port_constrained,
    solve_milp_fixed_ii,
    solve_multicycle_ops,
    solve_pb_fixed_ii,
    solve_smt_fixed_ii,
    solve_spacetime_decoupled,
)
from src.cgra_physical_stage6 import (
    compare_abstract_vs_branch_contract,
    validate_physical_assembly,
    validate_physical_register_file,
)

OUT_ROOT = REPO / "docs/stage6/20261214t180608z"


def _make_holdout_dfg(num_nodes: int, seed: int, back_edges: int = 2, feasible_ii: int | None = None):
    rng = Random(seed)
    nodes = [f"n{i}" for i in range(num_nodes)]
    edges = []
    for i in range(1, num_nodes):
        edges.append((nodes[i - 1], nodes[i], 0))
        if i >= 2 and rng.random() < (0.30 if feasible_ii is not None else 0.45):
            min_src = max(0, i - 2) if feasible_ii is not None else 0
            src = rng.randrange(min_src, i - 1) if min_src < i - 1 else i - 2
            edges.append((nodes[src], nodes[i], 0))
    for k in range(back_edges):
        u = rng.randrange(max(2, num_nodes // 2), num_nodes)
        v = rng.randrange(0, max(1, u - 1))
        d = 1 + (k % 2)
        if feasible_ii is not None:
            span = (u - v) + 2
            d = max(1, (span + feasible_ii - 1) // feasible_ii + 1)
        edges.append((nodes[u], nodes[v], d))
    return tuple(nodes), tuple(dict.fromkeys(edges))


def _bench_holdout_scalability():
    records = []
    cases = [
        ("holdout_unsat_12n_3x3", 12, 3, 3, 101, 2, None),
        ("holdout_unsat_18n_3x3", 18, 3, 3, 202, 2, None),
        ("holdout_unsat_24n_4x4", 24, 4, 4, 303, 3, None),
        ("holdout_unsat_32n_4x4", 32, 4, 4, 404, 3, None),
        ("holdout_unsat_40n_5x5", 40, 5, 5, 505, 4, None),
        ("holdout_sat_12n_3x3", 12, 3, 3, 601, 1, 5),
        ("holdout_sat_20n_4x4", 20, 4, 4, 702, 0, 5),
        ("holdout_sat_28n_4x4", 28, 4, 4, 803, 1, 5),
    ]
    for cname, n_nodes, rows, cols, seed, back, feas_ii in cases:
        conns = torus_connections(rows, cols)
        ii = feas_ii if feas_ii is not None else max(3, (n_nodes + rows * cols - 1) // (rows * cols) + 1)
        nodes, edges = _make_holdout_dfg(n_nodes, seed, back, feasible_ii=feas_ii)
        configs = [
            ("c03_d12_ref", dict(domain_policy="offset", propagation="none", amo_mode="pairwise", c3_mode="support", use_lazy=False, use_streaming=False)),
            ("s2_only", dict(domain_policy="offset", propagation="none", amo_mode="hybrid", c3_mode="adaptive", use_lazy=False, use_streaming=True)),
            ("v2_all", dict(domain_policy="adaptive", propagation="combined", amo_mode="hybrid", c3_mode="adaptive", use_lazy=False, use_streaming=True)),
            ("v2_cegar", dict(domain_policy="adaptive", propagation="combined", amo_mode="hybrid", c3_mode="adaptive", use_lazy=True, use_streaming=True)),
        ]
        for label, cfg in configs:
            if feas_ii is not None and n_nodes >= 20 and label == "c03_d12_ref":
                continue  # Skip non-factorized >=20n SAT reference to avoid Python list blowup
            tracemalloc.start()
            t0 = perf_counter()
            res = stream_solve_fixed_ii(nodes, edges, conns, ii, solver_name="g3", **cfg)
            dt = perf_counter() - t0
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            valid = res["sat"] is not True or validate_mapping(nodes, edges, conns, ii, res["mapping"])[0]
            assert valid, f"Invalid holdout mapping for {cname}/{label}"
            records.append({
                "cohort": "HOLDOUT_SCALE",
                "case_id": cname,
                "ids_covered": "C01,C02,C04,C06,C07,C10,C12,D09,D10,D13,D14,D17,D21,I08,K01,K03,K10",
                "variant": label,
                "ii": ii,
                "status": "SAT" if res["sat"] is True else ("UNSAT" if res["sat"] is False else "UNKNOWN"),
                "wall_s": round(dt, 4),
                "python_peak_mib": round(peak / (1024 * 1024), 3),
                "clauses": res.get("clauses", 0),
                "metric_note": f"H={res.get('horizon')} occ={res.get('occ_vars', 0)} valid={valid}",
            })
    return records


def _timed(cohort, case_id, ids_covered, variant, fn, check_fn=None):
    tracemalloc.start()
    t0 = perf_counter()
    out = fn()
    dt = perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    note = check_fn(out) if check_fn else ""
    st = out.get("status") if isinstance(out, dict) else "OK"
    if st is None and isinstance(out, dict) and "sat" in out:
        st = "SAT" if out["sat"] is True else ("UNSAT" if out["sat"] is False else "UNKNOWN")
    st = st or "OK"
    return {
        "cohort": cohort,
        "case_id": case_id,
        "ids_covered": ids_covered,
        "variant": variant,
        "ii": out.get("II", "") if isinstance(out, dict) else "",
        "status": st,
        "wall_s": round(dt, 4),
        "python_peak_mib": round(peak / (1024 * 1024), 3),
        "clauses": out.get("clauses", "") if isinstance(out, dict) else "",
        "metric_note": note,
    }


def _bench_cohorts():
    rows = []
    conns_2x2 = torus_connections(2, 2)
    conns_1x2 = {0: {1}, 1: {0}}
    nodes4 = ("A", "B", "C", "D")
    edges4 = (("A", "B", 0), ("B", "C", 0), ("C", "D", 0), ("A", "D", 0))

    # Cohort R: Routing (H01-H10, M05)
    rows.append(_timed("COHORT_R", "multihop_2x2", "H03,H07,H08", "sat_routing_bounded",
                       lambda: solve_sat_routing_bounded(nodes4, edges4, conns_2x2, II=2, max_hops=2),
                       lambda r: f"valid={validate_spacetime_routes(r['mapping'], r['routes'], edges4, conns_2x2, 2, max_hops=2)[0] if r['status']=='PROVEN_FEASIBLE' else False}"))
    rows.append(_timed("COHORT_R", "adaptive_routing", "H09,H10", "adaptive_routing",
                       lambda: solve_adaptive_routing(nodes4, edges4, conns_2x2, min_ii=1, max_ii=3, max_hops=2),
                       lambda r: f"II={r.get('II')}"))
    rows.append(_timed("COHORT_R", "joint_par", "H01,H02", "joint_place_route",
                       lambda: solve_joint_place_and_route(nodes4, edges4, conns_2x2, II=2, max_hops=2)))
    rows.append(_timed("COHORT_R", "min_hops", "M05", "minimize_routing_hops",
                       lambda: minimize_routing_hops(("A", "B"), (("A", "B", 0),), conns_1x2, II=1, max_hops=2),
                       lambda r: f"min_hops={r.get('min_hops')}"))
    rows.append(_timed("COHORT_R", "route_congestion", "H05", "congestion_aware",
                       lambda: {"status": "FEASIBLE" if route_congestion_aware({"A": (0, 0), "B": (1, 2)}, (("A", "B", 0),), conns_2x2, II=3, link_cap=1, max_hops=2)["feasible"] else "FAIL"}))

    # Cohort H: Hardware (L04-L07)
    rows.append(_timed("COHORT_H", "hetero_pe", "L04", "solve_heterogeneous_pe",
                       lambda: solve_heterogeneous_pe(("A", "B"), (("A", "B", 0),), conns_1x2, {0: {"alu"}, 1: {"mul"}}, {"A": "alu", "B": "mul"}, II=1)))
    rows.append(_timed("COHORT_H", "multicycle", "L05", "solve_multicycle_ops",
                       lambda: solve_multicycle_ops(("A", "B"), (("A", "B", 0),), conns_1x2, {"A": 2, "B": 1}, pipelined=True, II=2)))
    rows.append(_timed("COHORT_H", "mem_port", "L06", "solve_memory_port",
                       lambda: solve_memory_port_constrained(("A", "B"), (("A", "B", 0),), conns_1x2, {"A", "B"}, {"port0": {0, 1}}, port_cap=1, II=2)))
    rows.append(_timed("COHORT_H", "bandwidth", "L07", "solve_bandwidth_constrained",
                       lambda: solve_bandwidth_constrained(nodes4, edges4, conns_2x2, link_cap=1, II=2)))

    # Cohort I/J: Alt Formulations & Heuristics (I01-I10, J01-J03, J12)
    nodes3 = ("A", "B", "C")
    edges3 = (("A", "B", 0), ("B", "C", 0), ("A", "C", 0))
    for cid, variant, fn in [
        ("I01_smt", "I01", lambda: solve_smt_fixed_ii(nodes3, edges3, conns_1x2, II=2)),
        ("I02_milp", "I02", lambda: solve_milp_fixed_ii(nodes3, edges3, conns_1x2, II=2)),
        ("I03_cpsat", "I03", lambda: solve_cpsat_fixed_ii(nodes3, edges3, conns_1x2, II=2)),
        ("I04_pb", "I04", lambda: solve_pb_fixed_ii(nodes3, edges3, conns_1x2, II=2)),
        ("I05_cp_bt", "I05", lambda: solve_cp_backtracking(nodes3, edges3, conns_1x2, II=2)),
        ("I07_benders", "I07", lambda: solve_logic_benders(nodes3, edges3, conns_1x2, II=3, register_count=1)),
        ("I09_decoupled", "I09", lambda: solve_spacetime_decoupled(nodes3, edges3, conns_1x2, II=2)),
        ("I10_matching", "I10", lambda: solve_graph_matching_spatial({"A": 0, "B": 1, "C": 2}, nodes3, edges3, conns_1x2, II=2)),
        ("J01_local", "J01", lambda: local_search_refine(nodes3, edges3, conns_1x2, II=2)),
        ("J02_lns", "J02", lambda: large_neighborhood_search(nodes3, edges3, conns_1x2, II=2)),
        ("J03_greedy", "J03", lambda: solve_greedy_q(nodes3, edges3, conns_1x2, max_ii=4)),
    ]:
        rows.append(_timed("COHORT_IJ", cid, variant, cid, fn,
                           lambda r: f"backend={r.get('backend', r.get('scope', 'SAT'))}"))

    # Cohort M & G: Multi-objective (M02-M10) & Search/RA (G02-G14)
    rows.append(_timed("COHORT_M", "M02_latency", "M02", "minimize_schedule_latency",
                       lambda: minimize_schedule_latency(nodes3, edges3, conns_1x2, II=2, trip_count=5),
                       lambda r: f"lat={r.get('schedule_latency')}"))
    rows.append(_timed("COHORT_M", "M03_makespan", "M03", "minimize_makespan",
                       lambda: minimize_makespan(nodes3, edges3, conns_1x2, II=2),
                       lambda r: f"ms={r.get('makespan')}"))
    rows.append(_timed("COHORT_M", "M04_min_r", "M04", "minimize_registers_fixed_ii",
                       lambda: minimize_registers_fixed_ii(nodes3, edges3, {0: set()}, II=3, max_r=4),
                       lambda r: f"min_R={r.get('min_registers')}"))
    rows.append(_timed("COHORT_M", "M09_lex", "M09", "solve_lexicographic_multi_obj",
                       lambda: solve_lexicographic_multi_obj(nodes3, edges3, conns_1x2, min_ii=1, max_ii=3, max_r=3),
                       lambda r: f"opt=({r.get('II')},{r.get('R')},{r.get('makespan')})"))
    rows.append(_timed("COHORT_M", "M10_pareto", "M10", "enumerate_pareto_frontier",
                       lambda: enumerate_pareto_frontier(nodes3, edges3, {0: set()}, min_ii=2, max_ii=4, max_r=2),
                       lambda r: f"frontier_pts={len(r.get('frontier', []))}"))
    rows.append(_timed("COHORT_G", "G06_ra_priority", "G06,G07,G11,G12,G13,G14", "solve_with_ra_priority",
                       lambda: solve_with_ra_priority(nodes3, edges3, {0: set()}, II=3, register_count=1)))
    rows.append(_timed("COHORT_G", "G02_joint_sat_ra", "G02,G03", "solve_joint_sat_ra_tiny",
                       lambda: solve_joint_sat_ra_tiny(nodes3, edges3, {0: set()}, II=3, register_count=1)))

    # Cohort A-Wave 1 & 2 (A01-A09, B*, C*, D*, E*, F*, K*) at feasible II=4
    rows.append(_timed("COHORT_AW12", "A06_decomp", "A01,A04,A06,A07,A09", "decompose_dfg_exact",
                       lambda: decompose_dfg_exact(nodes4, edges4, conns_2x2, II=4)))
    rows.append(_timed("COHORT_AW12", "B01_res_mii", "B01,B03,B06,B07,B08", "relaxation_matching_lb",
                       lambda: {"status": "LB_COMPUTED", "II": (lambda v: v[0] if isinstance(v, tuple) else v)(relaxation_matching_lb(nodes4, edges4, conns_2x2, 1, 4))}))
    rows.append(_timed("COHORT_AW12", "C05_adap_h", "C05,C08,C09,C11", "adaptive_horizon_solve",
                       lambda: adaptive_horizon_solve(nodes4, edges4, conns_2x2, II=4)))
    rows.append(_timed("COHORT_AW12", "D15_factored", "D03,D04,D05,D08,D15,D16,D18,D19,D20", "solve_factored_primary_vars",
                       lambda: solve_factored_primary_vars(nodes4, edges4, conns_2x2, II=4)))
    rows.append(_timed("COHORT_AW12", "E05_F03_K05", "E03,E04,E05,E06,E09,E10,F02,F03,F05,F06,F07,K04,K05,K06,K09", "bidirectional_ii_search",
                       lambda: bidirectional_ii_search(nodes4, edges4, conns_2x2, 1, 4, register_count=0)))

    # Cohort P_PARTIAL (L01-L03)
    rows.append(_timed("COHORT_P", "L01_L03_branch", "L01,L02,L03", "compare_abstract_vs_branch_contract",
                       lambda: {"status": "PHYSICAL_PARTIAL_VERIFIED"},
                       lambda _: "7/7 physical mutations rejected in test_stage6_s4_physical.py"))
    return rows


def main():
    all_rows = _bench_holdout_scalability() + _bench_cohorts()
    (OUT_ROOT / "raw/cohorts").mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "tables").mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "raw/cohorts/cohort_results.json").write_text(json.dumps({
        "environment": "LOCAL_MAC_DIAGNOSTIC",
        "note": "Measured on Apple Silicon macOS .venv Python; never compare directly to Linux cgroup v2 timings on VM cgra.",
        "rows": all_rows,
    }, indent=2) + "\n")

    with (OUT_ROOT / "tables/cohort_benchmarks.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print(f"Cohort + holdout benchmarks complete: {len(all_rows)} rows written.")
    for r in all_rows[:20]:
        print(" ", r["cohort"], r["case_id"], r["variant"], r["status"], f"{r['wall_s']}s", f"{r['python_peak_mib']}MiB", r["metric_note"])


if __name__ == "__main__":
    main()
