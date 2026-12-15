"""Research V3 deep extensions (R7-R10) and unified adaptive exact mapper."""

from collections import defaultdict, deque
from time import perf_counter

from pysat.solvers import Solver

from src.cgra_domain_stage6 import (
    build_sparse_placements,
    certified_lower_bound,
    symmetry_anchor_candidates,
    tight_offset_time_domains,
)
from src.cgra_encoding_stage6 import (
    _build_writers_by_slot,
    _find_preservation_conflicts,
    _iter_c1_stream,
    _iter_c2_stream,
    _iter_c3_pairwise_and_collect_preservation,
    _extract_chosen_literals,
    extract_structural_features,
    iter_factorized_c3_clauses,
    select_encoder_policy,
)
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED,
    _check_int,
    _checked_connections,
    _checked_graph,
    build_blocking_clause,
    compute_mii,
    get_selected_literals,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_search_stage6 import extract_ra_conflict_clause
from src.cgra_verified import build_L, inverse_fold
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    register_allocation,
)


# ---------------------------------------------------------------------------
# R7: Hopcroft-Karp Hall-based bipartite resource pruning (nodes <-> (pe, cyc))
# ---------------------------------------------------------------------------

def hall_matching_resource_check(placements, var_info, nodes):
    """Exact Hopcroft-Karp capacity check between DFG nodes and ``(pe, cycle)`` slots.

    Returns ``dict(feasible, matching_size, required, hall_witness)``.
    If ``matching_size < len(nodes)``, no valid mapping can exist under ``placements``.
    """
    node_list = list(nodes)
    if not node_list:
        return {"feasible": True, "matching_size": 0, "required": 0, "hall_witness": None}

    adj = {}
    all_slots = set()
    for u in node_list:
        slots = sorted({(var_info[lit][1], var_info[lit][2]) for lit in placements[u]})
        adj[u] = slots
        all_slots.update(slots)
        if not slots:
            return {
                "feasible": False,
                "matching_size": 0,
                "required": len(node_list),
                "hall_witness": {"deficient_nodes": [u], "neighbor_slots": []},
            }

    pair_u = {u: None for u in node_list}
    pair_v = {s: None for s in all_slots}
    dist = {}

    def _bfs():
        q = deque()
        found_free = False
        for u in node_list:
            if pair_u[u] is None:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = None
        while q:
            u = q.popleft()
            for s in adj[u]:
                nxt_u = pair_v[s]
                if nxt_u is None:
                    found_free = True
                elif dist[nxt_u] is None:
                    dist[nxt_u] = dist[u] + 1
                    q.append(nxt_u)
        return found_free

    def _dfs(u):
        for s in adj[u]:
            nxt_u = pair_v[s]
            if nxt_u is None or (dist[nxt_u] == dist[u] + 1 and _dfs(nxt_u)):
                pair_u[u] = s
                pair_v[s] = u
                return True
        dist[u] = None
        return False

    matched = 0
    while _bfs():
        for u in node_list:
            if pair_u[u] is None and _dfs(u):
                matched += 1

    if matched == len(node_list):
        return {"feasible": True, "matching_size": matched, "required": len(node_list), "hall_witness": None}

    # Extract exact Hall witness via alternating BFS from unmatched nodes
    vis_u = set()
    vis_v = set()
    q = deque(u for u in node_list if pair_u[u] is None)
    vis_u.update(q)
    while q:
        u = q.popleft()
        for s in adj[u]:
            if s not in vis_v:
                vis_v.add(s)
                nxt_u = pair_v[s]
                if nxt_u is not None and nxt_u not in vis_u:
                    vis_u.add(nxt_u)
                    q.append(nxt_u)

    return {
        "feasible": False,
        "matching_size": matched,
        "required": len(node_list),
        "hall_witness": {
            "deficient_nodes": sorted(vis_u, key=str),
            "neighbor_slots": sorted(vis_v),
        },
    }


# ---------------------------------------------------------------------------
# R8: Interval-based preservation factorization over occ[pe, cycle]
# ---------------------------------------------------------------------------

def iter_interval_factorized_c3_clauses(
    placements, var_info, edges, connections, II, next_var, mode="adaptive", *, stats=None
):
    """Stream C3 clauses with 2-cycle interval OR blocks ``blk[pe, start, 2]`` when ``II >= 4``.

    Preserves exact primary-variable projection (``occ`` and ``blk`` appear positively only in
    monotone definitions and negatively only in preservation clauses).
    """
    if II < 4:
        return (yield from iter_factorized_c3_clauses(
            placements, var_info, edges, connections, II, next_var, mode=mode, stats=stats
        ))

    writers_by_slot = _build_writers_by_slot(placements, var_info)
    occ_vars = {}
    blk_vars = {}
    slot_lit_cache = {}
    pairwise_clauses = 0
    preservation_clauses = 0
    occ_def_clauses = 0
    blk_def_clauses = 0

    def _slot_guard(slot):
        nonlocal next_var, occ_def_clauses
        if slot in slot_lit_cache:
            return slot_lit_cache[slot], ()
        writers = writers_by_slot.get(slot)
        if not writers:
            slot_lit_cache[slot] = None
            return None, ()
        if len(writers) == 1:
            slot_lit_cache[slot] = writers[0]
            return writers[0], ()
        occ = next_var
        next_var += 1
        occ_vars[slot] = occ
        slot_lit_cache[slot] = occ
        defs = [[-w, occ] for w in writers]
        occ_def_clauses += len(defs)
        return occ, defs

    # Collect pending preservation items first? Keep streaming by caching block definitions on demand.
    edge_stats = {}
    for item in _iter_c3_pairwise_and_collect_preservation(
        placements, var_info, edges, connections, II, mode, emit_preservation=True, stats=edge_stats
    ):
        if item[0] == "clause":
            pairwise_clauses += 1
            yield item[1]
            continue

        _, source, dest, pe_u, cycle_u, delay = item
        step = 1
        while step < delay:
            if step + 1 < delay:
                s1 = (pe_u, (cycle_u + step) % II)
                s2 = (pe_u, (cycle_u + step + 1) % II)
                g1, d1 = _slot_guard(s1)
                for cl in d1:
                    yield cl
                g2, d2 = _slot_guard(s2)
                for cl in d2:
                    yield cl
                if g1 is not None and g2 is not None:
                    bkey = (pe_u, s1[1], s2[1])
                    blk = blk_vars.get(bkey)
                    if blk is None:
                        blk = next_var
                        next_var += 1
                        blk_vars[bkey] = blk
                        blk_def_clauses += 2
                        yield [-g1, blk]
                        yield [-g2, blk]
                    preservation_clauses += 1
                    yield [-source, -dest, -blk]
                elif g1 is not None:
                    preservation_clauses += 1
                    yield [-source, -dest, -g1]
                elif g2 is not None:
                    preservation_clauses += 1
                    yield [-source, -dest, -g2]
                step += 2
            else:
                s1 = (pe_u, (cycle_u + step) % II)
                g1, d1 = _slot_guard(s1)
                for cl in d1:
                    yield cl
                if g1 is not None:
                    preservation_clauses += 1
                    yield [-source, -dest, -g1]
                step += 1

    if stats is not None:
        stats["next_var"] = next_var
        stats["occ_vars"] = len(occ_vars)
        stats["blk_vars"] = len(blk_vars)
        stats["occ_def_clauses"] = occ_def_clauses
        stats["blk_def_clauses"] = blk_def_clauses
        stats["pairwise_clauses"] = pairwise_clauses
        stats["preservation_clauses"] = preservation_clauses
        stats.update(edge_stats)
    return next_var


# ---------------------------------------------------------------------------
# R9: Certified minimized RA conflict core on top of G05
# ---------------------------------------------------------------------------

def extract_certified_ra_core_cut(
    mapping,
    var_info,
    edges,
    II,
    register_count,
    allocation_result,
    *,
    selected_literals=None,
    horizon=None,
):
    """Minimize ``G05`` localized RA cut by greedy deletion with independent ``M_abstract`` re-certification.

    Never emits a cut unless ``allocation_result`` is ``STATUS_PROVEN_INFEASIBLE``.
    """
    base_cut = extract_ra_conflict_clause(
        mapping, var_info, edges, II, allocation_result,
        selected_literals=selected_literals, horizon=horizon,
    )
    if base_cut is None:
        return None
    if allocation_result.get("model") != "M_abstract":
        return base_cut

    failed_pe = allocation_result.get("failed_pe")
    live_ranges = allocation_result.get("live_ranges") or {}
    if failed_pe is None or failed_pe not in live_ranges:
        return base_cut

    ir_producers = sorted(live_ranges[failed_pe], key=str)
    if len(ir_producers) <= 2:
        return base_cut

    lit_by_node = {var_info[-lit][0]: -lit for lit in base_cut}
    base_nodes = set(lit_by_node)
    # Build helper: given a producer subset, collect them + their same-PE consumers + intervening writers in base_nodes
    kernel = allocation_result.get("kernel") or {}
    pe_writers = {cyc: pe_map[failed_pe] for cyc, pe_map in kernel.items() if failed_pe in pe_map}

    def _is_subset_proven_infeasible(prod_subset):
        sub_nodes = set(prod_subset)
        sub_edges = []
        for u, v, d in edges:
            if u not in prod_subset or v not in base_nodes:
                continue
            lu, lv = lit_by_node[u], lit_by_node[v]
            _, pe_u, c_u, it_u = var_info[lu]
            _, pe_v, c_v, it_v = var_info[lv]
            if pe_u == failed_pe and pe_v == failed_pe:
                delta = (it_u - it_v + d) * II + c_v - c_u
                if 1 <= delta <= II:
                    sub_nodes.add(v)
                    sub_edges.append((u, v, d))
                    for step in range(1, delta):
                        w = pe_writers.get((c_u + step) % II)
                        if w is not None and w in base_nodes:
                            sub_nodes.add(w)
        if not sub_edges:
            return None
        sub_folded = {
            n: (var_info[lit_by_node[n]][1], var_info[lit_by_node[n]][2], var_info[lit_by_node[n]][3])
            for n in sub_nodes
        }
        ra = register_allocation(
            sub_folded, sub_edges, II, register_count,
            nodes=sorted(sub_nodes, key=str), connections={failed_pe: set()},
            iteration_convention="reverse",
        )
        if ra.get("status") == STATUS_PROVEN_INFEASIBLE and ra.get("proven_infeasible") is True:
            return sub_nodes
        return None

    kept_prods = list(ir_producers)
    best_nodes = None
    for cand in ir_producers:
        if len(kept_prods) <= 1:
            break
        trial = [p for p in kept_prods if p != cand]
        res_nodes = _is_subset_proven_infeasible(set(trial))
        if res_nodes is not None:
            kept_prods = trial
            best_nodes = res_nodes

    if best_nodes is None or len(best_nodes) >= len(base_cut):
        return base_cut
    return [-lit_by_node[n] for n in lit_by_node if n in best_nodes]


# ---------------------------------------------------------------------------
# R10: Unified Research V3 Adaptive Exact Mapper
# ---------------------------------------------------------------------------

def select_v3_policy(features, *, cegar_lit_threshold=2_500_000):
    """Frozen, explainable rule-based policy selecting factorized streaming vs lazy CEGAR."""
    est_pres = features.get("estimated_preservation", 0)
    est_pairs = features.get("estimated_pairs", 0)
    use_lazy = est_pres >= cegar_lit_threshold or (est_pairs >= 500_000 and est_pres >= 1_000_000)
    return {
        "encoding_mode": "lazy_cegar" if use_lazy else "factorized_streaming",
        "use_lazy": use_lazy,
        "use_streaming": True,
        "amo_mode": "hybrid",
        "c3_mode": "adaptive",
        "solver_name": "g3",
    }


def solve_v3_adaptive_min_ii(
    nodes,
    edges,
    connections,
    register_count=None,
    *,
    min_ii=1,
    max_ii=12,
    use_hall_check=True,
    use_certified_ra_core=True,
    ra_timeout_seconds=25.0,
    cegar_lit_threshold=2_500_000,
):
    """Unified Research V3 exact minimum-II solver with verified runtime feature trace."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    trace = {
        "certified_lb_calls": 0,
        "hall_checks": 0,
        "hall_pruned_iis": [],
        "policy_decisions": {},
        "ra_calls": 0,
        "ra_cuts_g05": 0,
        "ra_cuts_r9_shrunk": 0,
        "cegar_cuts": 0,
    }

    if not nodes:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "minimum_ii": min_ii,
            "mapping": {},
            "register_allocation": None,
            "runtime_feature_trace": trace,
        }

    mii = compute_mii(nodes, edges, len(connections))
    lb, lb_meta = certified_lower_bound(nodes, edges, connections, max_ii)
    trace["certified_lb_calls"] += 1
    start_ii = max(min_ii, mii, lb)

    if start_ii > max_ii:
        return {
            "status": SEARCH_LIMIT_REACHED,
            "minimum_ii": None,
            "certified_lb": start_ii,
            "mapping": None,
            "runtime_feature_trace": trace,
        }

    for ii in range(start_ii, max_ii + 1):
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            continue
        sparse = build_sparse_placements(nodes, domains, connections, ii, horizon)
        var_info, anchor = symmetry_anchor_candidates(
            sparse["placements"], sparse["var_info"], nodes, edges, connections
        )
        placements = build_L(var_info, nodes) if anchor is not None else sparse["placements"]
        var_info, _ = prune_placements(placements, var_info, edges, connections, ii, "combined")
        placements = build_L(var_info, nodes)
        if any(not placements[u] for u in nodes):
            continue

        if use_hall_check:
            trace["hall_checks"] += 1
            hall = hall_matching_resource_check(placements, var_info, nodes)
            if not hall["feasible"]:
                trace["hall_pruned_iis"].append(ii)
                continue

        feats = extract_structural_features(placements, var_info, edges, connections, ii)
        policy = select_v3_policy(feats, cegar_lit_threshold=cegar_lit_threshold)
        trace["policy_decisions"][ii] = policy["encoding_mode"]

        with Solver(name=policy["solver_name"]) as solver:
            nxt = max(var_info, default=0) + 1
            c1_st, c2_st, c3_st = {}, {}, {}
            for cl in _iter_c1_stream(placements, nxt, policy["amo_mode"], 6, c1_st):
                solver.add_clause(cl)
            nxt = c1_st["next_var"]
            for cl in _iter_c2_stream(placements, var_info, nxt, policy["amo_mode"], 6, c2_st):
                solver.add_clause(cl)
            nxt = c2_st["next_var"]

            if policy["use_lazy"]:
                for item in _iter_c3_pairwise_and_collect_preservation(
                    placements, var_info, edges, connections, ii, policy["c3_mode"],
                    emit_preservation=False, stats=c3_st,
                ):
                    solver.add_clause(item[1])
            else:
                for cl in iter_factorized_c3_clauses(
                    placements, var_info, edges, connections, ii, nxt, mode=policy["c3_mode"], stats=c3_st
                ):
                    solver.add_clause(cl)

            while True:
                sat = solver.solve()
                if sat is False:
                    break
                if sat is not True:
                    return {
                        "status": STATUS_UNKNOWN,
                        "minimum_ii": None,
                        "certified_lb": ii,
                        "unresolved_ii": ii,
                        "mapping": None,
                        "runtime_feature_trace": trace,
                    }
                model = solver.get_model()
                if policy["use_lazy"]:
                    chosen = _extract_chosen_literals(model, placements)
                    conflicts = _find_preservation_conflicts(chosen, var_info, edges, ii)
                    if conflicts:
                        for cut in conflicts:
                            solver.add_clause(cut)
                            trace["cegar_cuts"] += 1
                        continue
                    selected = [chosen[n] for n in nodes]
                else:
                    selected = get_selected_literals(model, var_info, nodes)

                mapping = decode_mapping(selected, var_info, ii, horizon)
                ok, reasons = validate_mapping(nodes, edges, connections, ii, mapping)
                if not ok:
                    raise AssertionError(f"V3 decoder invalid mapping: {reasons}")

                if register_count is None:
                    return {
                        "status": STATUS_PROVEN_FEASIBLE,
                        "minimum_ii": ii,
                        "certified_lb": ii,
                        "mapping": mapping,
                        "register_allocation": None,
                        "runtime_feature_trace": trace,
                    }

                folded = {
                    var_info[lit][0]: (var_info[lit][1], var_info[lit][2], var_info[lit][3])
                    for lit in selected
                }
                trace["ra_calls"] += 1
                alloc = register_allocation(
                    folded, edges, ii, register_count,
                    nodes=nodes, connections=connections,
                    timeout_seconds=ra_timeout_seconds,
                )
                if alloc.get("status") == STATUS_PROVEN_FEASIBLE and alloc.get("proven_feasible") is True:
                    return {
                        "status": STATUS_PROVEN_FEASIBLE,
                        "minimum_ii": ii,
                        "certified_lb": ii,
                        "mapping": mapping,
                        "register_allocation": alloc,
                        "runtime_feature_trace": trace,
                    }
                if alloc.get("status") == STATUS_PROVEN_INFEASIBLE and alloc.get("proven_infeasible") is True:
                    if use_certified_ra_core:
                        cut = extract_certified_ra_core_cut(
                            mapping, var_info, edges, ii, register_count, alloc,
                            selected_literals=selected, horizon=horizon,
                        )
                        g05_cut = extract_ra_conflict_clause(
                            mapping, var_info, edges, ii, alloc,
                            selected_literals=selected, horizon=horizon,
                        )
                        if cut is not None and g05_cut is not None and len(cut) < len(g05_cut):
                            trace["ra_cuts_r9_shrunk"] += 1
                        else:
                            trace["ra_cuts_g05"] += 1
                    else:
                        cut = extract_ra_conflict_clause(
                            mapping, var_info, edges, ii, alloc,
                            selected_literals=selected, horizon=horizon,
                        )
                        trace["ra_cuts_g05"] += 1
                    if cut is None:
                        return {
                            "status": STATUS_UNKNOWN,
                            "minimum_ii": None,
                            "certified_lb": ii,
                            "unresolved_ii": ii,
                            "mapping": None,
                            "runtime_feature_trace": trace,
                        }
                    solver.add_clause(cut)
                    continue

                return {
                    "status": STATUS_TIMEOUT if alloc.get("status") == STATUS_TIMEOUT else STATUS_UNKNOWN,
                    "minimum_ii": None,
                    "certified_lb": ii,
                    "unresolved_ii": ii,
                    "mapping": None,
                    "runtime_feature_trace": trace,
                }

    return {
        "status": SEARCH_LIMIT_REACHED,
        "minimum_ii": None,
        "certified_lb": max_ii + 1,
        "mapping": None,
        "runtime_feature_trace": trace,
    }
