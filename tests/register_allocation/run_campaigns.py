"""Reproducible verification campaigns for Stage 3 RA audit (RA-06, RA-10, RA-11, RA-12, RA-15).

Writes machine-readable JSON evidence to ``docs/03_register_allocation/evidence/``.
Run with: ``SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m tests.register_allocation.run_campaigns``
"""

from itertools import combinations, product
import json
from pathlib import Path
import random
import time

from src import register_allocator as learn_ra
from src import register_allocator_verified as vra
from src.cgra_fixed_ii_verified import solve_fixed_ii
from tests.register_allocation.official_adapter import (
    get_pinned_official_dir,
    run_learning_ra,
    run_official_ra_subprocess,
    run_original_ra,
    run_verified_ra,
)
from tests.register_allocation.oracles import (
    coloring_bruteforce_oracle,
    coloring_sat_oracle,
    is_valid_coloring,
    periodic_intervals_overlap_unfolded,
    ra_bruteforce_oracle,
    ra_z3_constraint_oracle,
)
from tests.register_allocation.simulator import HardwareModel, simulate_allocation

EVIDENCE_DIR = Path("docs/03_register_allocation/evidence")


def run_coloring_exhaustive_n6():
    """Verify all 33,868 simple graphs (n=0..6) across budgets 0..n."""
    t0 = time.monotonic()
    by_n = {}
    total_graphs = 0
    total_checks = 0
    mismatches = 0
    for n in range(0, 7):
        t_n = time.monotonic()
        pairs = list(combinations(range(n), 2))
        g_count = 0
        c_count = 0
        for mask in range(1 << len(pairs)):
            g = {u: set() for u in range(n)}
            for idx, (u, v) in enumerate(pairs):
                if (mask >> idx) & 1:
                    g[u].add(v)
                    g[v].add(u)
            g_count += 1
            for r in range(n + 1):
                v_res = vra.color_interference_graph(g, r)
                sat_res = coloring_sat_oracle(g, r)
                l_res = learn_ra.allocate_registers(g, r)
                v_sat = v_res["status"] == vra.STATUS_PROVEN_FEASIBLE
                s_sat = sat_res is not None
                l_sat = l_res is not None
                if not (v_sat == s_sat == l_sat):
                    mismatches += 1
                if v_sat:
                    assert is_valid_coloring(g, v_res["coloring"], r)
                    assert is_valid_coloring(g, l_res, r)
                if n <= 4:
                    bf_res = coloring_bruteforce_oracle(g, r)
                    assert (bf_res is not None) == v_sat
                c_count += 1
        by_n[str(n)] = {
            "graphs": g_count,
            "budget_checks": c_count,
            "elapsed_s": round(time.monotonic() - t_n, 3),
        }
        total_graphs += g_count
        total_checks += c_count

    return {
        "campaign": "exhaustive_graph_coloring_n0_to_n6",
        "total_graphs": total_graphs,
        "total_budget_checks": total_checks,
        "mismatches": mismatches,
        "by_n": by_n,
        "total_elapsed_s": round(time.monotonic() - t0, 3),
    }


def _valid_1pe_edges(cycles):
    """Return all valid directed edges (u, v, dist) for sorted distinct cycles on 1 PE."""
    n = len(cycles)
    edges = []
    for u in range(n):
        for v in range(n):
            dist = 0 if cycles[v] > cycles[u] else 1
            edges.append((u, v, dist))
    return edges


def _is_valid_cross_pe_edge(mapping, II, u, v, dist):
    pe_s, cs, _ = mapping[u]
    pe_d, cd, _ = mapping[v]
    delta = (cd - cs) if cd > cs else (cd - cs + II)
    if pe_s == pe_d:
        return True
    for k in range(1, delta):
        cyc = (cs + k) % II
        if any(p == pe_s and c == cyc for p, c, _ in mapping.values()):
            return False
    return True


def run_bounded_exhaustive_e2e():
    """Bounded exhaustive end-to-end verification on 1-PE and 2-PE domains."""
    t0 = time.monotonic()

    # Domain 1: 1 PE, II=1..4, N=1..3 all edge sets; N=4 up to 4 edges
    d1_candidates = 0
    d1_valid = 0
    d1_comparisons = 0
    d1_stats = {
        "verified_vs_oracle_mismatch": 0,
        "learning_vs_oracle_mismatch": 0,
        "orig_false_positive": 0,
        "orig_false_negative": 0,
        "orig_exit0_on_feasible": 0,
        "orig_exit0_same_cycle": 0,
        "sim_failures_verified": 0,
        "sim_failures_orig": 0,
    }
    d1_first_ce = {}

    for II in range(1, 5):
        for n in range(1, min(II, 4) + 1):
            for cyc_tuple in combinations(range(II), n):
                nodes = list(range(n))
                mapping = {i: (0, cyc_tuple[i], 0) for i in nodes}
                cand_edges = _valid_1pe_edges(cyc_tuple)
                max_e = len(cand_edges) if n <= 3 else 4
                for r_len in range(0, max_e + 1):
                    for edges_tuple in combinations(cand_edges, r_len):
                        d1_candidates += 1
                        d1_valid += 1
                        edges = list(edges_tuple)
                        for reg_count in range(0, 4):
                            d1_comparisons += 1
                            z3r = ra_z3_constraint_oracle(nodes, edges, {0: set()}, II, reg_count, mapping)
                            assert z3r["status"] in ("PROVEN_FEASIBLE", "PROVEN_INFEASIBLE")
                            vr = run_verified_ra(mapping, edges, II, reg_count, nodes=nodes, connections={0: set()})
                            lr = run_learning_ra(mapping, edges, II, reg_count)
                            assert vr["success"] == z3r["feasible"]
                            assert vr["proven_feasible"] == z3r["feasible"]
                            assert (lr["status"] == "SAT") == z3r["feasible"]
                            if vr["success"]:
                                sim_v = simulate_allocation(
                                    nodes, edges, {0: set()}, II, reg_count, mapping,
                                    vr["assignments"], producer_outregs=vr["outregs"],
                                )
                                if not sim_v.valid_steady_state:
                                    d1_stats["sim_failures_verified"] += 1
                            # Check Original RA
                            orig = run_original_ra(mapping, edges, II, reg_count, cols=1, rows=1)
                            if orig["status"] == "EXIT_0":
                                if any(mapping[u][1] == mapping[v][1] for u, v, _ in edges):
                                    d1_stats["orig_exit0_same_cycle"] += 1
                                elif z3r["feasible"]:
                                    d1_stats["orig_exit0_on_feasible"] += 1
                                    d1_stats["orig_false_negative"] += 1
                                    d1_first_ce.setdefault("orig_fn", {"II": II, "mapping": mapping, "edges": edges, "R": reg_count})
                            elif orig["status"] == "SAT":
                                sim_o = simulate_allocation(
                                    nodes, edges, {0: set()}, II, reg_count, mapping,
                                    orig["assignments"], producer_outregs=orig["outregs"],
                                )
                                if not sim_o.valid_steady_state:
                                    d1_stats["sim_failures_orig"] += 1
                                    d1_stats["orig_false_positive"] += 1
                                    d1_first_ce.setdefault("orig_fp", {
                                        "II": II, "mapping": mapping, "edges": edges, "R": reg_count,
                                        "errors": sim_o.errors[:2],
                                    })

    # Domain 2: 2 PEs (0 <-> 1), II=1..3, N=2..3 ops, up to 3 edges, all three hardware contracts
    d2_valid = 0
    d2_comparisons = 0
    d2_stats = {
        "always_write_or": {
            "verified_vs_z3_mismatch": 0,
            "verified_vs_bf_mismatch": 0,
            "bf_vs_z3_mismatch": 0,
            "z3_unknown": 0,
            "sim_fail_verified": 0,
            "learning_mismatch": 0,
        },
        "single_destination_conservative": {
            "feasible": 0,
            "conservative_rejections": 0,
            "proven_infeasible": 0,
            "soundness_fail_against_general_isa": 0,
            "proven_infeasible_when_general_feasible": 0,
            "conservative_reject_when_general_feasible": 0,
        },
        "single_destination_general": {
            "feasible": 0,
            "proven_infeasible": 0,
            "verified_vs_z3_mismatch": 0,
            "verified_vs_bf_mismatch": 0,
            "bf_vs_z3_mismatch": 0,
            "z3_unknown": 0,
            "sim_fail_verified": 0,
            "learning_false_positive_isa": 0,
        },
    }
    d2_conservative_examples = []
    conns2 = {0: {1}, 1: {0}}
    for II in range(1, 4):
        slots = [(pe, cyc) for pe in (0, 1) for cyc in range(II)]
        for n in (2, 3):
            if n > len(slots):
                continue
            nodes = list(range(n))
            for place_tuple in combinations(slots, n):
                mapping = {i: (place_tuple[i][0], place_tuple[i][1], 0) for i in nodes}
                cand_edges = []
                for u in nodes:
                    for v in nodes:
                        cs, cd = mapping[u][1], mapping[v][1]
                        dist = 0 if cd > cs else 1
                        if _is_valid_cross_pe_edge(mapping, II, u, v, dist):
                            cand_edges.append((u, v, dist))
                for r_len in range(1, min(3, len(cand_edges)) + 1):
                    for edges_tuple in combinations(cand_edges, r_len):
                        d2_valid += 1
                        edges = list(edges_tuple)
                        for reg_count in range(0, 3):
                            d2_comparisons += 1
                            # Mode 1: M_abstract (always_write_or)
                            hw_abs = HardwareModel(output_write_mode="always_write_or")
                            z3_abs = ra_z3_constraint_oracle(nodes, edges, conns2, II, reg_count, mapping, hw=hw_abs)
                            bf_abs = ra_bruteforce_oracle(nodes, edges, conns2, II, reg_count, mapping, hw=hw_abs)
                            vr_abs = run_verified_ra(mapping, edges, II, reg_count, nodes=nodes, connections=conns2)
                            lr = run_learning_ra(mapping, edges, II, reg_count)
                            if z3_abs["status"] == "UNKNOWN":
                                d2_stats["always_write_or"]["z3_unknown"] += 1
                            if bf_abs["feasible"] != z3_abs["feasible"]:
                                d2_stats["always_write_or"]["bf_vs_z3_mismatch"] += 1
                            if bool(vr_abs["proven_feasible"]) != z3_abs["feasible"]:
                                d2_stats["always_write_or"]["verified_vs_z3_mismatch"] += 1
                            if bool(vr_abs["proven_feasible"]) != bf_abs["feasible"]:
                                d2_stats["always_write_or"]["verified_vs_bf_mismatch"] += 1
                            if (lr["status"] == "SAT") != z3_abs["feasible"]:
                                d2_stats["always_write_or"]["learning_mismatch"] += 1
                            if vr_abs["proven_feasible"]:
                                sim = simulate_allocation(
                                    nodes, edges, conns2, II, reg_count, mapping,
                                    vr_abs["assignments"], producer_outregs=vr_abs["outregs"], hw=hw_abs,
                                )
                                if not sim.valid_steady_state:
                                    d2_stats["always_write_or"]["sim_fail_verified"] += 1

                            # Mode 2 & 3: single_destination (M_isa_conservative vs exact M_isa_general)
                            hw_gen = HardwareModel(output_write_mode="single_destination")
                            z3_gen = ra_z3_constraint_oracle(nodes, edges, conns2, II, reg_count, mapping, hw=hw_gen)
                            bf_gen = ra_bruteforce_oracle(nodes, edges, conns2, II, reg_count, mapping, hw=hw_gen)
                            vr_cons = run_verified_ra(
                                mapping, edges, II, reg_count, nodes=nodes, connections=conns2,
                                hw=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=False),
                            )
                            vr_gen = run_verified_ra(
                                mapping, edges, II, reg_count, nodes=nodes, connections=conns2,
                                hw=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
                            )
                            if vr_cons["status"] == vra.STATUS_PROVEN_FEASIBLE:
                                d2_stats["single_destination_conservative"]["feasible"] += 1
                            elif vr_cons["status"] == vra.STATUS_CONSERVATIVE_REJECT:
                                d2_stats["single_destination_conservative"]["conservative_rejections"] += 1
                            else:
                                d2_stats["single_destination_conservative"]["proven_infeasible"] += 1
                                if z3_gen["feasible"]:
                                    d2_stats["single_destination_conservative"]["proven_infeasible_when_general_feasible"] += 1

                            if z3_gen["status"] == "UNKNOWN":
                                d2_stats["single_destination_general"]["z3_unknown"] += 1
                            if bf_gen["feasible"] != z3_gen["feasible"]:
                                d2_stats["single_destination_general"]["bf_vs_z3_mismatch"] += 1
                            if bool(vr_gen["proven_feasible"]) != z3_gen["feasible"]:
                                d2_stats["single_destination_general"]["verified_vs_z3_mismatch"] += 1
                            if bool(vr_gen["proven_feasible"]) != bf_gen["feasible"]:
                                d2_stats["single_destination_general"]["verified_vs_bf_mismatch"] += 1
                            if vr_gen["proven_feasible"]:
                                d2_stats["single_destination_general"]["feasible"] += 1
                                sim_gen = simulate_allocation(
                                    nodes, edges, conns2, II, reg_count, mapping,
                                    vr_gen["assignments"], producer_outregs=vr_gen["outregs"], hw=hw_gen,
                                )
                                if not sim_gen.valid_steady_state:
                                    d2_stats["single_destination_general"]["sim_fail_verified"] += 1
                            else:
                                d2_stats["single_destination_general"]["proven_infeasible"] += 1

                            if vr_cons["proven_feasible"]:
                                sim_c_on_g = simulate_allocation(
                                    nodes, edges, conns2, II, reg_count, mapping,
                                    vr_cons["assignments"], producer_outregs=vr_cons["outregs"], hw=hw_gen,
                                )
                                if not sim_c_on_g.valid_steady_state:
                                    d2_stats["single_destination_conservative"]["soundness_fail_against_general_isa"] += 1
                            elif vr_cons["status"] == vra.STATUS_CONSERVATIVE_REJECT and z3_gen["feasible"]:
                                d2_stats["single_destination_conservative"]["conservative_reject_when_general_feasible"] += 1
                                if len(d2_conservative_examples) < 5:
                                    d2_conservative_examples.append({
                                        "II": II, "R": reg_count, "mapping": mapping, "edges": edges,
                                        "vr_gen_outregs": vr_gen["outregs"],
                                        "vr_cons_status": vr_cons["status"],
                                    })

                            if lr["status"] == "SAT":
                                sim_l_isa = simulate_allocation(
                                    nodes, edges, conns2, II, reg_count, mapping,
                                    lr["assignments"], producer_outregs=lr["outregs"], hw=hw_gen,
                                )
                                if not sim_l_isa.valid_steady_state:
                                    d2_stats["single_destination_general"]["learning_false_positive_isa"] += 1

    return {
        "campaign": "bounded_exhaustive_e2e",
        "domain1_1pe": {
            "candidates": d1_candidates,
            "valid_mappings": d1_valid,
            "comparisons": d1_comparisons,
            "stats": d1_stats,
            "first_counterexamples": d1_first_ce,
        },
        "domain2_2pe": {
            "valid_mappings": d2_valid,
            "comparisons": d2_comparisons,
            "stats": d2_stats,
            "conservative_gap_examples": d2_conservative_examples,
        },
        "elapsed_s": round(time.monotonic() - t0, 3),
    }


def _grid_connections(rows, cols, torus=True):
    conns = {}
    for r in range(rows):
        for c in range(cols):
            pe = r * cols + c
            nbrs = set()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if torus:
                    nr %= rows
                    nc %= cols
                    nbrs.add(nr * cols + nc)
                elif 0 <= nr < rows and 0 <= nc < cols:
                    nbrs.add(nr * cols + nc)
            nbrs.discard(pe)
            conns[pe] = nbrs
    return conns


def run_fuzz_campaigns():
    """Randomized fuzzing campaigns meeting Section 17 targets (10k + 10k + 5k)."""
    t0 = time.monotonic()

    # 1. 10,000 randomized OR / lifetime / periodic overlap cases (seed=20260301)
    rng1 = random.Random(20260301)
    overlap_mismatches = 0
    for _ in range(10000):
        II = rng1.randint(1, 12)
        sa = rng1.randint(0, II - 1)
        sb = rng1.randint(0, II - 1)
        la = rng1.randint(1, II)
        lb = rng1.randint(1, II)
        shift_a = rng1.choice([-2 * II, -II, 0, II, 2 * II])
        shift_b = rng1.choice([-2 * II, -II, 0, II, 2 * II])
        a = (sa + shift_a, sa + shift_a + la)
        b = (sb + shift_b, sb + shift_b + lb)
        for rw in ("read_before_write", "write_before_read"):
            v = vra.is_overlap(a, b, II, rw_order=rw)
            o = periodic_intervals_overlap_unfolded(a, b, II, rw_order=rw)
            if v != o:
                overlap_mismatches += 1

    # 2. 10,000 randomized graph coloring cases (seed=20260302)
    rng2 = random.Random(20260302)
    coloring_mismatches = 0
    for _ in range(10000):
        n = rng2.randint(0, 8)
        p = rng2.uniform(0.1, 0.85)
        g = {u: set() for u in range(n)}
        for u in range(n):
            for v in range(u + 1, n):
                if rng2.random() < p:
                    g[u].add(v)
                    g[v].add(u)
        budget = rng2.randint(0, max(1, n))
        vr = vra.color_interference_graph(g, budget)
        sr = coloring_sat_oracle(g, budget)
        lr = learn_ra.allocate_registers(g, budget)
        v_sat = vr["status"] == vra.STATUS_PROVEN_FEASIBLE
        if not (v_sat == (sr is not None) == (lr is not None)):
            coloring_mismatches += 1
        if v_sat:
            assert is_valid_coloring(g, vr["coloring"], budget)

    # 3. 5,000 randomized valid end-to-end mappings (seed=20260303)
    rng3 = random.Random(20260303)
    e2e_mismatches = 0
    e2e_sim_failures = 0
    e2e_orig_fp = 0
    e2e_orig_fn = 0
    e2e_feasible = 0
    e2e_infeasible = 0
    for _ in range(5000):
        rows, cols = rng3.choice([(1, 1), (1, 2), (2, 2), (3, 3)])
        conns = _grid_connections(rows, cols, torus=True)
        II = rng3.randint(1, 8)
        n_pes = rows * cols
        max_nodes = min(II * n_pes, 10)
        n_nodes = rng3.randint(1, max_nodes)
        all_slots = [(pe, c) for pe in range(n_pes) for c in range(II)]
        chosen_slots = rng3.sample(all_slots, n_nodes)
        nodes = list(range(n_nodes))
        # Assign random base times consistent with slots (via reverse folding with random iterations)
        mapping = {}
        for idx, (pe, c) in enumerate(chosen_slots):
            it = rng3.randint(0, 2)
            mapping[idx] = (pe, c, it)

        # Build valid random edges respecting connectivity, [1, II] delay, and Z^2
        # Reverse delay = (it_s - it_d + d)*II + c_d - c_s in [1, II]
        # So d = it_d - it_s + (0 if c_d > c_s else 1) (require d >= 0)
        cand_edges = []
        for u in nodes:
            pe_s, cs, its = mapping[u]
            for v in nodes:
                pe_d, cd, itd = mapping[v]
                if pe_s != pe_d and pe_d not in conns[pe_s]:
                    continue
                d = itd - its + (0 if cd > cs else 1)
                if d < 0:
                    continue
                if not _is_valid_cross_pe_edge(mapping, II, u, v, d):
                    continue
                cand_edges.append((u, v, d))
        n_edges = rng3.randint(0, min(len(cand_edges), 10))
        edges = rng3.sample(cand_edges, n_edges)
        reg_count = rng3.randint(0, 4)

        vr = run_verified_ra(mapping, edges, II, reg_count, nodes=nodes, connections=conns)
        z3r = ra_z3_constraint_oracle(nodes, edges, conns, II, reg_count, mapping)
        if vr["success"] != z3r["feasible"]:
            e2e_mismatches += 1
        if vr["success"]:
            e2e_feasible += 1
            sim = simulate_allocation(
                nodes, edges, conns, II, reg_count, mapping,
                vr["assignments"], producer_outregs=vr["outregs"],
            )
            if not sim.valid_steady_state:
                e2e_sim_failures += 1
        else:
            e2e_infeasible += 1

        # Compare original RA on same inputs
        orig = run_original_ra(mapping, edges, II, reg_count, cols=cols, rows=rows)
        if orig["status"] == "EXIT_0":
            if z3r["feasible"] and not any(mapping[u][1] == mapping[v][1] and mapping[u][0] == mapping[v][0] for u, v, _ in edges):
                e2e_orig_fn += 1
        elif orig["status"] == "SAT":
            sim_o = simulate_allocation(
                nodes, edges, conns, II, reg_count, mapping,
                orig["assignments"], producer_outregs=orig["outregs"],
            )
            if not sim_o.valid_steady_state:
                e2e_orig_fp += 1

    return {
        "campaign": "randomized_fuzzing",
        "overlap_fuzz": {"cases": 10000, "seed": 20260301, "mismatches": overlap_mismatches},
        "coloring_fuzz": {"cases": 10000, "seed": 20260302, "mismatches": coloring_mismatches},
        "e2e_fuzz": {
            "cases": 5000,
            "seed": 20260303,
            "feasible": e2e_feasible,
            "infeasible": e2e_infeasible,
            "verified_vs_oracle_mismatches": e2e_mismatches,
            "verified_sim_failures": e2e_sim_failures,
            "orig_false_positives_sim_fail": e2e_orig_fp,
            "orig_false_negatives_exit0": e2e_orig_fn,
        },
        "elapsed_s": round(time.monotonic() - t0, 3),
    }


def run_performance_characterization():
    """Measure runtime scaling across node count, density, II, and register pressure (RA-15)."""
    results = []
    rng = random.Random(20260315)
    for label, n_nodes, edge_prob, II, reg_count in [
        ("sparse_10", 10, 0.15, 12, 4),
        ("dense_10", 10, 0.6, 12, 4),
        ("sparse_20", 20, 0.15, 22, 4),
        ("dense_20", 20, 0.5, 22, 4),
        ("large_40_1pe", 40, 0.2, 42, 6),
        ("multi_pe_3x3_36", 36, 0.25, 6, 4),
        ("hard_unsat_k8_r7", 8, 1.0, 16, 7),
    ]:
        if label == "hard_unsat_k8_r7":
            # Build K8 interference graph directly to stress coloring
            g = {u: set(range(8)) - {u} for u in range(8)}
            t0 = time.monotonic()
            c_res = vra.color_interference_graph(g, 7, timeout_seconds=5.0)
            results.append({
                "case": label,
                "status": c_res["status"],
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 3),
            })
            continue

        if label == "multi_pe_3x3_36":
            conns = _grid_connections(3, 3, torus=True)
            slots = [(pe, c) for pe in range(9) for c in range(II)]
        else:
            conns = {0: set()}
            slots = [(0, c) for c in range(II)]

        chosen = slots[:n_nodes]
        mapping = {i: (pe, c, 0) for i, (pe, c) in enumerate(chosen)}
        edges = []
        for u in range(n_nodes):
            pe_s, cs, _ = mapping[u]
            for v in range(u + 1, n_nodes):
                pe_d, cd, _ = mapping[v]
                if pe_s == pe_d and rng.random() < edge_prob:
                    d = 0 if cd > cs else 1
                    edges.append((u, v, d))
        t0 = time.monotonic()
        res = vra.register_allocation(
            mapping, edges, II, reg_count, connections=conns, timeout_seconds=5.0
        )
        results.append({
            "case": label,
            "nodes": n_nodes,
            "edges": len(edges),
            "II": II,
            "R": reg_count,
            "status": res["status"],
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 3),
        })
    return {"campaign": "performance_characterization", "cases": results}


def main():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    summary = {}

    print("Running exhaustive coloring n=0..6...")
    c_res = run_coloring_exhaustive_n6()
    (EVIDENCE_DIR / "exhaustive_coloring_n0_to_n6.json").write_text(json.dumps(c_res, indent=2))
    print("  Coloring done:", c_res["total_graphs"], "graphs,", c_res["total_budget_checks"], "checks, mismatches:", c_res["mismatches"])

    print("Running bounded exhaustive E2E...")
    e_res = run_bounded_exhaustive_e2e()
    (EVIDENCE_DIR / "bounded_exhaustive_e2e.json").write_text(json.dumps(e_res, indent=2))
    print("  E2E done:", e_res["domain1_1pe"]["comparisons"], "1PE +", e_res["domain2_2pe"]["comparisons"], "2PE comparisons")
    print("  Domain 1 stats:", e_res["domain1_1pe"]["stats"])
    print("  Domain 2 stats:", e_res["domain2_2pe"]["stats"])

    print("Running fuzzing campaigns (10k + 10k + 5k)...")
    f_res = run_fuzz_campaigns()
    (EVIDENCE_DIR / "fuzz_campaigns.json").write_text(json.dumps(f_res, indent=2))
    print("  Fuzz done:", f_res)

    print("Running performance characterization...")
    p_res = run_performance_characterization()
    (EVIDENCE_DIR / "performance_characterization.json").write_text(json.dumps(p_res, indent=2))
    print("  Perf done:", p_res)


if __name__ == "__main__":
    main()
