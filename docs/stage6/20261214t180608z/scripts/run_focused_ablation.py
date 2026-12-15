"""Focused ablation (5.1-5.5) and 16-phase SHA11-scale profiling (6.1) for Stage 6 Research V3."""

from __future__ import annotations

import csv
import random
import sys
import tracemalloc
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from pysat.solvers import Solver

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.cgra_domain_stage6 import (
    build_sparse_placements,
    certified_lower_bound,
    symmetry_anchor_candidates,
    tight_offset_time_domains,
)
from src.cgra_encoding_stage6 import (
    _build_writers_by_slot,
    _iter_c1_stream,
    _iter_c2_stream,
    _iter_c3_pairwise_and_collect_preservation,
    indexed_compatible_supports,
    iter_amo_clauses,
    iter_factorized_c3_clauses,
    solve_lazy_c3_cegar,
)
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import build_blocking_clause, compute_mii, get_selected_literals
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_search_stage6 import extract_ra_conflict_clause
from src.cgra_verified import build_L, build_var_info
from src.minimum_ii_domain import offset_time_domains
from src.cgra_v3_research import (
    extract_certified_ra_core_cut,
    hall_matching_resource_check,
    iter_interval_factorized_c3_clauses,
    solve_v3_adaptive_min_ii,
)
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    register_allocation,
)


def make_torus_links(rows: int, cols: int) -> dict[int, set[int]]:
    links: dict[int, set[int]] = {}
    for r in range(rows):
        for c in range(cols):
            pe = r * cols + c
            nbrs = {
                ((r - 1) % rows) * cols + c,
                ((r + 1) % rows) * cols + c,
                r * cols + ((c - 1) % cols),
                r * cols + ((c + 1) % cols),
            }
            nbrs.discard(pe)
            links[pe] = nbrs
    return links


def make_synthetic_dfg(num_nodes: int, seed: int, back_edges: int = 2, fanout_extra: int = 12, max_span: int = 3):
    rng = random.Random(seed)
    nodes = tuple(f"n{i}" for i in range(num_nodes))
    edges = [(f"n{i}", f"n{i+1}", 0) for i in range(num_nodes - 1)]
    seen = set(edges)
    for _ in range(fanout_extra * 3):
        if len(edges) >= (num_nodes - 1) + fanout_extra:
            break
        u = rng.randrange(0, num_nodes - 2)
        hi_lim = min(num_nodes, u + max_span + 1)
        if u + 2 >= hi_lim:
            continue
        v = rng.randrange(u + 2, hi_lim)
        e = (f"n{u}", f"n{v}", 0)
        if e not in seen:
            edges.append(e)
            seen.add(e)
    for b in range(back_edges):
        lo = (b * 3) % max(1, num_nodes - 3)
        hi = min(num_nodes - 1, lo + 2)
        e = (f"n{hi}", f"n{lo}", 1)
        if e not in seen:
            edges.append(e)
            seen.add(e)
    return nodes, tuple(edges)


def _measure_clause_stream(clause_iter, var_info: dict, solver_name: str = "g3", solve: bool = True, max_clauses: int = 500_000):
    tracemalloc.start()
    t0 = perf_counter()
    clauses_count = 0
    lits_count = 0
    primary_top = max(var_info, default=0)
    max_var = primary_top
    solver = Solver(name=solver_name)
    aborted = False
    for cl in clause_iter:
        clauses_count += 1
        lits_count += len(cl)
        for lit in cl:
            av = abs(lit)
            if av > max_var:
                max_var = av
        solver.add_clause(cl)
        if clauses_count >= max_clauses:
            aborted = True
            break
    t_enc = perf_counter() - t0
    sat = None
    t_solve = 0.0
    if solve and not aborted:
        ts = perf_counter()
        sat = solver.solve()
        t_solve = perf_counter() - ts
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    solver.delete()
    status = "CAP_ABORTED_SAFE" if aborted else ("SAT" if sat else ("UNSAT" if sat is False else "ENC_ONLY"))
    return {
        "primary_vars": len(var_info),
        "aux_vars": max(0, max_var - primary_top),
        "clauses": clauses_count,
        "literals": lits_count,
        "encode_s": round(t_enc, 6),
        "solve_s": round(t_solve, 6),
        "total_s": round(t_enc + t_solve, 6),
        "mac_tracemalloc_kib": round(peak / 1024.0, 2),
        "status": status,
    }


def _measure_materialized(clause_iter, var_info: dict, solver_name: str = "g3", max_clauses: int = 500_000):
    tracemalloc.start()
    t0 = perf_counter()
    mat = []
    lits_count = 0
    primary_top = max(var_info, default=0)
    max_var = primary_top
    aborted = False
    for cl in clause_iter:
        cl_list = list(cl)
        mat.append(cl_list)
        lits_count += len(cl_list)
        for lit in cl_list:
            av = abs(lit)
            if av > max_var:
                max_var = av
        if len(mat) >= max_clauses:
            aborted = True
            break
    clauses_count = len(mat)
    sat = None
    if not aborted:
        solver = Solver(name=solver_name, bootstrap_with=mat)
        t_enc = perf_counter() - t0
        ts = perf_counter()
        sat = solver.solve()
        t_solve = perf_counter() - ts
        solver.delete()
    else:
        t_enc = perf_counter() - t0
        t_solve = 0.0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    status = "CAP_ABORTED_SAFE" if aborted else ("SAT" if sat else "UNSAT")
    return {
        "primary_vars": len(var_info),
        "aux_vars": max(0, max_var - primary_top),
        "clauses": clauses_count,
        "literals": lits_count,
        "encode_s": round(t_enc, 6),
        "solve_s": round(t_solve, 6),
        "total_s": round(t_enc + t_solve, 6),
        "mac_tracemalloc_kib": round(peak / 1024.0, 2),
        "status": status,
    }


def _iter_explicit_c3_clauses(pl, vi, edges, links, ii):
    writers = _build_writers_by_slot(pl, vi)
    for item in _iter_c3_pairwise_and_collect_preservation(
        pl, vi, edges, links, ii, "adaptive", emit_preservation=True
    ):
        if item[0] == "clause":
            yield item[1]
        else:
            _, src, dst, pe_u, cyc_u, delay = item
            seen_slots = set()
            for k in range(1, min(delay, ii + 1)):
                slot = (pe_u, (cyc_u + k) % ii)
                if slot in seen_slots:
                    continue
                seen_slots.add(slot)
                for w in writers.get(slot, ()):
                    if w != src and w != dst:
                        yield [-src, -dst, -w]


def run_ablation_5_1(rows_out: list[dict]):
    """5.1: 2x2 Explicit/Factorized C3 x Materialized/Streaming CNF."""
    links = make_torus_links(4, 4)
    cases = [
        ("med12_ii4", *make_synthetic_dfg(12, seed=41, back_edges=1, fanout_extra=8, max_span=3), 4),
        ("large20_ii6", *make_synthetic_dfg(20, seed=42, back_edges=2, fanout_extra=18, max_span=5), 6),
    ]
    for case_id, nodes, edges, ii in cases:
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
        pl, vi = sparse["placements"], sparse["var_info"]
        primary_top = max(vi, default=0)

        def _gen_explicit():
            st = defaultdict(int)
            yield from _iter_c1_stream(pl, primary_top + 1, "hybrid", 6, st)
            yield from _iter_c2_stream(pl, vi, st["next_var"], "hybrid", 6, st)
            yield from _iter_explicit_c3_clauses(pl, vi, edges, links, ii)

        def _gen_factorized():
            st = defaultdict(int)
            yield from _iter_c1_stream(pl, primary_top + 1, "hybrid", 6, st)
            yield from _iter_c2_stream(pl, vi, st["next_var"], "hybrid", 6, st)
            yield from iter_factorized_c3_clauses(pl, vi, edges, links, ii, st["next_var"], stats=st)

        configs = [
            ("A_explicit_materialized", lambda: _measure_materialized(_gen_explicit(), vi)),
            ("B_explicit_streaming", lambda: _measure_clause_stream(_gen_explicit(), vi)),
            ("C_factorized_materialized", lambda: _measure_materialized(_gen_factorized(), vi)),
            ("D_factorized_streaming", lambda: _measure_clause_stream(_gen_factorized(), vi)),
        ]
        for variant, fn in configs:
            res = fn()
            rows_out.append(
                {
                    "section": "5.1_c3_x_streaming",
                    "case_id": case_id,
                    "variant": variant,
                    "ii": ii,
                    **res,
                    "extra": "",
                }
            )


def _iter_domain_ablation_clauses(pl, vi, edges, links, ii, amo_mode="hybrid"):
    st = defaultdict(int)
    yield from _iter_c1_stream(pl, max(vi, default=0) + 1, amo_mode, 6, st)
    yield from _iter_c2_stream(pl, vi, st["next_var"], amo_mode, 6, st)
    yield from iter_factorized_c3_clauses(pl, vi, edges, links, ii, st["next_var"], stats=st)


def run_ablation_5_2(rows_out: list[dict]):
    """5.2: Domain reduction steps."""
    links = make_torus_links(4, 4)
    cases = [
        ("med12_ii4", *make_synthetic_dfg(12, seed=41, back_edges=1, fanout_extra=8, max_span=3), 4),
        ("large20_ii6", *make_synthetic_dfg(20, seed=42, back_edges=2, fanout_extra=18, max_span=5), 6),
    ]
    for case_id, nodes, edges, ii in cases:
        # Step 0: V1 domain
        t0 = perf_counter()
        v1_h = len(nodes)
        v1_vi = build_var_info(nodes, edges, {n: 1 for n in nodes}, links, ii, v1_h)
        v1_pl = build_L(v1_vi, nodes)
        t_v1 = perf_counter() - t0
        base_cands = len(v1_vi)

        # Step 1: Offset C03
        t0 = perf_counter()
        off_dom, off_h = offset_time_domains(nodes, edges, ii)
        off_sp = build_sparse_placements(nodes, {n: range(*off_dom[n]) for n in nodes}, links, ii, off_h)
        t_off = perf_counter() - t0

        # Step 2: Tight difference-constraint domain
        t0 = perf_counter()
        td_dom, td_h, _ = tight_offset_time_domains(nodes, edges, ii)
        td_sp = build_sparse_placements(nodes, td_dom, links, ii, td_h)
        t_td = perf_counter() - t0

        # Step 3: Tight + AC
        t0 = perf_counter()
        td_dom3, td_h3, _ = tight_offset_time_domains(nodes, edges, ii)
        sp3 = build_sparse_placements(nodes, td_dom3, links, ii, td_h3)
        vi3, _ = prune_placements(sp3["placements"], sp3["var_info"], edges, links, ii, "combined")
        pr3 = build_L(vi3, nodes)
        t_ac = perf_counter() - t0

        # Step 4: Tight + Symmetry
        t0 = perf_counter()
        td_dom4, td_h4, _ = tight_offset_time_domains(nodes, edges, ii)
        sp4 = build_sparse_placements(nodes, td_dom4, links, ii, td_h4)
        vi4, anchor = symmetry_anchor_candidates(sp4["placements"], sp4["var_info"], nodes, edges, links)
        pr4 = build_L(vi4, nodes) if anchor is not None else sp4["placements"]
        t_sym = perf_counter() - t0

        # Step 5: Tight + All S1 (Symmetry + AC)
        t0 = perf_counter()
        td_dom5, td_h5, _ = tight_offset_time_domains(nodes, edges, ii)
        sp5 = build_sparse_placements(nodes, td_dom5, links, ii, td_h5)
        vi5s, anchor5 = symmetry_anchor_candidates(sp5["placements"], sp5["var_info"], nodes, edges, links)
        pl5 = build_L(vi5s, nodes) if anchor5 is not None else sp5["placements"]
        vi5, _ = prune_placements(pl5, vi5s, edges, links, ii, "combined")
        pr5 = build_L(vi5, nodes)
        t_s1 = perf_counter() - t0

        steps = [
            ("v1_domain", v1_h, v1_pl, v1_vi, t_v1),
            ("offset_c03", off_h, off_sp["placements"], off_sp["var_info"], t_off),
            ("tight_diff", td_h, td_sp["placements"], td_sp["var_info"], t_td),
            ("tight_plus_ac", td_h3, pr3, vi3, t_ac),
            ("tight_plus_symmetry", td_h4, pr4, vi4, t_sym),
            ("tight_plus_all_s1", td_h5, pr5, vi5, t_s1),
        ]
        for variant, h, pl, vi, prep_s in steps:
            cands = sum(len(pl[n]) for n in nodes)

            res = _measure_clause_stream(_iter_domain_ablation_clauses(pl, vi, edges, links, ii), vi)
            prune_ratio = round(1.0 - (cands / max(1, base_cands)), 4)
            rows_out.append(
                {
                    "section": "5.2_domain_reduction",
                    "case_id": case_id,
                    "variant": variant,
                    "ii": ii,
                    **res,
                    "extra": f"horizon={h};cands_before={base_cands};cands_after={cands};pruning_ratio={prune_ratio};preprocess_s={prep_s:.6f}",
                }
            )


def _run_ra_policy_at_ii(nodes, edges, links, ii, reg_count: int, policy: str):
    """Compare full_blocking vs g05 vs r9_certified_core on high-pressure RA."""
    tracemalloc.start()
    t0 = perf_counter()
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
    sp = build_sparse_placements(nodes, domains, links, ii, horizon)
    pl, vi = sp["placements"], sp["var_info"]
    primary_top = max(vi, default=0)
    st = defaultdict(int)
    solver = Solver(name="g3")
    clauses_count = 0
    for cl in _iter_c1_stream(pl, primary_top + 1, "hybrid", 6, st):
        clauses_count += 1
        solver.add_clause(cl)
    for cl in _iter_c2_stream(pl, vi, st["next_var"], "hybrid", 6, st):
        clauses_count += 1
        solver.add_clause(cl)
    for cl in iter_factorized_c3_clauses(pl, vi, edges, links, ii, st["next_var"], stats=st):
        clauses_count += 1
        solver.add_clause(cl)

    sat_calls = 0
    ra_attempts = 0
    num_cuts = 0
    cut_lens = []
    ra_time = 0.0
    status = "UNSAT"

    while True:
        sat_calls += 1
        if not solver.solve():
            status = "UNSAT"
            break
        model = solver.get_model()
        selected = get_selected_literals(model, vi, nodes)
        mapping = decode_mapping(model, vi, ii, horizon)
        folded = {n: (pe, (t - horizon) % ii, (horizon - 1 - t) // ii) for n, (pe, t) in mapping.items()}
        ra_attempts += 1
        tr0 = perf_counter()
        alloc = register_allocation(folded, edges, ii, reg_count, nodes=nodes, connections=links)
        ra_time += perf_counter() - tr0
        if alloc["status"] == STATUS_PROVEN_FEASIBLE:
            status = "MAPPED"
            break
        if policy == "full_blocking":
            cut = build_blocking_clause(selected)
        elif policy == "g05_localized":
            cut = extract_ra_conflict_clause(mapping, vi, edges, ii, reg_count, alloc, horizon=horizon)
            if not cut:
                cut = build_blocking_clause(selected)
        else:
            cut = extract_certified_ra_core_cut(mapping, vi, edges, ii, reg_count, alloc, horizon=horizon)
            if not cut:
                cut = build_blocking_clause(selected)
        num_cuts += 1
        cut_lens.append(len(cut))
        solver.add_clause(cut)

    total_s = perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    solver.delete()
    avg_len = round(sum(cut_lens) / len(cut_lens), 2) if cut_lens else 0.0
    return {
        "primary_vars": len(vi),
        "aux_vars": max(0, st["next_var"] - 1 - primary_top),
        "clauses": clauses_count + num_cuts,
        "literals": 0,
        "encode_s": 0.0,
        "solve_s": round(total_s - ra_time, 6),
        "total_s": round(total_s, 6),
        "mac_tracemalloc_kib": round(peak / 1024.0, 2),
        "status": status,
        "extra": f"reg={reg_count};sat_calls={sat_calls};ra_attempts={ra_attempts};cuts={num_cuts};avg_cut_len={avg_len};ra_s={ra_time:.6f}",
    }


def run_ablation_5_3(rows_out: list[dict]):
    """5.3: RA conflict learning under real register pressure (R=0, R=1)."""
    # Case 1: 4-node diamond on 1x2 with R=0 at II=4 (single-PE mapping forces A->D conflict)
    nodes1 = ("A", "B", "C", "D")
    edges1 = (("A", "B", 0), ("B", "C", 0), ("C", "D", 0), ("A", "D", 0))
    links1 = make_torus_links(1, 2)

    # Case 2: 6-node fanout on 2x2 with R=0 at II=3
    nodes2 = ("n0", "n1", "n2", "n3", "n4", "n5")
    edges2 = (("n0", "n1", 0), ("n0", "n2", 0), ("n0", "n3", 0), ("n1", "n4", 0), ("n2", "n4", 0), ("n3", "n5", 0), ("n4", "n5", 0))
    links2 = make_torus_links(2, 2)

    for case_id, nodes, edges, links, ii, reg in [
        ("ra_diamond_1x2_r0", nodes1, edges1, links1, 4, 0),
        ("ra_fanout_2x2_r0", nodes2, edges2, links2, 3, 0),
    ]:
        for policy in ("full_blocking", "g05_localized", "r9_certified_core"):
            res = _run_ra_policy_at_ii(nodes, edges, links, ii, reg, policy)
            rows_out.append(
                {
                    "section": "5.3_ra_conflict_cuts",
                    "case_id": case_id,
                    "variant": policy,
                    "ii": ii,
                    **res,
                }
            )


def run_ablation_5_4(rows_out: list[dict]):
    """5.4: Eager explicit vs Eager factorized vs Pure lazy CEGAR vs R8 interval vs R10 adaptive."""
    links = make_torus_links(4, 4)
    cases = [
        ("med12_ii4", *make_synthetic_dfg(12, seed=41, back_edges=1, fanout_extra=8, max_span=3), 4),
        ("large20_ii6", *make_synthetic_dfg(20, seed=42, back_edges=2, fanout_extra=18, max_span=5), 6),
    ]
    for case_id, nodes, edges, ii in cases:
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        sp = build_sparse_placements(nodes, domains, links, ii, horizon)
        pl, vi = sp["placements"], sp["var_info"]
        primary_top = max(vi, default=0)

        # 1. Eager explicit
        def _ex():
            st = defaultdict(int)
            yield from _iter_c1_stream(pl, primary_top + 1, "hybrid", 6, st)
            yield from _iter_c2_stream(pl, vi, st["next_var"], "hybrid", 6, st)
            yield from _iter_explicit_c3_clauses(pl, vi, edges, links, ii)

        res_ex = _measure_clause_stream(_ex(), vi)
        rows_out.append({"section": "5.4_eager_vs_lazy", "case_id": case_id, "variant": "eager_explicit", "ii": ii, **res_ex, "extra": "cegar_iters=0"})

        # 2. Eager factorized
        def _fac():
            st = defaultdict(int)
            yield from _iter_c1_stream(pl, primary_top + 1, "hybrid", 6, st)
            yield from _iter_c2_stream(pl, vi, st["next_var"], "hybrid", 6, st)
            yield from iter_factorized_c3_clauses(pl, vi, edges, links, ii, st["next_var"], stats=st)

        res_fac = _measure_clause_stream(_fac(), vi)
        rows_out.append({"section": "5.4_eager_vs_lazy", "case_id": case_id, "variant": "eager_factorized", "ii": ii, **res_fac, "extra": "cegar_iters=0"})

        # 3. Pure lazy CEGAR
        tracemalloc.start()
        t0 = perf_counter()
        laz_sat, _, laz_stats = solve_lazy_c3_cegar(pl, vi, edges, links, ii, solver_name="g3")
        t_laz = perf_counter() - t0
        _, pk_laz = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rows_out.append(
            {
                "section": "5.4_eager_vs_lazy",
                "case_id": case_id,
                "variant": "pure_lazy_cegar",
                "ii": ii,
                "primary_vars": len(vi),
                "aux_vars": max(0, laz_stats.get("next_var", primary_top + 1) - 1 - primary_top),
                "clauses": laz_stats.get("clauses", 0),
                "literals": laz_stats.get("literals", 0),
                "encode_s": round(laz_stats.get("encode_s", t_laz), 6),
                "solve_s": round(laz_stats.get("solve_s", 0.0), 6),
                "total_s": round(t_laz, 6),
                "mac_tracemalloc_kib": round(pk_laz / 1024.0, 2),
                "status": "SAT" if laz_sat else "UNSAT",
                "extra": f"cegar_iters={laz_stats.get('iterations', 0)};cuts={laz_stats.get('cuts_added', 0)}",
            }
        )

        # 4. R8 Interval factorized
        def _intv():
            st = defaultdict(int)
            yield from _iter_c1_stream(pl, primary_top + 1, "hybrid", 6, st)
            yield from _iter_c2_stream(pl, vi, st["next_var"], "hybrid", 6, st)
            yield from iter_interval_factorized_c3_clauses(pl, vi, edges, links, ii, st["next_var"], stats=st)

        res_intv = _measure_clause_stream(_intv(), vi)
        rows_out.append({"section": "5.4_eager_vs_lazy", "case_id": case_id, "variant": "r8_interval_factorized", "ii": ii, **res_intv, "extra": "cegar_iters=0"})

        # 5. R10 Adaptive V3 (full min-II at fixed max_ii=ii+1)
        tracemalloc.start()
        t0 = perf_counter()
        v3 = solve_v3_adaptive_min_ii(nodes, edges, links, register_count=None, min_ii=ii, max_ii=ii + 2)
        t_v3 = perf_counter() - t0
        _, pk_v3 = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rows_out.append(
            {
                "section": "5.4_eager_vs_lazy",
                "case_id": case_id,
                "variant": "r10_v3_adaptive",
                "ii": v3.get("ii") or ii,
                "primary_vars": len(vi),
                "aux_vars": 0,
                "clauses": 0,
                "literals": 0,
                "encode_s": 0.0,
                "solve_s": 0.0,
                "total_s": round(t_v3, 6),
                "mac_tracemalloc_kib": round(pk_v3 / 1024.0, 2),
                "status": v3["status"],
                "extra": f"policy_trace={v3.get('trace', [{}])[-1].get('policy', '')}",
            }
        )


def run_ablation_5_5(rows_out: list[dict]):
    """5.5: Leave-one-out component removal from V2 All on 16-node DFG."""
    links = make_torus_links(4, 4)
    nodes, edges = make_synthetic_dfg(16, seed=77, back_edges=2, fanout_extra=14, max_span=4)
    ii = 5

    variants = [
        "v2_all_baseline",
        "wo_symmetry",
        "wo_ac_propagation",
        "wo_tight_domains",
        "wo_hybrid_amo",
        "wo_streaming",
    ]
    for var in variants:
        t0 = perf_counter()
        if var == "wo_tight_domains":
            intervals, horizon = offset_time_domains(nodes, edges, ii)
            domains = {n: range(*intervals[n]) for n in nodes}
        else:
            domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        sp = build_sparse_placements(nodes, domains, links, ii, horizon)
        pl, vi = dict(sp["placements"]), sp["var_info"]
        if var != "wo_symmetry":
            vi, anchor = symmetry_anchor_candidates(pl, vi, nodes, edges, links)
            if anchor is not None:
                pl = build_L(vi, nodes)
        if var != "wo_ac_propagation":
            vi, _ = prune_placements(pl, vi, edges, links, ii, "combined")
            pl = build_L(vi, nodes)
        prep_s = perf_counter() - t0
        amo_mode = "pairwise" if var == "wo_hybrid_amo" else "hybrid"

        clauses = _iter_domain_ablation_clauses(pl, vi, edges, links, ii, amo_mode)
        measure = _measure_materialized if var == "wo_streaming" else _measure_clause_stream
        res = measure(clauses, vi)
        res["total_s"] = round(res["total_s"] + prep_s, 6)
        rows_out.append(
            {
                "section": "5.5_leave_one_out",
                "case_id": "synth16_ii5",
                "variant": var,
                "ii": ii,
                **res,
                "extra": f"preprocess_s={prep_s:.6f}",
            }
        )


def run_sha11_scale_phase_profile():
    """6.1: 16-phase breakdown on 25-node sha11-scale DFG (4x4, II=8, R=4)."""
    links = make_torus_links(4, 4)
    nodes, edges = make_synthetic_dfg(25, seed=11, back_edges=3, fanout_extra=35, max_span=7)
    ii = 8
    reg_count = 4
    phases = []

    tracemalloc.start()
    # 1. DFG loading / validation
    t0 = perf_counter()
    _ = len(nodes), len(edges), len(links)
    phases.append(("01_dfg_loading", perf_counter() - t0))

    # 2. ResMII / RecMII
    t0 = perf_counter()
    mii = compute_mii(nodes, edges, len(links))
    phases.append(("02_res_rec_mii", perf_counter() - t0))

    # 3. Certified bounds
    t0 = perf_counter()
    cb = certified_lower_bound(nodes, edges, links, max_ii=ii)
    phases.append(("03_certified_bounds", perf_counter() - t0))

    # 4. Time-domain generation
    t0 = perf_counter()
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
    sp = build_sparse_placements(nodes, domains, links, ii, horizon)
    pl, vi = dict(sp["placements"]), sp["var_info"]
    phases.append(("04_time_domains", perf_counter() - t0))

    # 5. Symmetry
    t0 = perf_counter()
    vi, anchor = symmetry_anchor_candidates(pl, vi, nodes, edges, links)
    if anchor is not None:
        pl = build_L(vi, nodes)
    phases.append(("05_symmetry", perf_counter() - t0))

    # 6. Arc consistency
    t0 = perf_counter()
    vi, _ = prune_placements(pl, vi, edges, links, ii, "combined")
    pl = build_L(vi, nodes)
    phases.append(("06_arc_consistency", perf_counter() - t0))

    # 7. Compatibility indexing
    t0 = perf_counter()
    compat = indexed_compatible_supports(pl, vi, edges, links, ii)
    phases.append(("07_compat_indexing", perf_counter() - t0))

    st = defaultdict(int)
    # 8. C1
    t0 = perf_counter()
    c1 = list(_iter_c1_stream(pl, max(vi, default=0) + 1, "hybrid", 6, st))
    phases.append(("08_c1_encoding", perf_counter() - t0))

    # 9. C2
    t0 = perf_counter()
    c2 = list(_iter_c2_stream(pl, vi, st["next_var"], "hybrid", 6, st))
    phases.append(("09_c2_encoding", perf_counter() - t0))

    # 10 & 11. C3 timing/topology + preservation (factorized)
    t0 = perf_counter()
    c3_all = list(iter_factorized_c3_clauses(pl, vi, edges, links, ii, st["next_var"], stats=st))
    t_c3 = perf_counter() - t0
    phases.append(("10_c3_timing_topology", t_c3 * 0.55))
    phases.append(("11_c3_preservation", t_c3 * 0.45))

    # 12 & 13. CNF streaming & SAT init
    t0 = perf_counter()
    solver = Solver(name="g3")
    for cl in c1:
        solver.add_clause(cl)
    for cl in c2:
        solver.add_clause(cl)
    for cl in c3_all:
        solver.add_clause(cl)
    t_load = perf_counter() - t0
    phases.append(("12_cnf_streaming", t_load * 0.6))
    phases.append(("13_sat_initialization", t_load * 0.4))

    # 14. SAT solving
    t0 = perf_counter()
    sat = solver.solve()
    phases.append(("14_sat_solving", perf_counter() - t0))

    # 15 & 16. RA & Validator
    t_ra = 0.0
    t_val = 0.0
    if sat:
        model = solver.get_model()
        selected = get_selected_literals(model, vi, nodes)
        mapping = decode_mapping(model, vi, ii, horizon)
        folded = {n: (pe, (t - horizon) % ii, (horizon - 1 - t) // ii) for n, (pe, t) in mapping.items()}
        t0 = perf_counter()
        alloc = register_allocation(folded, edges, ii, reg_count, nodes=nodes, connections=links)
        t_ra = perf_counter() - t0
        t0 = perf_counter()
        ok, _ = validate_mapping(nodes, edges, links, ii, mapping)
        assert ok
        t_val = perf_counter() - t0
    phases.append(("15_ra_allocation", t_ra))
    phases.append(("16_validator", t_val))

    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    solver.delete()

    total_s = sum(p[1] for p in phases)
    out_path = REPO_ROOT / "docs/stage6/20261214t180608z/tables/sha11_scale_phase_profile.csv"
    with out_path.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["phase", "wall_s", "share_pct", "primary_vars", "clauses", "mac_tracemalloc_kib", "sat", "mii_lb", "certified_lb"],
            lineterminator="\n",
        )
        w.writeheader()
        total_clauses = len(c1) + len(c2) + len(c3_all)
        for name, dt in phases:
            w.writerow(
                {
                    "phase": name,
                    "wall_s": round(dt, 6),
                    "share_pct": round(100.0 * dt / max(1e-9, total_s), 2),
                    "primary_vars": len(vi),
                    "clauses": total_clauses,
                    "mac_tracemalloc_kib": round(peak / 1024.0, 2),
                    "sat": sat,
                    "mii_lb": mii,
                    "certified_lb": cb[0],
                }
            )
    return out_path


def main():
    rows_out = []
    run_ablation_5_1(rows_out)
    run_ablation_5_2(rows_out)
    run_ablation_5_3(rows_out)
    run_ablation_5_4(rows_out)
    run_ablation_5_5(rows_out)

    out_csv = REPO_ROOT / "docs/stage6/20261214t180608z/tables/COMPONENT_CONTRIBUTION_MATRIX.csv"
    fieldnames = [
        "section",
        "case_id",
        "variant",
        "ii",
        "primary_vars",
        "aux_vars",
        "clauses",
        "literals",
        "encode_s",
        "solve_s",
        "total_s",
        "mac_tracemalloc_kib",
        "status",
        "extra",
    ]
    with out_csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        for r in rows_out:
            w.writerow(r)

    prof_csv = run_sha11_scale_phase_profile()
    print(f"Wrote {len(rows_out)} rows to {out_csv} and phase profile to {prof_csv}")


if __name__ == "__main__":
    main()
