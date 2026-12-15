"""Stage 6 Wave 3 algorithms: Register Allocation (G02-G14) and Routing (H01-H10)."""

from collections import defaultdict, deque
import heapq
from time import perf_counter

from pysat.card import CardEnc
from pysat.solvers import Solver

from src.cgra_domain_stage6 import (
    _dijkstra,
    _weak_components,
    build_sparse_placements,
    symmetry_anchor_candidates,
    tight_offset_time_domains,
)
from src.cgra_encoding_stage6 import iter_amo_clauses, iter_factorized_c3_clauses
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import (
    _check_int,
    _checked_connections,
    _checked_graph,
    build_blocking_clause,
    get_selected_literals,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_search_stage6 import _build_fixed_ii_cnf, extract_ra_conflict_clause
from src.cgra_verified import build_L, folded_dependency_delay, inverse_fold
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    build_interference_graphs,
    color_interference_graph as exact_color_interference_graph,
    is_overlap,
    register_allocation,
    verify_coloring,
)


# =====================================================================
# Shared helpers
# =====================================================================


def _build_no_sym_cnf(nodes, edges, connections, II, *, allowed_pes=None):
    """Build exact fixed-II CNF without torus symmetry breaking (safe for asymmetric/hetero PEs)."""
    if not nodes:
        return {"unsat": False, "failure_reason": None, "horizon": 0, "var_info": {}, "clauses": []}
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "unsat": True,
            "failure_reason": "DIFFERENCE_NEGATIVE_CYCLE",
            "horizon": 0,
            "var_info": {},
            "clauses": [],
        }
    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    if allowed_pes is not None:
        var_info = {
            lit: info for lit, info in var_info.items()
            if info[1] in allowed_pes[info[0]]
        }
    placements = build_L(var_info, nodes)
    if any(not placements[u] for u in nodes):
        return {
            "unsat": True,
            "failure_reason": "EMPTY_PE_DOMAIN",
            "horizon": horizon,
            "var_info": var_info,
            "clauses": [],
        }
    var_info, _ = prune_placements(placements, var_info, edges, connections, II, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[u] for u in nodes):
        return {
            "unsat": True,
            "failure_reason": "PROPAGATION_EMPTY_DOMAIN",
            "horizon": horizon,
            "var_info": var_info,
            "clauses": [],
        }

    next_var = max(var_info, default=0) + 1
    clauses = []
    for node_lits in placements.values():
        clauses.append(list(node_lits))
        amo_gen, next_var = iter_amo_clauses(node_lits, next_var, mode="hybrid", threshold=6)
        clauses.extend(amo_gen)
    slots = defaultdict(list)
    for node_lits in placements.values():
        for lit in node_lits:
            _, pe, cycle, _ = var_info[lit]
            slots[pe, cycle].append(lit)
    for slot_lits in slots.values():
        if len(slot_lits) >= 2:
            amo_gen, next_var = iter_amo_clauses(slot_lits, next_var, mode="hybrid", threshold=6)
            clauses.extend(amo_gen)
    stats = {}
    clauses.extend(
        iter_factorized_c3_clauses(
            placements, var_info, edges, connections, II, next_var, mode="adaptive", stats=stats,
        )
    )
    return {
        "unsat": False,
        "failure_reason": None,
        "horizon": horizon,
        "var_info": var_info,
        "clauses": clauses,
        "next_var": stats.get("next_var", next_var),
    }


def _permute_cnf_by_node_order(clauses, placements, node_order):
    """Bijectively renumber CNF variables so ``node_order`` primary variables come first."""
    old_to_new = {}
    new_to_old = {}
    nxt = 1
    for u in node_order:
        for old_v in sorted(placements[u]):
            old_to_new[old_v] = nxt
            new_to_old[nxt] = old_v
            nxt += 1
    for cl in clauses:
        for lit in cl:
            av = abs(lit)
            if av not in old_to_new:
                old_to_new[av] = nxt
                new_to_old[nxt] = av
                nxt += 1
    permuted = [
        [old_to_new[abs(l)] if l > 0 else -old_to_new[abs(l)] for l in cl]
        for cl in clauses
    ]
    return permuted, old_to_new, new_to_old


def _shortest_hop_distances(connections):
    """Compute all-pairs directed hop distance on ``connections`` (0 for same PE)."""
    dists = {}
    for src in connections:
        dmap = {src: 0}
        q = deque([src])
        while q:
            u = q.popleft()
            for v in connections[u]:
                if v not in dmap:
                    dmap[v] = dmap[u] + 1
                    q.append(v)
        dists[src] = dmap
    return dists


def _build_joint_sat_ra_cnf(nodes, edges, connections, II, register_count, *, use_symmetry=True):
    """Build exact joint A0 placement + M_abstract periodic register CNF.

    Returns ``dict`` with ``unsat``, ``var_info``, ``horizon``, ``clauses``,
    ``reg_assign``, ``live_slot``, ``next_var``.
    """
    if not nodes:
        return {
            "unsat": False,
            "failure_reason": None,
            "var_info": {},
            "horizon": 0,
            "clauses": [],
            "reg_assign": {},
            "live_slot": {},
            "next_var": 1,
        }

    if use_symmetry:
        prob = _build_fixed_ii_cnf(nodes, edges, connections, II)
    else:
        prob = _build_no_sym_cnf(nodes, edges, connections, II)

    if prob["unsat"]:
        return {
            "unsat": True,
            "failure_reason": prob["failure_reason"],
            "var_info": prob.get("var_info", {}),
            "horizon": prob.get("horizon", 0),
            "clauses": [],
            "reg_assign": {},
            "live_slot": {},
            "next_var": 1,
        }

    var_info = prob["var_info"]
    horizon = prob["horizon"]
    placements = build_L(var_info, nodes)
    clauses = [list(c) for c in prob["clauses"]]
    next_var = max((abs(l) for c in clauses for l in c), default=0)
    next_var = max(next_var, max(var_info, default=0)) + 1

    # Slot occupancy occ[pe, cyc] <-> OR(lits at (pe, cyc))
    slot_lits = defaultdict(list)
    for u in nodes:
        for lit in placements[u]:
            _, pe, cyc, _ = var_info[lit]
            slot_lits[(pe, cyc)].append(lit)

    occ = {}
    for (pe, cyc), lits in slot_lits.items():
        if len(lits) == 1:
            occ[(pe, cyc)] = lits[0]
        else:
            v = next_var
            next_var += 1
            occ[(pe, cyc)] = v
            for lit in lits:
                clauses.append([-lit, v])
            clauses.append([-v, *lits])

    # Register assignment reg_assign[u, r] (AMO over r per u)
    reg_assign = {}
    for u in nodes:
        r_lits = []
        for r in range(register_count):
            v = next_var
            next_var += 1
            reg_assign[(u, r)] = v
            r_lits.append(v)
        if len(r_lits) >= 2:
            amo_gen, next_var = iter_amo_clauses(r_lits, next_var, mode="hybrid", threshold=6)
            clauses.extend(amo_gen)

    # live_slot[u, pe, cyc]: True whenever u holds a periodic IR across cycle cyc on pe
    live_slot = {}
    pes = sorted(connections)
    for u in nodes:
        u_pes = {var_info[lit][1] for lit in placements[u]}
        for pe in u_pes:
            for cyc in range(II):
                live_slot[(u, pe, cyc)] = next_var
                next_var += 1

    # Group placements by (node, pe) for fast same-PE edge iteration
    by_node_pe = defaultdict(list)
    for u in nodes:
        for lit in placements[u]:
            by_node_pe[(u, var_info[lit][1])].append(lit)

    for u, v, distance in edges:
        for pe in pes:
            u_lits = by_node_pe.get((u, pe), ())
            v_lits = by_node_pe.get((v, pe), ())
            if not u_lits or not v_lits:
                continue
            for lit_u in u_lits:
                _, _, cs, _ = var_info[lit_u]
                for lit_v in v_lits:
                    delay = folded_dependency_delay(lit_u, lit_v, var_info, distance, II)
                    if not (2 <= delay <= II):
                        continue
                    mid_occs = [
                        occ[(pe, (cs + step) % II)]
                        for step in range(1, delay)
                        if (pe, (cs + step) % II) in occ
                    ]
                    if not mid_occs:
                        continue
                    # Trigger: (lit_u AND lit_v AND occ_mid) => u needs IR and occupies slots
                    r_opts = [reg_assign[(u, r)] for r in range(register_count)]
                    slots_needed = [live_slot[(u, pe, (cs + k) % II)] for k in range(delay)]
                    for mid_occ in mid_occs:
                        if lit_u == lit_v:
                            prefix = [-lit_u, -mid_occ]
                        else:
                            prefix = [-lit_u, -lit_v, -mid_occ]
                        if register_count == 0:
                            clauses.append(prefix)
                        else:
                            clauses.append(prefix + r_opts)
                            for s_var in slots_needed:
                                clauses.append(prefix + [s_var])

    # Non-overlap of periodic register holds on each (pe, cyc, r)
    if register_count > 0:
        for pe in pes:
            for cyc in range(II):
                for r in range(register_count):
                    holders = []
                    for u in nodes:
                        ls = live_slot.get((u, pe, cyc))
                        if ls is None:
                            continue
                        h = next_var
                        next_var += 1
                        clauses.append([-reg_assign[(u, r)], -ls, h])
                        holders.append(h)
                    if len(holders) >= 2:
                        amo_gen, next_var = iter_amo_clauses(holders, next_var, mode="hybrid", threshold=6)
                        clauses.extend(amo_gen)

    return {
        "unsat": False,
        "failure_reason": None,
        "var_info": var_info,
        "horizon": horizon,
        "clauses": clauses,
        "reg_assign": reg_assign,
        "live_slot": live_slot,
        "next_var": next_var,
    }


def _decode_and_verify_ra(model, var_info, nodes, edges, connections, II, horizon, register_count):
    """Decode SAT model, validate A0 mapping, and verify M_abstract RA."""
    selected = get_selected_literals(model, var_info, nodes)
    mapping = decode_mapping(selected, var_info, II, horizon)
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"decoded mapping invalid: {reasons}")
    folded = {
        var_info[lit][0]: (var_info[lit][1], var_info[lit][2], var_info[lit][3])
        for lit in selected
    }
    ra = register_allocation(
        folded, edges, II, register_count, nodes=nodes, connections=connections,
    )
    return selected, mapping, folded, ra


# =====================================================================
# G02: Register-aware placement ordering
# =====================================================================


def register_aware_placement_order(nodes, edges, domains):
    """Soft ordering prioritizing nodes by fanout/self-loop pressure and domain tightness.

    Preserves the exact set of nodes (strictly a reordering heuristic).
    """
    nodes, edges = _checked_graph(nodes, edges)
    if not nodes:
        return []
    out_deg = dict.fromkeys(nodes, 0)
    in_deg = dict.fromkeys(nodes, 0)
    has_self = dict.fromkeys(nodes, 0)
    for u, v, _ in edges:
        if u == v:
            has_self[u] = 1
        out_deg[u] += 1
        in_deg[v] += 1

    orig_idx = {u: i for i, u in enumerate(nodes)}

    def dom_len(u):
        d = domains.get(u, ())
        return len(d) if d is not None else 0

    return sorted(
        nodes,
        key=lambda u: (
            -has_self[u],
            -(out_deg[u] * 2 + in_deg[u]),
            dom_len(u),
            orig_idx[u],
        ),
    )


def solve_with_ra_priority(
    nodes, edges, connections, II, register_count, *, solver_name="g3", ra_timeout_seconds=None
):
    """Solve fixed-II + M_abstract RA with register-pressure-ordered primary variables (G02)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        ra = register_allocation({}, edges, II, register_count, nodes=nodes, connections=connections)
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": II,
            "mapping": {},
            "register_allocation": ra,
            "node_order": [],
            "mappings_tested": 0,
            "elapsed_s": perf_counter() - started,
        }

    domains, _, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "register_allocation": None,
            "node_order": list(nodes),
            "mappings_tested": 0,
            "failure_reason": "DIFFERENCE_NEGATIVE_CYCLE",
            "elapsed_s": perf_counter() - started,
        }

    node_order = register_aware_placement_order(nodes, edges, domains)
    prob = _build_fixed_ii_cnf(nodes, edges, connections, II)
    if prob["unsat"]:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "register_allocation": None,
            "node_order": node_order,
            "mappings_tested": 0,
            "failure_reason": prob["failure_reason"],
            "elapsed_s": perf_counter() - started,
        }

    var_info = prob["var_info"]
    horizon = prob["horizon"]
    placements = build_L(var_info, nodes)
    permuted, old_to_new, new_to_old = _permute_cnf_by_node_order(
        prob["clauses"], placements, node_order
    )

    tested = 0
    with Solver(name=solver_name, bootstrap_with=permuted) as solver:
        while True:
            sat = solver.solve()
            if sat is False:
                return {
                    "status": STATUS_PROVEN_INFEASIBLE,
                    "II": II,
                    "mapping": None,
                    "register_allocation": None,
                    "node_order": node_order,
                    "mappings_tested": tested,
                    "failure_reason": "FIXED_II_EXHAUSTED",
                    "elapsed_s": perf_counter() - started,
                }
            perm_model = solver.get_model()
            orig_model = [new_to_old[abs(l)] if l > 0 else -new_to_old[abs(l)] for l in perm_model]
            selected, mapping, folded, ra = _decode_and_verify_ra(
                orig_model, var_info, nodes, edges, connections, II, horizon, register_count
            )
            tested += 1
            if ra.get("status") == STATUS_PROVEN_FEASIBLE and ra.get("proven_feasible") is True:
                return {
                    "status": STATUS_PROVEN_FEASIBLE,
                    "II": II,
                    "mapping": mapping,
                    "folded_mapping": folded,
                    "register_allocation": ra,
                    "node_order": node_order,
                    "mappings_tested": tested,
                    "elapsed_s": perf_counter() - started,
                }
            if ra.get("status") == STATUS_PROVEN_INFEASIBLE:
                cut = extract_ra_conflict_clause(
                    mapping, var_info, edges, II, ra, selected_literals=selected, horizon=horizon
                )
                if cut is None:
                    cut = build_blocking_clause(selected)
                solver.add_clause([-old_to_new[abs(l)] for l in cut])
                continue
            return {
                "status": ra.get("status", STATUS_UNKNOWN),
                "II": II,
                "mapping": None,
                "register_allocation": ra,
                "node_order": node_order,
                "mappings_tested": tested,
                "elapsed_s": perf_counter() - started,
            }


# =====================================================================
# G03: Joint SAT + M_abstract RA encoding
# =====================================================================


def solve_joint_sat_ra_tiny(nodes, edges, connections, II, register_count, *, solver_name="g3"):
    """Joint placement + M_abstract periodic register SAT encoding (G03).

    Equisatisfiable with ``solve_fixed_ii_with_ra`` under ``M_abstract``.
    """
    started = perf_counter()
    _check_int(II, 1, "II")
    _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        ra = register_allocation({}, edges, II, register_count, nodes=nodes, connections=connections)
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": II,
            "mapping": {},
            "register_allocation": ra,
            "clauses": 0,
            "elapsed_s": perf_counter() - started,
        }

    joint = _build_joint_sat_ra_cnf(nodes, edges, connections, II, register_count)
    if joint["unsat"]:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "register_allocation": None,
            "clauses": 0,
            "failure_reason": joint["failure_reason"],
            "elapsed_s": perf_counter() - started,
        }

    with Solver(name=solver_name, bootstrap_with=joint["clauses"]) as solver:
        sat = solver.solve()
        if not sat:
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "II": II,
                "mapping": None,
                "register_allocation": None,
                "clauses": len(joint["clauses"]),
                "failure_reason": "JOINT_SAT_RA_UNSAT",
                "elapsed_s": perf_counter() - started,
            }
        model = solver.get_model()

    _, mapping, folded, ra = _decode_and_verify_ra(
        model, joint["var_info"], nodes, edges, connections, II, joint["horizon"], register_count
    )
    if ra.get("status") != STATUS_PROVEN_FEASIBLE or ra.get("proven_feasible") is not True:
        raise AssertionError(f"Joint SAT-RA produced RA-infeasible model: {ra}")

    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "mapping": mapping,
        "folded_mapping": folded,
        "register_allocation": ra,
        "clauses": len(joint["clauses"]),
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# G06: Minimize storage lifetime at fixed feasible II
# =====================================================================


def _live_range_metrics(ra):
    """Return ``(total_span, max_span)`` across all PE live ranges in ``ra``."""
    lr = (ra or {}).get("live_ranges") or {}
    spans = [end - start for pe_map in lr.values() for start, end in pe_map.values()]
    return (sum(spans), max(spans, default=0))


def minimize_storage_lifetime_fixed_ii(
    nodes, edges, connections, II, register_count, *, objective="total", solver_name="g3"
):
    """Iteratively minimize total or max live-range span at fixed ``II`` (G06)."""
    if objective not in ("total", "max"):
        raise ValueError("objective must be 'total' or 'max'")
    _check_int(II, 1, "II")
    _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        ra = register_allocation({}, edges, II, register_count, nodes=nodes, connections=connections)
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": II,
            "mapping": {},
            "register_allocation": ra,
            "total_span": 0,
            "max_span": 0,
            "iterations": 0,
        }

    joint = _build_joint_sat_ra_cnf(nodes, edges, connections, II, register_count)
    if joint["unsat"]:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "register_allocation": None,
            "total_span": None,
            "max_span": None,
            "iterations": 0,
        }

    clauses = list(joint["clauses"])
    top_id = joint["next_var"] - 1
    all_slot_vars = list(joint["live_slot"].values())
    by_node_slots = defaultdict(list)
    for (u, _, _), v in joint["live_slot"].items():
        by_node_slots[u].append(v)

    best = None
    iterations = 0
    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        while solver.solve():
            iterations += 1
            model = solver.get_model()
            _, mapping, folded, ra = _decode_and_verify_ra(
                model, joint["var_info"], nodes, edges, connections,
                II, joint["horizon"], register_count,
            )
            if ra.get("status") != STATUS_PROVEN_FEASIBLE:
                raise AssertionError("Joint SAT-RA witness failed RA")
            tot_span, max_span = _live_range_metrics(ra)
            cur_obj = tot_span if objective == "total" else max_span
            if best is None or cur_obj < best["obj"]:
                best = {
                    "obj": cur_obj,
                    "total_span": tot_span,
                    "max_span": max_span,
                    "mapping": mapping,
                    "folded_mapping": folded,
                    "register_allocation": ra,
                }
            if cur_obj == 0:
                break
            bound = cur_obj - 1
            if objective == "total":
                if len(all_slot_vars) > bound:
                    card = CardEnc.atmost(lits=all_slot_vars, bound=bound, top_id=top_id)
                    top_id = max(top_id, card.nv)
                    for cl in card.clauses:
                        solver.add_clause(cl)
            else:
                for u_lits in by_node_slots.values():
                    if len(u_lits) > bound:
                        card = CardEnc.atmost(lits=u_lits, bound=bound, top_id=top_id)
                        top_id = max(top_id, card.nv)
                        for cl in card.clauses:
                            solver.add_clause(cl)

    if best is None:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "register_allocation": None,
            "total_span": None,
            "max_span": None,
            "iterations": iterations,
        }

    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "objective": objective,
        "mapping": best["mapping"],
        "folded_mapping": best["folded_mapping"],
        "register_allocation": best["register_allocation"],
        "total_span": best["total_span"],
        "max_span": best["max_span"],
        "iterations": iterations,
    }


# =====================================================================
# G07: Periodic register reuse audit + coloring fallback
# =====================================================================


def audit_periodic_register_reuse(allocation_result, live_ranges, II, *, register_count=None):
    """Audit periodic register reuse and invoke exact coloring fallback on invalid/missing input (G07)."""
    _check_int(II, 1, "II")
    graphs = build_interference_graphs(live_ranges, II)
    alloc_map = (allocation_result or {}).get("allocation") or {}

    issues = []
    used_regs_per_pe = {}
    reuse_savings = 0
    reused_registers = 0

    for pe, pe_ranges in sorted(live_ranges.items()):
        pe_alloc = alloc_map.get(pe)
        if pe_alloc is None or set(pe_alloc) != set(pe_ranges):
            issues.append(f"PE {pe}: allocation keys mismatch")
            continue
        reg_holders = defaultdict(list)
        for u, interval in pe_ranges.items():
            r = pe_alloc[u]
            if isinstance(r, bool) or not isinstance(r, int) or r < 0:
                issues.append(f"PE {pe} node {u}: invalid register {r!r}")
                continue
            if register_count is not None and r >= register_count:
                issues.append(f"PE {pe} node {u}: register {r} >= R={register_count}")
                continue
            for prev_u in reg_holders[r]:
                if is_overlap(pe_ranges[prev_u], interval, II, rw_order="read_before_write"):
                    issues.append(f"PE {pe} reg {r}: periodic overlap between {prev_u} and {u}")
            reg_holders[r].append(u)

        distinct = len(reg_holders)
        used_regs_per_pe[pe] = distinct
        reuse_savings += max(0, len(pe_ranges) - distinct)
        reused_registers += sum(1 for holders in reg_holders.values() if len(holders) >= 2)

    if not issues:
        return {
            "valid": True,
            "issues": [],
            "used_registers_per_pe": used_regs_per_pe,
            "max_registers_used": max(used_regs_per_pe.values(), default=0),
            "reuse_savings": reuse_savings,
            "reused_registers": reused_registers,
            "fallback_used": False,
            "allocation": {pe: dict(alloc_map[pe]) for pe in live_ranges},
        }

    # Exact coloring fallback
    max_r = register_count if register_count is not None else max(
        (len(pe_ranges) for pe_ranges in live_ranges.values()), default=0
    )
    repaired = {}
    fallback_regs = {}
    fallback_savings = 0
    fallback_reused = 0
    for pe in sorted(graphs):
        res = exact_color_interference_graph(graphs[pe], max_r)
        if res["status"] != STATUS_PROVEN_FEASIBLE:
            return {
                "valid": False,
                "issues": issues,
                "fallback_used": True,
                "fallback_status": res["status"],
                "allocation": None,
            }
        coloring = res["coloring"]
        repaired[pe] = coloring
        counts = defaultdict(int)
        for r in coloring.values():
            counts[r] += 1
        fallback_regs[pe] = len(counts)
        fallback_savings += max(0, len(coloring) - len(counts))
        fallback_reused += sum(1 for c in counts.values() if c >= 2)

    return {
        "valid": False,
        "issues": issues,
        "fallback_used": True,
        "fallback_status": STATUS_PROVEN_FEASIBLE,
        "allocation": repaired,
        "used_registers_per_pe": fallback_regs,
        "max_registers_used": max(fallback_regs.values(), default=0),
        "reuse_savings": fallback_savings,
        "reused_registers": fallback_reused,
    }


# =====================================================================
# G11: Interference graph coloring (greedy / dsatur / exact_bnb)
# =====================================================================


def color_interference_graph(graph, R, method="dsatur"):
    """Color undirected ``graph`` with ``<= R`` colors using ``greedy``, ``dsatur``, or ``exact_bnb`` (G11).

    Heuristics (``greedy``, ``dsatur``) return ``STATUS_UNKNOWN`` on failure and NEVER claim
    infeasibility; ``exact_bnb`` certifies ``STATUS_PROVEN_INFEASIBLE``.
    """
    _check_int(R, 0, "R")
    if method not in ("greedy", "dsatur", "exact_bnb"):
        raise ValueError(f"unknown coloring method: {method}")

    if method == "exact_bnb":
        res = exact_color_interference_graph(graph, R)
        return {
            "status": res["status"],
            "coloring": res["coloring"],
            "method": method,
            "proven_feasible": res["status"] == STATUS_PROVEN_FEASIBLE,
            "proven_infeasible": res["status"] == STATUS_PROVEN_INFEASIBLE,
        }

    if not graph:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "coloring": {},
            "method": method,
            "proven_feasible": True,
            "proven_infeasible": False,
        }
    if R == 0:
        return {
            "status": STATUS_UNKNOWN,
            "coloring": None,
            "method": method,
            "proven_feasible": False,
            "proven_infeasible": False,
        }
    for u, nbrs in graph.items():
        if u in nbrs:
            return {
                "status": STATUS_UNKNOWN,
                "coloring": None,
                "method": method,
                "proven_feasible": False,
                "proven_infeasible": False,
            }

    nodes = sorted(graph, key=lambda u: (-len(graph[u]), str(u)))
    coloring = {}
    if method == "greedy":
        for u in nodes:
            used = {coloring[v] for v in graph[u] if v in coloring}
            choice = next((c for c in range(R) if c not in used), None)
            if choice is None:
                return {
                    "status": STATUS_UNKNOWN,
                    "coloring": None,
                    "method": method,
                    "proven_feasible": False,
                    "proven_infeasible": False,
                }
            coloring[u] = choice
    else:  # heuristic DSATUR (no backtracking)
        uncolored = set(nodes)
        deg = {u: len(graph[u]) for u in nodes}
        while uncolored:
            u = max(
                uncolored,
                key=lambda x: (
                    len({coloring[v] for v in graph[x] if v in coloring}),
                    deg[x],
                    -nodes.index(x),
                ),
            )
            used = {coloring[v] for v in graph[u] if v in coloring}
            choice = next((c for c in range(R) if c not in used), None)
            if choice is None:
                return {
                    "status": STATUS_UNKNOWN,
                    "coloring": None,
                    "method": method,
                    "proven_feasible": False,
                    "proven_infeasible": False,
                }
            coloring[u] = choice
            uncolored.remove(u)

    if not verify_coloring(graph, coloring, R):
        raise AssertionError("heuristic coloring failed verification")
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "coloring": coloring,
        "method": method,
        "proven_feasible": True,
        "proven_infeasible": False,
    }


# =====================================================================
# G12: SAT graph coloring with color-0 symmetry anchor
# =====================================================================


def sat_color_interference_graph(graph, R, *, solver_name="g3"):
    """Exact SAT boolean R-coloring with color-0 symmetry anchor (G12)."""
    _check_int(R, 0, "R")
    if not graph:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "coloring": {},
            "proven_feasible": True,
            "proven_infeasible": False,
            "clauses": 0,
        }
    if R == 0 or any(u in nbrs for u, nbrs in graph.items()):
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "coloring": None,
            "proven_feasible": False,
            "proven_infeasible": True,
            "clauses": 0,
        }

    nodes = sorted(graph, key=lambda u: (-len(graph[u]), str(u)))
    x = {}
    nxt = 1
    for u in nodes:
        for c in range(R):
            x[(u, c)] = nxt
            nxt += 1

    clauses = []
    for u in nodes:
        lits = [x[(u, c)] for c in range(R)]
        clauses.append(lits)
        amo_gen, nxt = iter_amo_clauses(lits, nxt, mode="hybrid", threshold=6)
        clauses.extend(amo_gen)

    seen_edges = set()
    for u in nodes:
        for v in graph[u]:
            edge = (u, v) if str(u) <= str(v) else (v, u)
            if edge in seen_edges:
                continue
            seen_edges.add(edge)
            for c in range(R):
                clauses.append([-x[(u, c)], -x[(v, c)]])

    # Color-0 symmetry anchor on highest-degree vertex (and color-1 on highest-deg neighbor)
    u0 = nodes[0]
    clauses.append([x[(u0, 0)]])
    if R >= 2 and graph[u0]:
        u1 = max(graph[u0], key=lambda v: (len(graph[v]), -nodes.index(v)))
        clauses.append([x[(u1, 1)]])

    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        sat = solver.solve()
        if not sat:
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "coloring": None,
                "proven_feasible": False,
                "proven_infeasible": True,
                "clauses": len(clauses),
            }
        model = set(solver.get_model())

    coloring = {}
    for u in nodes:
        for c in range(R):
            if x[(u, c)] in model:
                coloring[u] = c
                break
    if not verify_coloring(graph, coloring, R):
        raise AssertionError("SAT coloring failed verification")
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "coloring": coloring,
        "proven_feasible": True,
        "proven_infeasible": False,
        "clauses": len(clauses),
    }


# =====================================================================
# G13: Cyclic register pressure interval-sweep lower bound
# =====================================================================


def cyclic_register_pressure_lb(live_ranges_by_pe, II, register_count=None):
    """Exact interval-sweep max simultaneous overlap lower bound for cyclic intervals (G13).

    Supports fast rejection when ``register_count`` is supplied and ``lower_bound > register_count``.
    """
    _check_int(II, 1, "II")
    if register_count is not None:
        _check_int(register_count, 0, "register_count")

    per_pe = {}
    peak_cycles = {}
    for pe, pe_ranges in sorted(live_ranges_by_pe.items()):
        counts = [0] * II
        for _, (start, end) in pe_ranges.items():
            length = end - start
            if length <= 0:
                continue
            if length >= II:
                for c in range(II):
                    counts[c] += 1
            else:
                for step in range(length):
                    counts[(start + step) % II] += 1
        max_c = max(counts, default=0)
        per_pe[pe] = max_c
        peak_cycles[pe] = [c for c, val in enumerate(counts) if val == max_c and max_c > 0]

    global_lb = max(per_pe.values(), default=0)
    rejected = register_count is not None and global_lb > register_count
    return {
        "lower_bound": global_lb,
        "per_pe": per_pe,
        "peak_cycles": peak_cycles,
        "rejected": rejected,
        "status": STATUS_PROVEN_INFEASIBLE if rejected else STATUS_UNKNOWN,
    }


# =====================================================================
# G14: Routing vs register tradeoff analyzer
# =====================================================================


def analyze_routing_register_tradeoff(nodes, edges, connections, II, R, *, max_hops=2, solver_name="g3"):
    """Compare storage (IR demand/span) vs hop-occupancy cost under ``R`` contract (G14)."""
    _check_int(II, 1, "II")
    _check_int(R, 0, "R")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    direct = solve_with_ra_priority(nodes, edges, connections, II, R, solver_name=solver_name)
    direct_feasible = direct["status"] == STATUS_PROVEN_FEASIBLE
    direct_span = 0
    direct_regs = 0
    direct_hops = 0
    if direct_feasible:
        direct_span, _ = _live_range_metrics(direct["register_allocation"])
        direct_regs = sum(
            1 for r in direct["register_allocation"]["outregs"].values() if r >= 0
        )
        m = direct["mapping"]
        direct_hops = sum(1 for u, v, _ in edges if m[u][0] != m[v][0])

    # Route-enabled option (R scope, zero same-PE IRs if cross-PE routed or buffered)
    routed = solve_sat_routing_bounded(nodes, edges, connections, II, max_hops=max_hops, solver_name=solver_name)
    routed_feasible = routed["status"] == STATUS_PROVEN_FEASIBLE
    routed_hops = routed.get("total_hops") if routed_feasible else None
    routed_occupancy = routed.get("route_slot_occupancy") if routed_feasible else None

    if direct_feasible and routed_feasible:
        rec = "DIRECT_PREFERRED" if direct_regs == 0 or (routed_occupancy or 0) > direct_span else "TRADEOFF"
    elif direct_feasible:
        rec = "DIRECT_ONLY"
    elif routed_feasible:
        rec = "ROUTING_REQUIRED"
    else:
        rec = "INFEASIBLE"

    return {
        "II": II,
        "R": R,
        "direct_feasible": direct_feasible,
        "direct_ir_producers": direct_regs if direct_feasible else None,
        "direct_live_span": direct_span if direct_feasible else None,
        "direct_hops": direct_hops if direct_feasible else None,
        "routed_feasible": routed_feasible,
        "routed_hops": routed_hops,
        "routed_occupancy": routed_occupancy,
        "recommendation": rec,
    }


# =====================================================================
# H01: Virtual route-node edge subdivision (R scope)
# =====================================================================


def subdivide_edges_with_route_nodes(
    nodes, edges, connections, max_hops=2, *, target_edges=None, hops_per_edge=None
):
    """Subdivide selected (or all) edges into explicit virtual route nodes (H01, R scope).

    Preserves original dependency distance sum ``sum(sub_distances) == d`` and minimum
    hop latency ``sum(1) == k``.
    """
    _check_int(max_hops, 1, "max_hops")
    nodes, edges = _checked_graph(nodes, edges)
    _checked_connections(connections)

    if max_hops == 1:
        return {
            "nodes": nodes,
            "edges": edges,
            "route_nodes": (),
            "edge_chains": {e: (e,) for e in edges},
            "scope": "R_ROUTE_SUBDIVIDE",
        }

    target_set = set(target_edges) if target_edges is not None else None
    existing = set(nodes)
    new_nodes = list(nodes)
    route_nodes = []
    new_edges = []
    edge_chains = {}

    for idx, edge in enumerate(edges):
        u, v, d = edge
        if hops_per_edge is not None and edge in hops_per_edge:
            k = hops_per_edge[edge]
        elif target_set is None or edge in target_set:
            k = max_hops
        else:
            k = 1
        _check_int(k, 1, "hops")
        if k == 1:
            new_edges.append(edge)
            edge_chains[edge] = (edge,)
            continue

        chain_nodes = [u]
        for h in range(1, k):
            cand = f"__route_{idx}_{h}"
            while cand in existing:
                cand = f"{cand}_r"
            existing.add(cand)
            new_nodes.append(cand)
            route_nodes.append(cand)
            chain_nodes.append(cand)
        chain_nodes.append(v)

        chain_edges = []
        for pos in range(k):
            sub_d = d if pos == k - 1 else 0
            sub_e = (chain_nodes[pos], chain_nodes[pos + 1], sub_d)
            new_edges.append(sub_e)
            chain_edges.append(sub_e)
        edge_chains[edge] = tuple(chain_edges)

    return {
        "nodes": tuple(new_nodes),
        "edges": tuple(new_edges),
        "route_nodes": tuple(route_nodes),
        "edge_chains": edge_chains,
        "scope": "R_ROUTE_SUBDIVIDE",
    }


# =====================================================================
# H02: Time-expanded multi-hop space-time routing & validator
# =====================================================================


def validate_spacetime_routes(mapping, routes, edges, connections, II, max_hops=None):
    """Independent validator for multi-hop space-time routes (H02, R scope)."""
    _check_int(II, 1, "II")
    if max_hops is not None:
        _check_int(max_hops, 1, "max_hops")
    connections = _checked_connections(connections)

    reasons = []
    compute_slots = {}
    for node, (pe, t) in mapping.items():
        if pe not in connections:
            reasons.append({"kind": "unknown_pe", "node": node, "pe": pe})
            continue
        slot = (pe, t % II)
        if slot in compute_slots:
            reasons.append({"kind": "compute_collision", "slot": slot, "nodes": (compute_slots[slot], node)})
        compute_slots[slot] = node

    # Track modulo-cycle router PE and directed link ownership by producer node
    router_slot_owner = {}
    link_slot_owner = {}

    for edge in edges:
        if edge not in routes:
            reasons.append({"kind": "missing_route", "edge": edge})
            continue
        u, v, d = edge
        path = routes[edge]
        if not path or path[0] != mapping[u]:
            reasons.append({"kind": "bad_start", "edge": edge})
            continue
        pe_v, t_v = mapping[v]
        t_target = t_v + d * II
        if path[-1] != (pe_v, t_target):
            reasons.append({"kind": "bad_end", "edge": edge, "expected": (pe_v, t_target), "got": path[-1]})
            continue
        if len(path) < 2:
            reasons.append({"kind": "non_positive_delay", "edge": edge})
            continue

        hops = 0
        for idx in range(len(path) - 1):
            pe_a, t_a = path[idx]
            pe_b, t_b = path[idx + 1]
            if t_b != t_a + 1:
                reasons.append({"kind": "non_unit_step", "edge": edge, "step": idx})
                break
            if pe_a != pe_b:
                hops += 1
                if pe_b not in connections.get(pe_a, set()):
                    reasons.append({"kind": "bad_link", "edge": edge, "from": pe_a, "to": pe_b})
                    break
                lslot = (pe_a, pe_b, t_a % II)
                prev_u = link_slot_owner.get(lslot)
                if prev_u is not None and prev_u != u:
                    reasons.append({"kind": "link_collision", "slot": lslot, "edges_from": (prev_u, u)})
                link_slot_owner[lslot] = u

            # Intermediate occupancy check at idx + 1 if not final arrival
            if idx + 1 < len(path) - 1:
                rslot = (pe_b, t_b % II)
                if rslot in compute_slots and compute_slots[rslot] != u:
                    reasons.append({"kind": "compute_route_collision", "edge": edge, "slot": rslot})
                prev_owner = router_slot_owner.get(rslot)
                if prev_owner is not None and prev_owner != u:
                    reasons.append({"kind": "router_collision", "edge": edge, "slot": rslot})
                router_slot_owner[rslot] = u

        if max_hops is not None and hops > max_hops:
            reasons.append({"kind": "max_hops_exceeded", "edge": edge, "hops": hops, "max_hops": max_hops})

    return not reasons, reasons


def _find_edge_spacetime_path(
    u, pe_s, t_s, pe_d, t_target, connections, II, max_hops,
    compute_slots, router_slot_owner, link_slot_owner, *,
    link_cap=1, link_loads=None, allow_same_pe_wait=True,
):
    """Shortest space-time path from ``(pe_s, t_s)`` to ``(pe_d, t_target)`` respecting collisions."""
    delta = t_target - t_s
    if delta < 1:
        return None
    # State: (cost, hops, t, pe, path)
    pq = [(0, 0, t_s, pe_s, [(pe_s, t_s)])]
    best_seen = {(pe_s, t_s, 0): 0}

    while pq:
        cost, hops, t, pe, path = heapq.heappop(pq)
        if t == t_target:
            if pe == pe_d:
                return path
            continue
        rem = t_target - t
        t_next = t + 1

        # Wait on current PE (only when same-PE or idle router wait)
        if allow_same_pe_wait or pe != pe_s:
            rslot = (pe, t_next % II)
            is_final = (t_next == t_target and pe == pe_d)
            comp_owner = compute_slots.get(rslot)
            rout_owner = router_slot_owner.get(rslot)
            wait_ok = (
                is_final
                or ((comp_owner is None or comp_owner == u) and (rout_owner is None or rout_owner == u))
            )
            if wait_ok:
                state = (pe, t_next, hops)
                ncost = cost + 1
                if ncost < best_seen.get(state, 10**9):
                    best_seen[state] = ncost
                    heapq.heappush(pq, (ncost, hops, t_next, pe, path + [(pe, t_next)]))

        # Traverse outgoing link if hop budget remains
        if hops + 1 <= max_hops:
            for pe_next in sorted(connections.get(pe, ())):
                if pe_next == pe:
                    continue
                is_final = (t_next == t_target and pe_next == pe_d)
                if not is_final:
                    rslot = (pe_next, t_next % II)
                    comp_owner = compute_slots.get(rslot)
                    rout_owner = router_slot_owner.get(rslot)
                    if comp_owner is not None and comp_owner != u:
                        continue
                    if rout_owner is not None and rout_owner != u:
                        continue
                lslot = (pe, pe_next, t % II)
                if link_loads is not None:
                    # link_loads tracks distinct producers on lslot
                    producers = link_loads.get(lslot, set())
                    if u not in producers and len(producers) >= link_cap:
                        continue
                    load_pen = len(producers) * 10
                else:
                    owner = link_slot_owner.get(lslot)
                    if owner is not None and owner != u:
                        continue
                    load_pen = 0
                # Admissible lower bound check: even 1 hop/cycle can't fix > rem hops
                if rem >= 1:
                    state = (pe_next, t_next, hops + 1)
                    ncost = cost + 100 + load_pen
                    if ncost < best_seen.get(state, 10**9):
                        best_seen[state] = ncost
                        heapq.heappush(
                            pq, (ncost, hops + 1, t_next, pe_next, path + [(pe_next, t_next)])
                        )
    return None


def _bounded_hop_time_domains(nodes, edges, II, max_hops):
    """Compute exact component-relative time domains for bounded-hop delay ``1..max_hops*II``."""
    if max_hops == 1:
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
        return domains, horizon
    if not nodes:
        return {}, 0

    components = _weak_components(nodes, edges)
    node_to_comp = {node: idx for idx, comp in enumerate(components) for node in comp}
    comp_edges = [[] for _ in components]
    for edge in edges:
        comp_edges[node_to_comp[edge[0]]].append(edge)

    domains = {}
    for idx, comp in enumerate(components):
        diff_edges = []
        has_zero_incoming = set()
        for src, dst, d in comp_edges[idx]:
            diff_edges.append((src, dst, (max_hops - d) * II))
            diff_edges.append((dst, src, d * II - 1))
            if d == 0 and src != dst:
                has_zero_incoming.add(dst)

        potentials = {node: 0 for node in comp}
        size = len(comp)
        for step in range(size):
            changed = False
            for src, dst, w in diff_edges:
                if potentials[src] + w < potentials[dst]:
                    potentials[dst] = potentials[src] + w
                    changed = True
            if not changed:
                break
            if step == size - 1:
                return None, 0

        fwd_adj = {node: [] for node in comp}
        rev_adj = {node: [] for node in comp}
        for src, dst, w in diff_edges:
            red_w = w + potentials[src] - potentials[dst]
            fwd_adj[src].append((dst, red_w))
            rev_adj[dst].append((src, red_w))

        lb, ub = {}, {}
        for cand in comp:
            if cand in has_zero_incoming:
                continue
            d_from = _dijkstra(comp, fwd_adj, cand, potentials, reverse_sign=1)
            if any(d_from[u] < 0 for u in comp):
                continue
            d_to = _dijkstra(comp, rev_adj, cand, potentials, reverse_sign=-1)
            for node in comp:
                cand_lb = max(0, -d_to[node])
                cand_ub = d_from[node]
                if node not in lb or cand_lb < lb[node]:
                    lb[node] = cand_lb
                if node not in ub or cand_ub > ub[node]:
                    ub[node] = cand_ub

        phase_slack = 0 if idx == 0 else II - 1
        for node in comp:
            domains[node] = range(lb[node], ub[node] + phase_slack + 1)

    horizon = max((dom.stop for dom in domains.values()), default=0)
    return domains, horizon


def _enumerate_single_edge_paths(
    u, pe_s, t_s, pe_d, t_target, connections, dists, II, max_hops, compute_slots, *, max_paths=512
):
    """Enumerate resource-distinct valid space-time paths for one edge ordered by hop count."""
    delta = t_target - t_s
    if delta < 1:
        return [], True
    min_dist = dists[pe_s].get(pe_d)
    if min_dist is None or min_dist > max_hops or min_dist > delta:
        return [], True

    seen_sigs = {}
    complete = True

    for hop_cap in range(min_dist, min(max_hops, delta) + 1):
        visited = set()
        stack = [(pe_s, t_s, 0, [(pe_s, t_s)], frozenset(), frozenset())]
        while stack:
            pe, t, hops, path, links, rslots = stack.pop()
            if t == t_target:
                if pe == pe_d and hops == hop_cap:
                    sig = (links, rslots)
                    if sig not in seen_sigs:
                        seen_sigs[sig] = (hops, links, rslots, path)
                        if len(seen_sigs) >= max_paths:
                            complete = False
                            break
                continue

            rem = t_target - t
            t_next = t + 1
            rem_after = rem - 1
            rem_hops = hop_cap - hops

            # Branch 1: wait on current PE (if enough cycles remain for min hops to dest)
            d_cur = dists[pe].get(pe_d)
            if d_cur is not None and d_cur <= rem_hops and d_cur <= rem_after:
                is_final = (t_next == t_target and pe == pe_d)
                rslot = (pe, t_next % II)
                if is_final or compute_slots.get(rslot) in (None, u):
                    nxt_rslots = rslots if is_final else (rslots | {rslot})
                    state = (pe, t_next, hops, links, nxt_rslots)
                    if state not in visited:
                        visited.add(state)
                        stack.append((pe, t_next, hops, path + [(pe, t_next)], links, nxt_rslots))

            # Branch 2: traverse outgoing link
            if hops + 1 <= hop_cap:
                for pe_next in reversed(sorted(connections.get(pe, ()))):
                    if pe_next == pe:
                        continue
                    d_nxt = dists[pe_next].get(pe_d)
                    if d_nxt is None or d_nxt > rem_hops - 1 or d_nxt > rem_after:
                        continue
                    is_final = (t_next == t_target and pe_next == pe_d)
                    rslot = (pe_next, t_next % II)
                    if not is_final and compute_slots.get(rslot) not in (None, u):
                        continue
                    nxt_rslots = rslots if is_final else (rslots | {rslot})
                    nxt_links = links | {(pe, pe_next, t % II)}
                    state = (pe_next, t_next, hops + 1, nxt_links, nxt_rslots)
                    if state not in visited:
                        visited.add(state)
                        stack.append((pe_next, t_next, hops + 1, path + [(pe_next, t_next)], nxt_links, nxt_rslots))
        if not complete:
            break

    cands = sorted(seen_sigs.values(), key=lambda c: (c[0], len(c[2]), len(c[1]), c[3]))
    return cands, complete


def _backtrack_route_edges(edges, edge_cands, *, optimize_hops=False, max_steps=50000):
    """MRV + forward-checking bounded backtracking over multi-edge space-time routes."""
    num_edges = len(edges)
    producers = [e[0] for e in edges]
    router_owner = {}
    link_owner = {}
    chosen = [None] * num_edges
    unassigned = set(range(num_edges))
    steps = [0]
    budget_hit = [False]
    best = [None]  # (total_hops, list_of_paths, route_slot_occupancy)

    def compatible(e_idx, cand):
        u = producers[e_idx]
        _, links, rslots, _ = cand
        for ls in links:
            entry = link_owner.get(ls)
            if entry is not None and entry[0] != u:
                return False
        for rs in rslots:
            entry = router_owner.get(rs)
            if entry is not None and entry[0] != u:
                return False
        return True

    def place(e_idx, cand):
        u = producers[e_idx]
        _, links, rslots, _ = cand
        for ls in links:
            entry = link_owner.get(ls)
            if entry is None:
                link_owner[ls] = [u, 1]
            else:
                entry[1] += 1
        for rs in rslots:
            entry = router_owner.get(rs)
            if entry is None:
                router_owner[rs] = [u, 1]
            else:
                entry[1] += 1

    def unplace(cand):
        _, links, rslots, _ = cand
        for ls in links:
            entry = link_owner[ls]
            entry[1] -= 1
            if entry[1] == 0:
                del link_owner[ls]
        for rs in rslots:
            entry = router_owner[rs]
            entry[1] -= 1
            if entry[1] == 0:
                del router_owner[rs]

    def dfs(cur_hops):
        if steps[0] >= max_steps:
            budget_hit[0] = True
            return False
        steps[0] += 1

        if not unassigned:
            paths = [chosen[i][3] for i in range(num_edges)]
            if best[0] is None or cur_hops < best[0][0]:
                best[0] = (cur_hops, paths, len(router_owner))
            return (not optimize_hops) or (cur_hops == 0)

        best_e = None
        best_cands = None
        lb_rem = 0
        for e_idx in unassigned:
            cands = [c for c in edge_cands[e_idx] if compatible(e_idx, c)]
            if not cands:
                return False
            lb_rem += cands[0][0]
            if best_cands is None or len(cands) < len(best_cands):
                best_e = e_idx
                best_cands = cands

        if optimize_hops and best[0] is not None and cur_hops + lb_rem >= best[0][0]:
            return False

        unassigned.remove(best_e)
        min_e_hops = best_cands[0][0]
        for cand in best_cands:
            if optimize_hops and best[0] is not None and cur_hops + cand[0] + (lb_rem - min_e_hops) >= best[0][0]:
                break
            chosen[best_e] = cand
            place(best_e, cand)
            done = dfs(cur_hops + cand[0])
            unplace(cand)
            chosen[best_e] = None
            if done:
                unassigned.add(best_e)
                return True
            if budget_hit[0]:
                break
        unassigned.add(best_e)
        return False

    dfs(0)
    return best[0], not budget_hit[0]


def find_multihop_spacetime_routes(
    mapping, edges, connections, II, max_hops=3, *, optimize_hops=False, max_search_steps=50000
):
    """Find collision-free multi-hop space-time routes for a given ``mapping`` (H02, R scope)."""
    _check_int(II, 1, "II")
    _check_int(max_hops, 1, "max_hops")
    connections = _checked_connections(connections)

    compute_slots = {}
    for node, (pe, t) in mapping.items():
        if pe not in connections:
            return {"feasible": False, "complete": True, "routes": None, "reason": f"unknown PE {pe}"}
        slot = (pe, t % II)
        if slot in compute_slots:
            return {"feasible": False, "complete": True, "routes": None, "reason": f"compute collision at {slot}"}
        compute_slots[slot] = node

    if not edges:
        return {
            "feasible": True,
            "complete": True,
            "routes": {},
            "total_hops": 0,
            "route_slot_occupancy": 0,
        }

    # Fast greedy pass when any valid routing suffices
    if not optimize_hops:
        router_slot_owner = {}
        link_slot_owner = {}
        routes = {}
        total_hops = 0
        greedy_ok = True
        for edge in edges:
            u, v, d = edge
            pe_s, t_s = mapping[u]
            pe_d, t_d = mapping[v]
            path = _find_edge_spacetime_path(
                u, pe_s, t_s, pe_d, t_d + d * II, connections, II, max_hops,
                compute_slots, router_slot_owner, link_slot_owner,
            )
            if path is None:
                greedy_ok = False
                break
            routes[edge] = path
            for idx in range(len(path) - 1):
                pe_a, t_a = path[idx]
                pe_b, t_b = path[idx + 1]
                if pe_a != pe_b:
                    total_hops += 1
                    link_slot_owner[(pe_a, pe_b, t_a % II)] = u
                if idx + 1 < len(path) - 1:
                    router_slot_owner[(pe_b, t_b % II)] = u
        if greedy_ok:
            ok, reasons = validate_spacetime_routes(mapping, routes, edges, connections, II, max_hops=max_hops)
            if not ok:
                raise AssertionError(f"internal spacetime router produced invalid route: {reasons}")
            return {
                "feasible": True,
                "complete": True,
                "routes": routes,
                "total_hops": total_hops,
                "route_slot_occupancy": len(router_slot_owner),
            }

    # Exact bounded backtracking multi-edge router
    dists = _shortest_hop_distances(connections)
    edge_cands = []
    enum_complete = True
    for edge in edges:
        u, v, d = edge
        pe_s, t_s = mapping[u]
        pe_d, t_d = mapping[v]
        cands, ec_complete = _enumerate_single_edge_paths(
            u, pe_s, t_s, pe_d, t_d + d * II, connections, dists, II, max_hops, compute_slots
        )
        if not cands:
            if ec_complete:
                return {"feasible": False, "complete": True, "routes": None, "failed_edge": edge}
            return {"feasible": False, "complete": False, "routes": None, "failed_edge": edge}
        enum_complete = enum_complete and ec_complete
        edge_cands.append(cands)

    best, search_complete = _backtrack_route_edges(
        edges, edge_cands, optimize_hops=optimize_hops, max_steps=max_search_steps
    )
    if best is None:
        return {
            "feasible": False,
            "complete": enum_complete and search_complete,
            "routes": None,
        }

    total_hops, paths, occ = best
    routes = {edges[i]: paths[i] for i in range(len(edges))}
    ok, reasons = validate_spacetime_routes(mapping, routes, edges, connections, II, max_hops=max_hops)
    if not ok:
        raise AssertionError(f"internal spacetime router produced invalid route: {reasons}")
    is_complete = (not optimize_hops) or (total_hops == 0) or (enum_complete and search_complete)
    return {
        "feasible": True,
        "complete": is_complete,
        "routes": routes,
        "total_hops": total_hops,
        "route_slot_occupancy": occ,
    }


# =====================================================================
# H03: Bounded-hop SAT routing formulation (R scope)
# =====================================================================


def solve_sat_routing_bounded(nodes, edges, connections, II, max_hops=2, *, solver_name="g3"):
    """Exact bounded-hop SAT placement + routing solver on tiny grids (H03, R scope)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    _check_int(max_hops, 1, "max_hops")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": II,
            "mapping": {},
            "routes": {},
            "total_hops": 0,
            "route_slot_occupancy": 0,
            "elapsed_s": perf_counter() - started,
        }

    if max_hops == 1:
        prob = _build_no_sym_cnf(nodes, edges, connections, II)
        if prob["unsat"]:
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "II": II,
                "mapping": None,
                "routes": None,
                "elapsed_s": perf_counter() - started,
            }
        with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
            while solver.solve():
                model = solver.get_model()
                selected = get_selected_literals(model, prob["var_info"], nodes)
                mapping = decode_mapping(selected, prob["var_info"], II, prob["horizon"])
                routed = find_multihop_spacetime_routes(mapping, edges, connections, II, max_hops=1)
                if routed["feasible"]:
                    return {
                        "status": STATUS_PROVEN_FEASIBLE,
                        "II": II,
                        "mapping": mapping,
                        "routes": routed["routes"],
                        "total_hops": routed["total_hops"],
                        "route_slot_occupancy": routed["route_slot_occupancy"],
                        "elapsed_s": perf_counter() - started,
                    }
                if not routed.get("complete", True):
                    return {
                        "status": STATUS_UNKNOWN,
                        "II": II,
                        "mapping": None,
                        "routes": None,
                        "elapsed_s": perf_counter() - started,
                    }
                solver.add_clause(build_blocking_clause(selected))
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "routes": None,
            "elapsed_s": perf_counter() - started,
        }

    domains, _ = _bounded_hop_time_domains(nodes, edges, II, max_hops)
    if domains is None:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "routes": None,
            "elapsed_s": perf_counter() - started,
        }

    dists = _shortest_hop_distances(connections)
    pes = sorted(connections)

    nxt = 1
    x = {}
    var_to_info = {}
    for u in nodes:
        for pe in pes:
            for t in domains[u]:
                x[(u, pe, t)] = nxt
                var_to_info[nxt] = (u, pe, t)
                nxt += 1

    clauses = []
    for u in nodes:
        u_lits = [x[(u, pe, t)] for pe in pes for t in domains[u]]
        clauses.append(u_lits)
        amo_gen, nxt = iter_amo_clauses(u_lits, nxt, mode="hybrid", threshold=6)
        clauses.extend(amo_gen)

    for pe in pes:
        for cyc in range(II):
            slot_lits = [x[(u, pe, t)] for u in nodes for t in domains[u] if t % II == cyc]
            if len(slot_lits) >= 2:
                amo_gen, nxt = iter_amo_clauses(slot_lits, nxt, mode="hybrid", threshold=6)
                clauses.extend(amo_gen)

    for u, v, d in edges:
        for pe_u in pes:
            for t_u in domains[u]:
                lu = x[(u, pe_u, t_u)]
                allowed = []
                for pe_v in pes:
                    hd = dists[pe_u].get(pe_v)
                    if hd is None or hd > max_hops:
                        continue
                    min_delta = max(1, hd)
                    max_delta = max_hops * II
                    for t_v in domains[v]:
                        delta = t_v + d * II - t_u
                        if min_delta <= delta <= max_delta:
                            allowed.append(x[(v, pe_v, t_v)])
                clauses.append([-lu, *allowed])

    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        while solver.solve():
            model = set(solver.get_model())
            selected = [v for v in var_to_info if v in model]
            mapping = {var_to_info[v][0]: (var_to_info[v][1], var_to_info[v][2]) for v in selected}
            routed = find_multihop_spacetime_routes(mapping, edges, connections, II, max_hops=max_hops)
            if routed["feasible"]:
                return {
                    "status": STATUS_PROVEN_FEASIBLE,
                    "II": II,
                    "mapping": mapping,
                    "routes": routed["routes"],
                    "total_hops": routed["total_hops"],
                    "route_slot_occupancy": routed["route_slot_occupancy"],
                    "elapsed_s": perf_counter() - started,
                }
            if not routed.get("complete", True):
                return {
                    "status": STATUS_UNKNOWN,
                    "II": II,
                    "mapping": None,
                    "routes": None,
                    "elapsed_s": perf_counter() - started,
                }
            solver.add_clause([-v for v in selected])

    return {
        "status": STATUS_PROVEN_INFEASIBLE,
        "II": II,
        "mapping": None,
        "routes": None,
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# H05: Congestion-aware link-capacity router
# =====================================================================


def route_congestion_aware(mapping, edges, connections, II, link_cap=1, *, max_hops=3):
    """Link-capacity-enforced congestion-minimizing router (H05, R scope)."""
    _check_int(II, 1, "II")
    _check_int(link_cap, 1, "link_cap")
    _check_int(max_hops, 1, "max_hops")
    connections = _checked_connections(connections)

    compute_slots = {}
    for node, (pe, t) in mapping.items():
        slot = (pe, t % II)
        if slot in compute_slots:
            return {"feasible": False, "routes": None, "reason": "compute_collision"}
        compute_slots[slot] = node

    # Order hardest/longest edges first
    dists = _shortest_hop_distances(connections)
    ordered_edges = sorted(
        edges,
        key=lambda e: (-dists[mapping[e[0]][0]].get(mapping[e[1]][0], 999), str(e)),
    )

    router_slot_owner = {}
    link_loads = defaultdict(set)  # (pe_a, pe_b, t % II) -> set of producer nodes
    routes = {}
    total_hops = 0

    for edge in ordered_edges:
        u, v, d = edge
        pe_s, t_s = mapping[u]
        pe_d, t_d = mapping[v]
        path = _find_edge_spacetime_path(
            u, pe_s, t_s, pe_d, t_d + d * II, connections, II, max_hops,
            compute_slots, router_slot_owner, {},
            link_cap=link_cap, link_loads=link_loads,
        )
        if path is None:
            return {"feasible": False, "routes": None, "failed_edge": edge}
        routes[edge] = path
        for idx in range(len(path) - 1):
            pe_a, t_a = path[idx]
            pe_b, t_b = path[idx + 1]
            if pe_a != pe_b:
                total_hops += 1
                link_loads[(pe_a, pe_b, t_a % II)].add(u)
            if idx + 1 < len(path) - 1:
                router_slot_owner[(pe_b, t_b % II)] = u

    max_link_load = max((len(prods) for prods in link_loads.values()), default=0)
    if max_link_load > link_cap:
        raise AssertionError("link_cap invariant violated")

    return {
        "feasible": True,
        "routes": routes,
        "link_cap": link_cap,
        "max_link_load": max_link_load,
        "total_hops": total_hops,
        "link_loads": {k: len(val) for k, val in link_loads.items()},
    }


# =====================================================================
# H07: Joint place-and-route vs sequential place-then-route
# =====================================================================


def solve_joint_place_and_route(nodes, edges, connections, II, max_hops=2, *, solver_name="g3"):
    """Joint placement + routing vs sequential place-then-route with sound retry (H07)."""
    _check_int(II, 1, "II")
    _check_int(max_hops, 1, "max_hops")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    # 1. Sequential place-then-route on direct placements first, retrying on route failure
    seq_attempts = 0
    seq_res = None
    prob = _build_no_sym_cnf(nodes, edges, connections, II)
    if not prob["unsat"] and nodes:
        with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
            while solver.solve():
                seq_attempts += 1
                selected = get_selected_literals(solver.get_model(), prob["var_info"], nodes)
                mapping = decode_mapping(selected, prob["var_info"], II, prob["horizon"])
                routed = find_multihop_spacetime_routes(mapping, edges, connections, II, max_hops=max_hops)
                if routed["feasible"]:
                    seq_res = {"mapping": mapping, "routes": routed["routes"], "hops": routed["total_hops"]}
                    break
                if not routed.get("complete", True):
                    break
                solver.add_clause(build_blocking_clause(selected))

    # 2. Joint bounded-hop solver
    joint_res = solve_sat_routing_bounded(nodes, edges, connections, II, max_hops=max_hops, solver_name=solver_name)
    return {
        "status": joint_res["status"],
        "II": II,
        "max_hops": max_hops,
        "mapping": joint_res["mapping"],
        "routes": joint_res["routes"],
        "total_hops": joint_res.get("total_hops"),
        "sequential_found": seq_res is not None,
        "sequential_attempts": seq_attempts,
        "sequential_result": seq_res,
    }


# =====================================================================
# H08: Adaptive routing (direct incumbent first, route-enabled widening)
# =====================================================================


def solve_adaptive_routing(nodes, edges, connections, min_ii, max_ii, max_hops=2, *, solver_name="g3"):
    """Direct incumbent first, then route-enabled widening; direct UNSAT never proves route UNSAT (H08)."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    _check_int(max_hops, 1, "max_hops")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    direct_unsat_iis = []
    saw_unknown = False
    for ii in range(min_ii, max_ii + 1):
        # Try direct 1-hop first
        direct = solve_sat_routing_bounded(nodes, edges, connections, ii, max_hops=1, solver_name=solver_name)
        if direct["status"] == STATUS_PROVEN_FEASIBLE:
            return {
                "status": STATUS_PROVEN_FEASIBLE,
                "II": ii,
                "mode": "DIRECT",
                "mapping": direct["mapping"],
                "routes": direct["routes"],
                "total_hops": direct["total_hops"],
                "direct_unsat_iis": direct_unsat_iis,
            }
        if direct["status"] == STATUS_PROVEN_INFEASIBLE:
            direct_unsat_iis.append(ii)
        else:
            saw_unknown = True
        # Direct UNSAT does NOT prove route-enabled UNSAT -> widen to max_hops!
        if max_hops > 1:
            routed = solve_sat_routing_bounded(nodes, edges, connections, ii, max_hops=max_hops, solver_name=solver_name)
            if routed["status"] == STATUS_PROVEN_FEASIBLE:
                return {
                    "status": STATUS_PROVEN_FEASIBLE,
                    "II": ii,
                    "mode": f"ROUTED_HOPS_{max_hops}",
                    "mapping": routed["mapping"],
                    "routes": routed["routes"],
                    "total_hops": routed["total_hops"],
                    "direct_unsat_iis": direct_unsat_iis,
                }
            if routed["status"] != STATUS_PROVEN_INFEASIBLE:
                saw_unknown = True

    return {
        "status": STATUS_UNKNOWN if saw_unknown else STATUS_PROVEN_INFEASIBLE,
        "II": None,
        "mode": None,
        "mapping": None,
        "routes": None,
        "total_hops": None,
        "direct_unsat_iis": direct_unsat_iis,
    }


# =====================================================================
# H09: Buffered routing + RF lifetime validation
# =====================================================================


def validate_buffered_routing(mapping, routes, edges, II, register_count, *, connections=None):
    """Validate register-assisted buffered wait/store/forward routing + RF lifetime check (H09)."""
    _check_int(II, 1, "II")
    _check_int(register_count, 0, "register_count")
    if connections is not None:
        connections = _checked_connections(connections)

    reasons = []
    compute_slots = {}
    for node, (pe, t) in mapping.items():
        if connections is not None and pe not in connections:
            reasons.append({"kind": "unknown_pe", "node": node, "pe": pe})
            continue
        slot = (pe, t % II)
        if slot in compute_slots:
            reasons.append({"kind": "compute_collision", "slot": slot, "nodes": (compute_slots[slot], node)})
        compute_slots[slot] = node

    buffered_lr = defaultdict(dict)
    router_pass_owner = {}
    link_slot_owner = {}

    for edge in edges:
        if edge not in routes:
            reasons.append({"kind": "missing_route", "edge": edge})
            continue
        u, v, d = edge
        path = routes[edge]
        pe_s, t_s = mapping[u]
        pe_d, t_d = mapping[v]
        t_target = t_d + d * II
        if not path or path[0] != (pe_s, t_s) or path[-1] != (pe_d, t_target) or len(path) < 2:
            reasons.append({"kind": "invalid_endpoints", "edge": edge})
            continue

        # Identify contiguous stay segments on each PE along path
        idx = 0
        while idx < len(path):
            pe_cur, t_start = path[idx]
            j = idx
            while j + 1 < len(path) and path[j + 1][0] == pe_cur:
                if path[j + 1][1] != path[j][1] + 1:
                    reasons.append({"kind": "non_unit_step", "edge": edge, "step": j})
                j += 1
            t_end = path[j][1]
            is_intermediate_pe = (idx > 0 and j < len(path) - 1)
            is_final_arrival_wait = (idx > 0 and j == len(path) - 1 and t_end > t_start)

            if t_end > t_start:
                has_intervening_compute = any(
                    (pe_cur, t_mid % II) in compute_slots and compute_slots[(pe_cur, t_mid % II)] != u
                    for t_mid in range(t_start + 1, t_end)
                )
                if is_intermediate_pe or is_final_arrival_wait or has_intervening_compute:
                    buf_key = ("buf", edge, pe_cur, t_start)
                    buffered_lr[pe_cur][buf_key] = (t_start % II, (t_start % II) + (t_end - t_start))
            elif is_intermediate_pe:
                # 0-cycle pass-through on an intermediate router PE
                rslot = (pe_cur, t_start % II)
                if rslot in compute_slots and compute_slots[rslot] != u:
                    reasons.append({"kind": "compute_route_collision", "edge": edge, "slot": rslot})
                prev_r = router_pass_owner.get(rslot)
                if prev_r is not None and prev_r != u:
                    reasons.append({"kind": "router_collision", "edge": edge, "slot": rslot})
                router_pass_owner[rslot] = u

            if j + 1 < len(path):
                pe_next, t_next = path[j + 1]
                if t_next != t_end + 1:
                    reasons.append({"kind": "non_unit_step", "edge": edge, "step": j})
                if connections is not None and pe_next not in connections.get(pe_cur, set()):
                    reasons.append({"kind": "bad_link", "edge": edge, "from": pe_cur, "to": pe_next})
                lslot = (pe_cur, pe_next, t_end % II)
                prev_u = link_slot_owner.get(lslot)
                if prev_u is not None and prev_u != u:
                    reasons.append({"kind": "link_collision", "slot": lslot})
                link_slot_owner[lslot] = u
            idx = j + 1

    if reasons:
        return {
            "valid": False,
            "status": STATUS_PROVEN_INFEASIBLE,
            "reasons": reasons,
            "buffered_live_ranges": dict(buffered_lr),
            "allocation": None,
        }

    graphs = build_interference_graphs(buffered_lr, II)
    allocation = {}
    for pe in sorted(graphs):
        res = exact_color_interference_graph(graphs[pe], register_count)
        if res["status"] != STATUS_PROVEN_FEASIBLE:
            return {
                "valid": False,
                "status": res["status"],
                "reasons": [{"kind": "insufficient_buffer_registers", "pe": pe, "R": register_count}],
                "buffered_live_ranges": dict(buffered_lr),
                "allocation": None,
            }
        allocation[pe] = res["coloring"]

    return {
        "valid": True,
        "status": STATUS_PROVEN_FEASIBLE,
        "reasons": [],
        "buffered_live_ranges": dict(buffered_lr),
        "allocation": allocation,
    }


# =====================================================================
# H10: Topology-aware placement scoring & tie-breaking heuristic
# =====================================================================


def score_topology_aware_placement(mapping, edges, connections, rows=4, cols=4):
    """Score mapping across torus/mesh/asymmetric topologies by shortest-path hops & PE spread (H10)."""
    connections = _checked_connections(connections)
    dists = _shortest_hop_distances(connections)
    total_hops = 0
    max_hops = 0
    unreachable = 0
    for u, v, _ in edges:
        pe_u = mapping[u][0]
        pe_v = mapping[v][0]
        d = dists[pe_u].get(pe_v)
        if d is None:
            unreachable += 1
        else:
            total_hops += d
            if d > max_hops:
                max_hops = d

    pe_loads = defaultdict(int)
    for pe, _ in mapping.values():
        pe_loads[pe] += 1
    max_pe_load = max(pe_loads.values(), default=0)
    return {
        "rows": rows,
        "cols": cols,
        "total_hop_distance": total_hops,
        "max_hop_distance": max_hops,
        "unreachable_edges": unreachable,
        "max_pe_load": max_pe_load,
        "score": (unreachable, total_hops, max_hops, max_pe_load),
    }


def solve_topology_aware(
    nodes, edges, connections, II, rows=4, cols=4, *, max_candidates=16, solver_name="g3"
):
    """Enumerate up to ``max_candidates`` valid mappings and select lowest topology score (H10)."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "mapping": {},
            "score": score_topology_aware_placement({}, edges, connections, rows=rows, cols=cols),
        }

    prob = _build_no_sym_cnf(nodes, edges, connections, II)
    if prob["unsat"]:
        return {"status": STATUS_PROVEN_INFEASIBLE, "mapping": None, "score": None}

    best = None
    with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
        for _ in range(max_candidates):
            if not solver.solve():
                break
            selected = get_selected_literals(solver.get_model(), prob["var_info"], nodes)
            mapping = decode_mapping(selected, prob["var_info"], II, prob["horizon"])
            ok, _ = validate_mapping(nodes, edges, connections, II, mapping)
            if not ok:
                raise AssertionError("invalid mapping decoded")
            sc = score_topology_aware_placement(mapping, edges, connections, rows=rows, cols=cols)
            if best is None or sc["score"] < best["score"]["score"]:
                best = {"mapping": mapping, "score": sc}
            solver.add_clause(build_blocking_clause(selected))

    if best is None:
        return {"status": STATUS_PROVEN_INFEASIBLE, "mapping": None, "score": None}
    return {"status": STATUS_PROVEN_FEASIBLE, "mapping": best["mapping"], "score": best["score"]}
