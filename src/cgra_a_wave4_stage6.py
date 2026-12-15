"""Stage 6 Wave 4 algorithms: Alt Formulations (I), Heuristics (J), Hardware (L), Objectives (M)."""

from collections import defaultdict, deque
import importlib.util
from math import ceil
from random import Random
from time import perf_counter

from pysat.card import CardEnc
from pysat.solvers import Solver
import z3

from src.cgra_a_wave3_stage6 import (
    _bounded_hop_time_domains,
    _build_joint_sat_ra_cnf,
    _build_no_sym_cnf,
    _decode_and_verify_ra,
    _shortest_hop_distances,
    find_multihop_spacetime_routes,
    solve_sat_routing_bounded,
)
from src.cgra_domain_stage6 import (
    _component_bounds,
    _weak_components,
    build_sparse_placements,
    symmetry_anchor_candidates,
    tight_offset_time_domains,
)
from src.cgra_encoding_stage6 import iter_amo_clauses, iter_factorized_c3_clauses
from src.cgra_fixed_ii_verified import decode_mapping, sufficient_horizon
from src.cgra_min_ii_verified import (
    _check_int,
    _checked_connections,
    _checked_graph,
    build_blocking_clause,
    compute_mii,
    get_selected_literals,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_search_stage6 import (
    _build_fixed_ii_cnf,
    greedy_incumbent_mapper,
    solve_fixed_ii_lazy_ra_cuts,
)
from src.cgra_verified import build_L, folded_dependency_delay, inverse_fold
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_UNKNOWN,
    register_allocation,
)


def _has_package(name):
    return importlib.util.find_spec(name) is not None


def _all_slack_domains(nodes, edges, II):
    """Like ``tight_offset_time_domains`` but keeps ``II - 1`` phase slack on every component."""
    if not nodes:
        return {}, 0, None
    components = _weak_components(nodes, edges)
    if len(components) <= 1:
        return tight_offset_time_domains(nodes, edges, II)
    node_to_comp = {u: idx for idx, comp in enumerate(components) for u in comp}
    comp_edges = [[] for _ in components]
    for e in edges:
        comp_edges[node_to_comp[e[0]]].append(e)
    domains = {}
    for idx, comp in enumerate(components):
        lb, ub, cert = _component_bounds(comp, comp_edges[idx], II)
        if cert is not None:
            return None, 0, cert
        for u in comp:
            domains[u] = range(lb[u], ub[u] + II)
    horizon = max(dom.stop for dom in domains.values())
    return domains, horizon, None


def _makespan_of(mapping):
    if not mapping:
        return 0
    times = [t for _, t in mapping.values()]
    return max(times) - min(times) + 1


# =====================================================================
# I01: Exact Z3 SMT integer (pe, time) formulation
# =====================================================================


def solve_smt_fixed_ii(nodes, edges, connections, II):
    """Exact Z3 integer ``(pe, time)`` formulation for ``A0`` fixed-II (I01)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "II": II, "mapping": {}, "elapsed_s": perf_counter() - started}

    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "failure_reason": "DIFFERENCE_NEGATIVE_CYCLE",
            "elapsed_s": perf_counter() - started,
        }

    pes = sorted(connections)
    pe_to_idx = {pe: i for i, pe in enumerate(pes)}
    allowed_idx = {
        pe_to_idx[pe]: {pe_to_idx[pe]} | {pe_to_idx[nbr] for nbr in connections[pe]}
        for pe in pes
    }

    solver = z3.Solver()
    pe_v = {u: z3.Int(f"pe_{i}") for i, u in enumerate(nodes)}
    t_v = {u: z3.Int(f"t_{i}") for i, u in enumerate(nodes)}

    for u in nodes:
        solver.add(pe_v[u] >= 0, pe_v[u] < len(pes))
        solver.add(t_v[u] >= domains[u].start, t_v[u] < domains[u].stop)

    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            u, v = nodes[i], nodes[j]
            solver.add(z3.Or(pe_v[u] != pe_v[v], (t_v[u] % II) != (t_v[v] % II)))

    for u, v, d in edges:
        delta = t_v[v] + d * II - t_v[u]
        solver.add(delta >= 1, delta <= II)
        solver.add(
            z3.Or([
                z3.And(pe_v[u] == pi, pe_v[v] == pj)
                for pi in range(len(pes))
                for pj in allowed_idx[pi]
            ])
        )
        for w in nodes:
            if w == u or w == v:
                continue
            for step in range(1, II):
                solver.add(
                    z3.Implies(
                        z3.And(pe_v[u] != pe_v[v], delta > step, pe_v[w] == pe_v[u]),
                        ((t_v[u] + step) % II) != (t_v[w] % II),
                    )
                )

    chk = solver.check()
    if chk == z3.unsat:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "elapsed_s": perf_counter() - started,
        }
    if chk != z3.sat:
        return {"status": STATUS_UNKNOWN, "II": II, "mapping": None, "elapsed_s": perf_counter() - started}

    model = solver.model()
    mapping = {
        u: (pes[model.eval(pe_v[u]).as_long()], model.eval(t_v[u]).as_long())
        for u in nodes
    }
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"SMT mapping invalid: {reasons}")
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "mapping": mapping,
        "horizon": horizon,
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# I02: MILP formulation (scipy if installed, else Z3 MILP fallback)
# =====================================================================


def solve_milp_fixed_ii(nodes, edges, connections, II):
    """0-1 linear MILP formulation for ``A0`` fixed-II (I02)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    has_scipy = _has_package("scipy")
    backend = "Z3_MILP_FALLBACK"

    if not nodes:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": II,
            "mapping": {},
            "scipy_installed": has_scipy,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }

    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "scipy_installed": has_scipy,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }

    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    placements = sparse["placements"]
    var_info, _ = prune_placements(placements, var_info, edges, connections, II, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[u] for u in nodes):
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "scipy_installed": has_scipy,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }

    solver = z3.Solver()
    x = {lit: z3.Int(f"x_{lit}") for lit in var_info}
    for v in x.values():
        solver.add(v >= 0, v <= 1)

    for u in nodes:
        solver.add(z3.Sum([x[lit] for lit in placements[u]]) == 1)

    slots = defaultdict(list)
    for lit, (_, pe, cyc, _) in var_info.items():
        slots[(pe, cyc)].append(lit)
    for lits in slots.values():
        if len(lits) >= 2:
            solver.add(z3.Sum([x[lit] for lit in lits]) <= 1)

    # Linear edge compatibility and preservation constraints
    for u, v, d in edges:
        for lu in placements[u]:
            _, pe_u, cs, _ = var_info[lu]
            compat = []
            for lv in placements[v]:
                _, pe_v, _, _ = var_info[lv]
                if pe_v != pe_u and pe_v not in connections.get(pe_u, set()):
                    continue
                delay = folded_dependency_delay(lu, lv, var_info, d, II)
                if 1 <= delay <= II:
                    compat.append(lv)
                    if pe_u != pe_v and delay > 1:
                        for step in range(1, delay):
                            for lw in slots.get((pe_u, (cs + step) % II), ()):
                                if lw != lu and lw != lv:
                                    solver.add(x[lu] + x[lv] + x[lw] <= 2)
            solver.add(x[lu] <= z3.Sum([x[lv] for lv in compat]))

    chk = solver.check()
    if chk == z3.unsat:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "scipy_installed": has_scipy,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }
    if chk != z3.sat:
        return {
            "status": STATUS_UNKNOWN,
            "II": II,
            "mapping": None,
            "scipy_installed": has_scipy,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }

    model = solver.model()
    selected = [lit for lit, zv in x.items() if model.eval(zv).as_long() == 1]
    mapping = decode_mapping(selected, var_info, II, horizon)
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"MILP fallback invalid mapping: {reasons}")

    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "mapping": mapping,
        "scipy_installed": has_scipy,
        "backend": backend,
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# I03: Finite-domain CP backtracking + arc propagation
# =====================================================================


def solve_cp_backtracking(nodes, edges, connections, II):
    """Finite-domain CP backtracking + AC-3 arc propagation + forward checking (I03)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "II": II, "mapping": {}, "backtracks": 0, "elapsed_s": perf_counter() - started}

    domains_t, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains_t is None:
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "backtracks": 0, "elapsed_s": perf_counter() - started}

    pes = sorted(connections)
    doms = {u: [(pe, t) for pe in pes for t in domains_t[u]] for u in nodes}
    out_adj = {u: [] for u in nodes}
    in_adj = {u: [] for u in nodes}
    for u, v, d in edges:
        if u == v:
            doms[u] = [pt for pt in doms[u] if 1 <= d * II <= II]
        else:
            out_adj[u].append((v, d))
            in_adj[v].append((u, d))

    # AC-3 binary arc propagation on edge timing + connectivity
    q = deque((u, v, d) for u, v, d in edges if u != v)
    while q:
        u, v, d = q.popleft()
        new_u = [
            (pe_u, t_u) for pe_u, t_u in doms[u]
            if any(
                (pe_u == pe_v or pe_v in connections[pe_u]) and 1 <= t_v + d * II - t_u <= II
                for pe_v, t_v in doms[v]
            )
        ]
        if len(new_u) < len(doms[u]):
            if not new_u:
                return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "backtracks": 0, "elapsed_s": perf_counter() - started}
            doms[u] = new_u
            for p, dp in in_adj[u]:
                q.append((p, u, dp))
        new_v = [
            (pe_v, t_v) for pe_v, t_v in doms[v]
            if any(
                (pe_u == pe_v or pe_v in connections[pe_u]) and 1 <= t_v + d * II - t_u <= II
                for pe_u, t_u in doms[u]
            )
        ]
        if len(new_v) < len(doms[v]):
            if not new_v:
                return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "backtracks": 0, "elapsed_s": perf_counter() - started}
            doms[v] = new_v
            for nxt, dn in out_adj[v]:
                q.append((v, nxt, dn))

    assigned = {}
    occupied = {}
    backtracks = [0]

    def can_assign(u, pe_u, t_u):
        if (pe_u, t_u % II) in occupied:
            return False
        for v, d in out_adj[u]:
            if v in assigned:
                pe_v, t_v = assigned[v]
                delta = t_v + d * II - t_u
                if not (1 <= delta <= II):
                    return False
                if pe_u != pe_v and pe_v not in connections[pe_u]:
                    return False
                if pe_u != pe_v and delta > 1:
                    for step in range(1, delta):
                        occ_u = occupied.get((pe_u, (t_u + step) % II))
                        if occ_u is not None and occ_u != v:
                            return False
        for p, d in in_adj[u]:
            if p in assigned:
                pe_p, t_p = assigned[p]
                delta = t_u + d * II - t_p
                if not (1 <= delta <= II):
                    return False
                if pe_p != pe_u and pe_u not in connections[pe_p]:
                    return False
                if pe_p != pe_u and delta > 1:
                    for step in range(1, delta):
                        occ_p = occupied.get((pe_p, (t_p + step) % II))
                        if occ_p is not None and occ_p != u:
                            return False
        # Check clobbering of existing cross-PE edges
        for a, (pe_a, t_a) in assigned.items():
            if pe_a != pe_u:
                continue
            for b, d in out_adj[a]:
                if b == u or b not in assigned:
                    continue
                pe_b, t_b = assigned[b]
                if pe_b == pe_a:
                    continue
                delta = t_b + d * II - t_a
                if delta > 1 and 1 <= (t_u - t_a) % II < delta:
                    return False
        return True

    def forward_prune(u, pe_u, t_u, cur_doms):
        next_doms = {}
        slot_u = (pe_u, t_u % II)
        for w in nodes:
            if w in assigned or w == u:
                continue
            cand = []
            for pe_w, t_w in cur_doms[w]:
                if (pe_w, t_w % II) == slot_u:
                    continue
                ok = True
                for v, d in out_adj[u]:
                    if v == w:
                        if not ((pe_u == pe_w or pe_w in connections[pe_u]) and 1 <= t_w + d * II - t_u <= II):
                            ok = False
                            break
                if ok:
                    for p, d in in_adj[u]:
                        if p == w:
                            if not ((pe_w == pe_u or pe_u in connections[pe_w]) and 1 <= t_u + d * II - t_w <= II):
                                ok = False
                                break
                if ok:
                    cand.append((pe_w, t_w))
            if not cand:
                return None
            next_doms[w] = cand
        return next_doms

    def search(cur_doms):
        if len(assigned) == len(nodes):
            return dict(assigned)
        unassigned = [u for u in nodes if u not in assigned]
        u = min(unassigned, key=lambda x: (len(cur_doms[x]), -(len(out_adj[x]) + len(in_adj[x]))))
        for pe_u, t_u in cur_doms[u]:
            if not can_assign(u, pe_u, t_u):
                continue
            assigned[u] = (pe_u, t_u)
            occupied[(pe_u, t_u % II)] = u
            nxt_doms = forward_prune(u, pe_u, t_u, cur_doms)
            if nxt_doms is not None:
                res = search(nxt_doms)
                if res is not None:
                    return res
            del occupied[(pe_u, t_u % II)]
            del assigned[u]
            backtracks[0] += 1
        return None

    sol = search(doms)
    if sol is None:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "backtracks": backtracks[0],
            "elapsed_s": perf_counter() - started,
        }
    ok, reasons = validate_mapping(nodes, edges, connections, II, sol)
    if not ok:
        raise AssertionError(f"CP solver invalid mapping: {reasons}")
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "mapping": sol,
        "backtracks": backtracks[0],
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# I04: CP-SAT formulation (OR-Tools guard + explicit Z3 PB-CP fallback)
# =====================================================================


def solve_cpsat_fixed_ii(nodes, edges, connections, II):
    """CP-SAT fixed-II solver with explicit OR-Tools install guard and Z3 PB-CP fallback (I04)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    has_ortools = _has_package("ortools")
    backend = "Z3_PB_CP_FALLBACK"

    if not nodes:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": II,
            "mapping": {},
            "ortools_installed": has_ortools,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }

    prob = _build_fixed_ii_cnf(nodes, edges, connections, II)
    if prob["unsat"]:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "ortools_installed": has_ortools,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }

    var_info = prob["var_info"]
    horizon = prob["horizon"]
    placements = build_L(var_info, nodes)

    solver = z3.Solver()
    b = {lit: z3.Bool(f"b_{lit}") for lit in var_info}
    for u in nodes:
        solver.add(z3.PbEq([(b[lit], 1) for lit in placements[u]], 1))

    slots = defaultdict(list)
    for lit, (_, pe, cyc, _) in var_info.items():
        slots[(pe, cyc)].append(lit)
    for lits in slots.values():
        if len(lits) >= 2:
            solver.add(z3.PbLe([(b[lit], 1) for lit in lits], 1))

    for u, v, d in edges:
        for lu in placements[u]:
            _, pe_u, cs, _ = var_info[lu]
            compat = []
            for lv in placements[v]:
                _, pe_v, _, _ = var_info[lv]
                if pe_v != pe_u and pe_v not in connections.get(pe_u, set()):
                    continue
                delay = folded_dependency_delay(lu, lv, var_info, d, II)
                if 1 <= delay <= II:
                    compat.append(lv)
                    if pe_u != pe_v and delay > 1:
                        for step in range(1, delay):
                            for lw in slots.get((pe_u, (cs + step) % II), ()):
                                if lw != lu and lw != lv:
                                    solver.add(z3.Not(z3.And(b[lu], b[lv], b[lw])))
            solver.add(z3.Implies(b[lu], z3.Or([b[lv] for lv in compat])))

    chk = solver.check()
    if chk == z3.unsat:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "ortools_installed": has_ortools,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }
    if chk != z3.sat:
        return {
            "status": STATUS_UNKNOWN,
            "II": II,
            "mapping": None,
            "ortools_installed": has_ortools,
            "backend": backend,
            "elapsed_s": perf_counter() - started,
        }

    model = solver.model()
    selected = [lit for lit, bv in b.items() if z3.is_true(model.eval(bv))]
    mapping = decode_mapping(selected, var_info, II, horizon)
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"CP-SAT fallback invalid mapping: {reasons}")
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "mapping": mapping,
        "ortools_installed": has_ortools,
        "backend": backend,
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# I05: Pseudo-Boolean cardinality/capacity via PySAT PBEnc
# =====================================================================


def solve_pb_fixed_ii(nodes, edges, connections, II, *, solver_name="g3"):
    """Pseudo-Boolean encoding via PySAT ``PBEnc`` for C1/C2/C3 (I05)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "II": II, "mapping": {}, "clauses": 0, "elapsed_s": perf_counter() - started}

    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "clauses": 0, "elapsed_s": perf_counter() - started}

    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    var_info, _ = symmetry_anchor_candidates(sparse["placements"], var_info, nodes, edges, connections)
    placements = build_L(var_info, nodes)
    var_info, _ = prune_placements(placements, var_info, edges, connections, II, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[u] for u in nodes):
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "clauses": 0, "elapsed_s": perf_counter() - started}

    top_id = max(var_info)
    clauses = []
    for u in nodes:
        lits = list(placements[u])
        if len(lits) == 1:
            clauses.append(lits)
        else:
            card = CardEnc.equals(lits=lits, bound=1, top_id=top_id)
            top_id = max(top_id, card.nv)
            clauses.extend(card.clauses)

    slots = defaultdict(list)
    for lit, (_, pe, cyc, _) in var_info.items():
        slots[(pe, cyc)].append(lit)
    for lits in slots.values():
        if len(lits) >= 2:
            card = CardEnc.atmost(lits=lits, bound=1, top_id=top_id)
            top_id = max(top_id, card.nv)
            clauses.extend(card.clauses)

    clauses.extend(
        iter_factorized_c3_clauses(placements, var_info, edges, connections, II, top_id + 1, mode="adaptive")
    )

    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        if not solver.solve():
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "II": II,
                "mapping": None,
                "clauses": len(clauses),
                "backend": "PYSAT_CARDENC",
                "elapsed_s": perf_counter() - started,
            }
        selected = get_selected_literals(solver.get_model(), var_info, nodes)

    mapping = decode_mapping(selected, var_info, II, horizon)
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"PB solver invalid mapping: {reasons}")
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "mapping": mapping,
        "clauses": len(clauses),
        "backend": "PYSAT_CARDENC",
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# I09: Exact subgraph monomorphism spatial matcher given fixed times
# =====================================================================


def solve_graph_matching_spatial(schedule_times, nodes, edges, connections, II, *, max_solutions=1, blocked_mappings=()):
    """Exact subgraph monomorphism spatial matcher given fixed ``schedule_times`` (I09)."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if set(schedule_times) != set(nodes):
        raise ValueError("schedule_times keys must match nodes")

    # Pre-validate edge delays under fixed times
    for u, v, d in edges:
        delta = schedule_times[v] + d * II - schedule_times[u]
        if not (1 <= delta <= II):
            return {"status": STATUS_PROVEN_INFEASIBLE, "mapping": None, "failure_reason": "TIMING_INVALID"}

    # Check modulo cycle pigeonhole capacity
    by_cyc = defaultdict(list)
    for u in nodes:
        by_cyc[schedule_times[u] % II].append(u)
    if any(len(us) > len(connections) for us in by_cyc.values()):
        return {"status": STATUS_PROVEN_INFEASIBLE, "mapping": None, "failure_reason": "CYCLE_CAPACITY_EXCEEDED"}

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "mapping": {}}

    pes = sorted(connections)
    out_adj = {u: [] for u in nodes}
    in_adj = {u: [] for u in nodes}
    for u, v, d in edges:
        if u != v:
            out_adj[u].append((v, d))
            in_adj[v].append((u, d))

    # Order nodes: highest degree + shared modulo cycles first
    order = sorted(
        nodes,
        key=lambda u: (-len(by_cyc[schedule_times[u] % II]), -(len(out_adj[u]) + len(in_adj[u])), str(u)),
    )
    blocked_sets = [dict(bm) for bm in blocked_mappings]
    pe_assign = {}
    occupied = {}  # (pe, cyc) -> node
    solutions = []

    def can_place(u, pe_u):
        cyc_u = schedule_times[u] % II
        if (pe_u, cyc_u) in occupied:
            return False
        t_u = schedule_times[u]
        for v, d in out_adj[u]:
            if v in pe_assign:
                pe_v = pe_assign[v]
                if pe_u != pe_v and pe_v not in connections[pe_u]:
                    return False
                delta = schedule_times[v] + d * II - t_u
                if pe_u != pe_v and delta > 1:
                    for step in range(1, delta):
                        w = occupied.get((pe_u, (t_u + step) % II))
                        if w is not None and w != v:
                            return False
        for p, d in in_adj[u]:
            if p in pe_assign:
                pe_p = pe_assign[p]
                if pe_p != pe_u and pe_u not in connections[pe_p]:
                    return False
                delta = t_u + d * II - schedule_times[p]
                if pe_p != pe_u and delta > 1:
                    for step in range(1, delta):
                        w = occupied.get((pe_p, (schedule_times[p] + step) % II))
                        if w is not None and w != u:
                            return False
        for a, pe_a in pe_assign.items():
            if pe_a != pe_u:
                continue
            t_a = schedule_times[a]
            for b, d in out_adj[a]:
                if b == u or b not in pe_assign:
                    continue
                if pe_assign[b] == pe_a:
                    continue
                delta = schedule_times[b] + d * II - t_a
                if delta > 1 and 1 <= (t_u - t_a) % II < delta:
                    return False
        return True

    def backtrack(idx):
        if idx == len(order):
            cand = {u: (pe_assign[u], schedule_times[u]) for u in nodes}
            if any(all(cand[k] == v for k, v in bm.items()) for bm in blocked_sets):
                return False
            ok, reasons = validate_mapping(nodes, edges, connections, II, cand)
            if not ok:
                raise AssertionError(f"spatial matcher invalid mapping: {reasons}")
            solutions.append(cand)
            return len(solutions) >= max_solutions
        u = order[idx]
        cyc_u = schedule_times[u] % II
        for pe_u in pes:
            if not can_place(u, pe_u):
                continue
            pe_assign[u] = pe_u
            occupied[(pe_u, cyc_u)] = u
            if backtrack(idx + 1):
                return True
            del occupied[(pe_u, cyc_u)]
            del pe_assign[u]
        return False

    backtrack(0)
    if not solutions:
        return {"status": STATUS_PROVEN_INFEASIBLE, "mapping": None, "failure_reason": "NO_SPATIAL_MATCH"}
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "mapping": solutions[0],
        "solutions": solutions,
    }


# =====================================================================
# I07 & I10: Temporal master + Spatial/RA subproblem + sound Benders cuts
# =====================================================================


def _build_temporal_master(nodes, edges, II, pe_count):
    """Build SAT temporal master over ``t_var[u, t]`` with edge timing and cycle capacity <= pe_count."""
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return None, 0, {}, []
    t_var = {}
    nxt = 1
    for u in nodes:
        for t in domains[u]:
            t_var[(u, t)] = nxt
            nxt += 1

    clauses = []
    for u in nodes:
        lits = [t_var[(u, t)] for t in domains[u]]
        clauses.append(lits)
        amo_gen, nxt = iter_amo_clauses(lits, nxt, mode="hybrid", threshold=6)
        clauses.extend(amo_gen)

    # Edge timing 1 <= t_v + d*II - t_u <= II
    for u, v, d in edges:
        for t_u in domains[u]:
            allowed = [
                t_var[(v, t_v)] for t_v in domains[v]
                if 1 <= t_v + d * II - t_u <= II
            ]
            clauses.append([-t_var[(u, t_u)], *allowed])

    # Modulo cycle capacity <= pe_count
    for cyc in range(II):
        lits = [t_var[(u, t)] for u in nodes for t in domains[u] if t % II == cyc]
        if len(lits) > pe_count:
            card = CardEnc.atmost(lits=lits, bound=pe_count, top_id=nxt - 1)
            nxt = max(nxt, card.nv + 1)
            clauses.extend(card.clauses)

    return domains, horizon, t_var, clauses


def _extract_schedule_benders_cut(schedule_times, nodes, edges, connections, II, t_var):
    """Shrink failed time schedule to a minimal conflicting weak-component or node subset (sound cut)."""
    # First test each weak component independently: if a single component fails, cut only that component.
    comps = _weak_components(nodes, edges)
    if len(comps) > 1:
        for comp in comps:
            comp_set = set(comp)
            comp_edges = tuple(e for e in edges if e[0] in comp_set and e[1] in comp_set)
            comp_times = {u: schedule_times[u] for u in comp}
            res = solve_graph_matching_spatial(comp_times, comp, comp_edges, connections, II)
            if res["status"] == STATUS_PROVEN_INFEASIBLE:
                return [-t_var[(u, schedule_times[u])] for u in comp]

    # Greedy deletion shrinking on full graph while preserving spatial infeasibility
    active = list(nodes)
    for u in list(nodes):
        if len(active) <= 2:
            break
        trial = [w for w in active if w != u]
        trial_set = set(trial)
        trial_edges = tuple(e for e in edges if e[0] in trial_set and e[1] in trial_set)
        trial_times = {w: schedule_times[w] for w in trial}
        res = solve_graph_matching_spatial(trial_times, trial, trial_edges, connections, II)
        if res["status"] == STATUS_PROVEN_INFEASIBLE:
            active = trial

    return [-t_var[(u, schedule_times[u])] for u in active]


def solve_logic_benders(nodes, edges, connections, II, register_count=None, *, solver_name="g3"):
    """Temporal master + spatial/RA subproblem + sound logic-based Benders cuts (I07)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    if register_count is not None:
        _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        ra = None if register_count is None else register_allocation(
            {}, edges, II, register_count, nodes=nodes, connections=connections
        )
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": II,
            "mapping": {},
            "register_allocation": ra,
            "benders_cuts": 0,
            "elapsed_s": perf_counter() - started,
        }

    domains, horizon, t_var, clauses = _build_temporal_master(nodes, edges, II, len(connections))
    if domains is None:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "II": II,
            "mapping": None,
            "register_allocation": None,
            "benders_cuts": 0,
            "elapsed_s": perf_counter() - started,
        }

    cuts = 0
    with Solver(name=solver_name, bootstrap_with=clauses) as master:
        while master.solve():
            model = set(master.get_model())
            schedule_times = {u: t for (u, t), v in t_var.items() if v in model}

            if register_count is None:
                sub = solve_graph_matching_spatial(schedule_times, nodes, edges, connections, II)
                if sub["status"] == STATUS_PROVEN_FEASIBLE:
                    return {
                        "status": STATUS_PROVEN_FEASIBLE,
                        "II": II,
                        "mapping": sub["mapping"],
                        "register_allocation": None,
                        "benders_cuts": cuts,
                        "elapsed_s": perf_counter() - started,
                    }
                cut = _extract_schedule_benders_cut(schedule_times, nodes, edges, connections, II, t_var)
                master.add_clause(cut)
                cuts += 1
                continue

            # With register_count: must check ALL spatial placements for schedule_times before cutting
            sub = solve_graph_matching_spatial(
                schedule_times, nodes, edges, connections, II, max_solutions=10**6
            )
            if sub["status"] == STATUS_PROVEN_INFEASIBLE:
                cut = _extract_schedule_benders_cut(schedule_times, nodes, edges, connections, II, t_var)
                master.add_clause(cut)
                cuts += 1
                continue

            found_ra = None
            found_map = None
            for cand_map in sub["solutions"]:
                ra = register_allocation(
                    cand_map, edges, II, register_count,
                    nodes=nodes, connections=connections, iteration_convention="absolute",
                )
                if ra.get("status") == STATUS_PROVEN_FEASIBLE and ra.get("proven_feasible") is True:
                    found_ra = ra
                    found_map = cand_map
                    break
            if found_map is not None:
                return {
                    "status": STATUS_PROVEN_FEASIBLE,
                    "II": II,
                    "mapping": found_map,
                    "register_allocation": found_ra,
                    "benders_cuts": cuts,
                    "elapsed_s": perf_counter() - started,
                }
            master.add_clause([-t_var[(u, schedule_times[u])] for u in nodes])
            cuts += 1

    return {
        "status": STATUS_PROVEN_INFEASIBLE,
        "II": II,
        "mapping": None,
        "register_allocation": None,
        "benders_cuts": cuts,
        "elapsed_s": perf_counter() - started,
    }


def solve_spacetime_decoupled(nodes, edges, connections, II, *, solver_name="g3"):
    """MonoMap-inspired temporal offset master + spatial PE subproblem + feedback cuts (I10)."""
    res = solve_logic_benders(nodes, edges, connections, II, register_count=None, solver_name=solver_name)
    res["formulation"] = "SPACETIME_DECOUPLED"
    return res


# =====================================================================
# J01, J02, J03: Heuristic Q-scope mappers
# =====================================================================


def solve_greedy_q(nodes, edges, connections, max_ii=12, restarts=4, *, register_count=None):
    """Q-scope greedy constructive mapper with validated witness (J01)."""
    res = greedy_incumbent_mapper(
        nodes, edges, connections, register_count=register_count, max_ii=max_ii, restarts=restarts
    )
    res["scope"] = "Q_HEURISTIC"
    return res


def _mapping_penalty(nodes, edges, connections, II, mapping):
    """Count resource, timing, connectivity, and preservation violations."""
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    return 0 if ok else len(reasons)


def local_search_refine(nodes, edges, connections, II, max_steps=200, seed=0):
    """Q-scope penalty-guided move/swap local search at fixed ``II`` (J02)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    _check_int(max_steps, 1, "max_steps")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "scope": "Q_HEURISTIC", "II": II, "mapping": {}, "steps": 0, "penalty": 0}

    domains, _, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {"status": STATUS_UNKNOWN, "scope": "Q_HEURISTIC", "II": II, "mapping": None, "steps": 0, "penalty": None}

    rng = Random(seed)
    pes = sorted(connections)
    cur = {u: (rng.choice(pes), rng.choice(list(domains[u]))) for u in nodes}
    cur_pen = _mapping_penalty(nodes, edges, connections, II, cur)

    steps = 0
    while steps < max_steps and cur_pen > 0:
        steps += 1
        best_cand = None
        best_pen = cur_pen

        # Sample neighborhood moves + swaps
        u = rng.choice(nodes)
        for pe in pes:
            for t in domains[u]:
                cand = dict(cur)
                cand[u] = (pe, t)
                pen = _mapping_penalty(nodes, edges, connections, II, cand)
                if pen < best_pen or (pen == best_pen and rng.random() < 0.25):
                    best_pen = pen
                    best_cand = cand
        if len(nodes) >= 2:
            for _ in range(min(8, len(nodes))):
                a, b = rng.sample(nodes, 2)
                if cur[a][1] in domains[b] and cur[b][1] in domains[a]:
                    cand = dict(cur)
                    cand[a], cand[b] = cand[b], cand[a]
                    pen = _mapping_penalty(nodes, edges, connections, II, cand)
                    if pen < best_pen:
                        best_pen = pen
                        best_cand = cand

        if best_cand is not None:
            cur = best_cand
            cur_pen = best_pen
        else:
            # Random perturbation on plateau
            u = rng.choice(nodes)
            cur[u] = (rng.choice(pes), rng.choice(list(domains[u])))
            cur_pen = _mapping_penalty(nodes, edges, connections, II, cur)

    if cur_pen == 0:
        ok, _ = validate_mapping(nodes, edges, connections, II, cur)
        if ok:
            return {
                "status": STATUS_PROVEN_FEASIBLE,
                "scope": "Q_HEURISTIC",
                "II": II,
                "mapping": cur,
                "steps": steps,
                "penalty": 0,
                "elapsed_s": perf_counter() - started,
            }

    return {
        "status": STATUS_UNKNOWN,
        "scope": "Q_HEURISTIC",
        "II": II,
        "mapping": None,
        "steps": steps,
        "penalty": cur_pen,
        "elapsed_s": perf_counter() - started,
    }


def large_neighborhood_search(
    nodes, edges, connections, II, freeze_frac=0.5, seed=0, *, max_iters=15, solver_name="g3"
):
    """Q-scope freeze-subset + exact PySAT subsolver repair (J03)."""
    started = perf_counter()
    _check_int(II, 1, "II")
    if not (0.0 <= freeze_frac <= 1.0):
        raise ValueError("freeze_frac must be in [0.0, 1.0]")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "scope": "Q_HEURISTIC", "II": II, "mapping": {}, "iterations": 0}

    prob = _build_no_sym_cnf(nodes, edges, connections, II)
    if prob["unsat"]:
        return {"status": STATUS_UNKNOWN, "scope": "Q_HEURISTIC", "II": II, "mapping": None, "iterations": 0}

    var_info = prob["var_info"]
    horizon = prob["horizon"]
    placements = build_L(var_info, nodes)
    lit_lookup = {
        (info[0], info[1], inverse_fold(info[2], info[3], II, horizon)): lit
        for lit, info in var_info.items()
    }
    node_cands = {
        u: [(var_info[l][1], inverse_fold(var_info[l][2], var_info[l][3], II, horizon)) for l in placements[u]]
        for u in nodes
    }

    rng = Random(seed)
    init = local_search_refine(nodes, edges, connections, II, max_steps=80, seed=seed)
    cur = init["mapping"] if init["mapping"] is not None else {u: rng.choice(node_cands[u]) for u in nodes}
    freeze_k = int(freeze_frac * len(nodes))

    with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
        for it in range(1, max_iters + 1):
            frozen_nodes = rng.sample(nodes, min(freeze_k, len(nodes))) if freeze_k > 0 else []
            # Keep only frozen assignments that are mutually slot-disjoint
            assumptions = []
            seen_slots = set()
            for u in frozen_nodes:
                pe_u, t_u = cur[u]
                slot = (pe_u, t_u % II)
                lit = lit_lookup.get((u, pe_u, t_u))
                if lit is not None and slot not in seen_slots:
                    seen_slots.add(slot)
                    assumptions.append(lit)
            if solver.solve(assumptions=assumptions):
                selected = get_selected_literals(solver.get_model(), var_info, nodes)
                mapping = decode_mapping(selected, var_info, II, horizon)
                ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
                if not ok:
                    raise AssertionError(f"LNS invalid mapping: {reasons}")
                return {
                    "status": STATUS_PROVEN_FEASIBLE,
                    "scope": "Q_HEURISTIC",
                    "II": II,
                    "mapping": mapping,
                    "iterations": it,
                    "frozen_count": len(assumptions),
                    "elapsed_s": perf_counter() - started,
                }
            # Shrink freeze_k slightly if overconstrained
            freeze_k = max(0, freeze_k - 1)

    return {
        "status": STATUS_UNKNOWN,
        "scope": "Q_HEURISTIC",
        "II": II,
        "mapping": None,
        "iterations": max_iters,
        "elapsed_s": perf_counter() - started,
    }


# =====================================================================
# L04-L07: Hardware extensions (H scope)
# =====================================================================


def solve_heterogeneous_pe(nodes, edges, connections, pe_op_types, node_op_types, II, *, solver_name="g3"):
    """Heterogeneous PE op-type capability solver (L04, H scope)."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    allowed_pes = {}
    for u in nodes:
        op = node_op_types[u]
        allowed_pes[u] = {pe for pe in connections if op in pe_op_types.get(pe, ())}
        if not allowed_pes[u]:
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "scope": "H_HARDWARE",
                "II": II,
                "mapping": None,
                "failure_reason": f"NO_CAPABLE_PE_FOR_{u}",
            }

    # Resource-aware LB per op type
    op_counts = defaultdict(int)
    for u in nodes:
        op_counts[node_op_types[u]] += 1
    for op, cnt in op_counts.items():
        cap_pes = sum(1 for pe in connections if op in pe_op_types.get(pe, ()))
        if ceil(cnt / cap_pes) > II:
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "scope": "H_HARDWARE",
                "II": II,
                "mapping": None,
                "failure_reason": f"HETERO_RES_LB_EXCEEDED_{op}",
            }

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": {}}

    prob = _build_no_sym_cnf(nodes, edges, connections, II, allowed_pes=allowed_pes)
    if prob["unsat"]:
        return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": None, "failure_reason": prob["failure_reason"]}

    with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
        if not solver.solve():
            return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": None, "failure_reason": "HETERO_UNSAT"}
        selected = get_selected_literals(solver.get_model(), prob["var_info"], nodes)

    mapping = decode_mapping(selected, prob["var_info"], II, prob["horizon"])
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"L04 invalid mapping: {reasons}")
    for u, (pe, _) in mapping.items():
        if pe not in allowed_pes[u]:
            raise AssertionError(f"L04 violated op capability for {u} on {pe}")
    return {"status": STATUS_PROVEN_FEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": mapping}


def solve_multicycle_ops(nodes, edges, connections, node_durations, pipelined, II):
    """Multi-cycle operation occupancy & latency solver + adjusted ResMII (L05, H scope)."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    for u in nodes:
        _check_int(node_durations[u], 1, f"node_durations[{u}]")

    pe_count = len(connections)
    total_occ = sum(1 if pipelined else node_durations[u] for u in nodes)
    adjusted_res_ii = max(1, ceil(total_occ / pe_count)) if nodes else 1

    if not nodes:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "scope": "H_HARDWARE",
            "II": II,
            "adjusted_res_ii": adjusted_res_ii,
            "mapping": {},
        }

    if (not pipelined and any(node_durations[u] > II for u in nodes)) or II < adjusted_res_ii:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "scope": "H_HARDWARE",
            "II": II,
            "adjusted_res_ii": adjusted_res_ii,
            "mapping": None,
            "failure_reason": "MULTICYCLE_RES_LB",
        }

    # Check cycle feasibility with edge delay in [dur[u], II + dur[u] - 1]
    diff_edges = []
    for u, v, d in edges:
        du = node_durations[u]
        diff_edges.append((u, v, (1 - d) * II + du - 1))
        diff_edges.append((v, u, d * II - du))
    pot = {u: 0 for u in nodes}
    for step in range(len(nodes)):
        changed = False
        for src, dst, w in diff_edges:
            if pot[src] + w < pot[dst]:
                pot[dst] = pot[src] + w
                changed = True
        if not changed:
            break
        if step == len(nodes) - 1:
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "scope": "H_HARDWARE",
                "II": II,
                "adjusted_res_ii": adjusted_res_ii,
                "mapping": None,
                "failure_reason": "MULTICYCLE_REC_LB",
            }

    pes = sorted(connections)
    pe_to_idx = {pe: i for i, pe in enumerate(pes)}
    allowed_idx = {
        pe_to_idx[pe]: {pe_to_idx[pe]} | {pe_to_idx[nbr] for nbr in connections[pe]}
        for pe in pes
    }
    max_step = max(
        (max(abs(node_durations[u] - d * II), abs((1 - d) * II + node_durations[u] - 1)) for u, _, d in edges),
        default=0,
    )
    horizon = max(II, 2 * max(0, len(nodes) - 1) * max_step + II)

    solver = z3.Solver()
    pe_v = {u: z3.Int(f"pe_{i}") for i, u in enumerate(nodes)}
    t_v = {u: z3.Int(f"t_{i}") for i, u in enumerate(nodes)}

    for u in nodes:
        solver.add(pe_v[u] >= 0, pe_v[u] < pe_count)
        solver.add(t_v[u] >= 0, t_v[u] < horizon)

    # PE occupancy non-overlap
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            u, v = nodes[i], nodes[j]
            occ_u = 1 if pipelined else node_durations[u]
            occ_v = 1 if pipelined else node_durations[v]
            conflicts = [
                ((t_v[u] + ku) % II) != ((t_v[v] + kv) % II)
                for ku in range(occ_u)
                for kv in range(occ_v)
            ]
            solver.add(z3.Or(pe_v[u] != pe_v[v], z3.And(conflicts)))

    for u, v, d in edges:
        du = node_durations[u]
        delta = t_v[v] + d * II - t_v[u]
        solver.add(delta >= du, delta <= II + du - 1)
        solver.add(
            z3.Or([
                z3.And(pe_v[u] == pi, pe_v[v] == pj)
                for pi in range(pe_count)
                for pj in allowed_idx[pi]
            ])
        )
        # Cross-PE OR written at t_u + du - 1, read at t_v + d*II
        for w in nodes:
            if w == u or w == v:
                continue
            dw = node_durations[w]
            for step in range(du - 1, II + du - 1):
                solver.add(
                    z3.Implies(
                        z3.And(pe_v[u] != pe_v[v], delta > step, pe_v[w] == pe_v[u]),
                        ((t_v[u] + step) % II) != ((t_v[w] + dw - 1) % II),
                    )
                )

    chk = solver.check()
    if chk != z3.sat:
        return {
            "status": STATUS_PROVEN_INFEASIBLE if chk == z3.unsat else STATUS_UNKNOWN,
            "scope": "H_HARDWARE",
            "II": II,
            "adjusted_res_ii": adjusted_res_ii,
            "mapping": None,
        }

    m = solver.model()
    mapping = {u: (pes[m.eval(pe_v[u]).as_long()], m.eval(t_v[u]).as_long()) for u in nodes}
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "scope": "H_HARDWARE",
        "II": II,
        "adjusted_res_ii": adjusted_res_ii,
        "mapping": mapping,
    }


def solve_memory_port_constrained(
    nodes, edges, connections, mem_nodes, port_pe_groups, port_cap, II, *, solver_name="g3"
):
    """Memory-port capacity & eligible-PE solver + adjusted memory LB (L06, H scope)."""
    _check_int(II, 1, "II")
    _check_int(port_cap, 1, "port_cap")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    mem_set = set(mem_nodes)

    port_pes = set()
    for p_pes in port_pe_groups.values():
        port_pes |= set(p_pes)
    mem_lb = ceil(len(mem_set) / (len(port_pe_groups) * port_cap)) if (mem_set and port_pe_groups) else 0
    if mem_set and not port_pes:
        return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mem_lb": II + 1, "mapping": None}
    if mem_lb > II:
        return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mem_lb": mem_lb, "mapping": None}
    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "scope": "H_HARDWARE", "II": II, "mem_lb": mem_lb, "mapping": {}}

    all_pes = set(connections)
    allowed_pes = {u: (port_pes & all_pes) if u in mem_set else all_pes for u in nodes}
    prob = _build_no_sym_cnf(nodes, edges, connections, II, allowed_pes=allowed_pes)
    if prob["unsat"]:
        return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mem_lb": mem_lb, "mapping": None}

    var_info = prob["var_info"]
    clauses = list(prob["clauses"])
    top_id = max(prob.get("next_var", 1) - 1, max(var_info, default=0))

    for _, p_pes in sorted(port_pe_groups.items()):
        p_set = set(p_pes)
        for cyc in range(II):
            lits = [
                lit for lit, (u, pe, c, _) in var_info.items()
                if u in mem_set and pe in p_set and c == cyc
            ]
            if len(lits) > port_cap:
                card = CardEnc.atmost(lits=lits, bound=port_cap, top_id=top_id)
                top_id = max(top_id, card.nv)
                clauses.extend(card.clauses)

    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        if not solver.solve():
            return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mem_lb": mem_lb, "mapping": None}
        selected = get_selected_literals(solver.get_model(), var_info, nodes)

    mapping = decode_mapping(selected, var_info, II, prob["horizon"])
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"L06 invalid mapping: {reasons}")
    return {"status": STATUS_PROVEN_FEASIBLE, "scope": "H_HARDWARE", "II": II, "mem_lb": mem_lb, "mapping": mapping}


def solve_bandwidth_constrained(nodes, edges, connections, link_cap, II, *, solver_name="g3"):
    """Directed link bandwidth reservation per cycle solver (L07, H scope)."""
    _check_int(II, 1, "II")
    _check_int(link_cap, 1, "link_cap")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": {}}

    prob = _build_fixed_ii_cnf(nodes, edges, connections, II)
    if prob["unsat"]:
        return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": None}

    var_info = prob["var_info"]
    placements = build_L(var_info, nodes)
    clauses = list(prob["clauses"])
    nxt = max((abs(l) for c in clauses for l in c), default=0)
    nxt = max(nxt, max(var_info, default=0)) + 1

    link_uses = defaultdict(list)  # (pe_u, pe_v, cyc) -> list of edge-transfer vars
    for e_idx, (u, v, d) in enumerate(edges):
        for lu in placements[u]:
            _, pe_u, cs, _ = var_info[lu]
            for lv in placements[v]:
                _, pe_v, _, _ = var_info[lv]
                if pe_u == pe_v or pe_v not in connections.get(pe_u, set()):
                    continue
                delay = folded_dependency_delay(lu, lv, var_info, d, II)
                if 1 <= delay <= II:
                    act = nxt
                    nxt += 1
                    clauses.append([-lu, -lv, act])
                    for step in range(delay):
                        link_uses[(pe_u, pe_v, (cs + step) % II)].append(act)

    top_id = nxt - 1
    for lits in link_uses.values():
        if len(lits) > link_cap:
            card = CardEnc.atmost(lits=lits, bound=link_cap, top_id=top_id)
            top_id = max(top_id, card.nv)
            clauses.extend(card.clauses)

    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        if not solver.solve():
            return {"status": STATUS_PROVEN_INFEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": None}
        selected = get_selected_literals(solver.get_model(), var_info, nodes)

    mapping = decode_mapping(selected, var_info, II, prob["horizon"])
    ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not ok:
        raise AssertionError(f"L07 invalid mapping: {reasons}")
    return {"status": STATUS_PROVEN_FEASIBLE, "scope": "H_HARDWARE", "II": II, "mapping": mapping}


# =====================================================================
# M02-M10: Exact objective optimization & Pareto frontier
# =====================================================================


def _solve_min_makespan_core(nodes, edges, connections, II, *, register_count=None, solver_name="g3"):
    """Exact minimum makespan ``max_t - min_t + 1`` at fixed ``II`` (optionally with ``M_abstract`` RA)."""
    if not nodes:
        ra = None if register_count is None else register_allocation(
            {}, edges, II, register_count, nodes=nodes, connections=connections
        )
        return {"status": STATUS_PROVEN_FEASIBLE, "II": II, "mapping": {}, "makespan": 0, "register_allocation": ra}

    domains, horizon, _ = _all_slack_domains(nodes, edges, II)
    if domains is None:
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "makespan": None, "register_allocation": None}

    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    var_info, _ = symmetry_anchor_candidates(sparse["placements"], var_info, nodes, edges, connections)
    placements = build_L(var_info, nodes)
    var_info, _ = prune_placements(placements, var_info, edges, connections, II, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[u] for u in nodes):
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "makespan": None, "register_allocation": None}

    nxt = max(var_info) + 1
    clauses = []
    for node_lits in placements.values():
        clauses.append(list(node_lits))
        amo_gen, nxt = iter_amo_clauses(node_lits, nxt, mode="hybrid", threshold=6)
        clauses.extend(amo_gen)
    slots = defaultdict(list)
    for lit, (_, pe, cyc, _) in var_info.items():
        slots[(pe, cyc)].append(lit)
    for slot_lits in slots.values():
        if len(slot_lits) >= 2:
            amo_gen, nxt = iter_amo_clauses(slot_lits, nxt, mode="hybrid", threshold=6)
            clauses.extend(amo_gen)
    stats = {}
    clauses.extend(
        iter_factorized_c3_clauses(placements, var_info, edges, connections, II, nxt, mode="adaptive", stats=stats)
    )
    nxt = stats.get("next_var", nxt)

    # Exact makespan tracking variables: le_min[t] (min_t <= t) and ge_max[t] (max_t >= t)
    le_min = [nxt + t for t in range(horizon)]
    nxt += horizon
    ge_max = [nxt + t for t in range(horizon)]
    nxt += horizon
    for t in range(horizon - 1):
        clauses.append([-le_min[t], le_min[t + 1]])
        clauses.append([-ge_max[t + 1], ge_max[t]])
    for lit, (_, _, cyc, it) in var_info.items():
        t_abs = inverse_fold(cyc, it, II, horizon)
        if 0 <= t_abs < horizon:
            clauses.append([-lit, le_min[t_abs]])
            clauses.append([-lit, ge_max[t_abs]])

    best = None
    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        while solver.solve():
            model = solver.get_model()
            selected = get_selected_literals(model, var_info, nodes)
            mapping = decode_mapping(selected, var_info, II, horizon)
            ok, reasons = validate_mapping(nodes, edges, connections, II, mapping)
            if not ok:
                raise AssertionError(f"makespan solver invalid mapping: {reasons}")

            ra = None
            if register_count is not None:
                ra = register_allocation(
                    mapping, edges, II, register_count,
                    nodes=nodes, connections=connections, iteration_convention="absolute",
                )
                if ra.get("status") != STATUS_PROVEN_FEASIBLE or ra.get("proven_feasible") is not True:
                    if ra.get("status") == STATUS_PROVEN_INFEASIBLE and ra.get("proven_infeasible") is True:
                        solver.add_clause(build_blocking_clause(selected))
                        continue
                    return {
                        "status": STATUS_UNKNOWN,
                        "II": II,
                        "mapping": best["mapping"] if best is not None else None,
                        "makespan": best["makespan"] if best is not None else None,
                        "register_allocation": best["register_allocation"] if best is not None else None,
                        "failure_reason": f"RA_{ra.get('status', STATUS_UNKNOWN)}",
                    }

            ms = _makespan_of(mapping)
            if best is None or ms < best["makespan"]:
                best = {"mapping": mapping, "makespan": ms, "register_allocation": ra}
            if ms <= 1:
                break
            # Enforce max_t - min_t <= (ms - 1) - 1 = ms - 2 => forbid le_min[t] & ge_max[t + ms - 1]
            span_limit = ms - 2
            for t_low in range(horizon - span_limit - 1):
                solver.add_clause([-le_min[t_low], -ge_max[t_low + span_limit + 1]])

    if best is None:
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "mapping": None, "makespan": None, "register_allocation": None}
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "mapping": best["mapping"],
        "makespan": best["makespan"],
        "register_allocation": best["register_allocation"],
    }


def minimize_makespan(nodes, edges, connections, II, *, solver_name="g3"):
    """Exact minimum makespan ``max_finish - min_start`` at fixed ``II`` (M03)."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    return _solve_min_makespan_core(nodes, edges, connections, II, solver_name=solver_name)


def minimize_schedule_latency(nodes, edges, connections, II, trip_count=4, *, solver_name="g3"):
    """Exact fixed-trip-count schedule latency ``(trip_count - 1) * II + makespan`` (M02)."""
    _check_int(II, 1, "II")
    _check_int(trip_count, 1, "trip_count")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    res = _solve_min_makespan_core(nodes, edges, connections, II, solver_name=solver_name)
    if res["status"] != STATUS_PROVEN_FEASIBLE:
        res["schedule_latency"] = None
        res["trip_count"] = trip_count
        return res
    ms = res["makespan"]
    res["trip_count"] = trip_count
    res["schedule_latency"] = 0 if not nodes else (trip_count - 1) * II + ms
    return res


def minimize_registers_fixed_ii(nodes, edges, connections, II, max_r=10, *, solver_name="g3"):
    """Exact minimum feasible ``R`` per PE under ``M_abstract`` at fixed ``II`` (M04)."""
    _check_int(II, 1, "II")
    _check_int(max_r, 0, "max_r")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    unknown_seen = False
    for r in range(0, max_r + 1):
        res = solve_fixed_ii_lazy_ra_cuts(nodes, edges, connections, II, r, solver_name=solver_name)
        if res["status"] == STATUS_PROVEN_FEASIBLE:
            if unknown_seen:
                return {
                    "status": STATUS_UNKNOWN,
                    "II": II,
                    "min_registers": None,
                    "upper_bound_registers": r,
                    "mapping": res["mapping"],
                    "register_allocation": res["register_allocation"],
                }
            return {
                "status": STATUS_PROVEN_FEASIBLE,
                "II": II,
                "min_registers": r,
                "mapping": res["mapping"],
                "register_allocation": res["register_allocation"],
            }
        if res["status"] != STATUS_PROVEN_INFEASIBLE:
            unknown_seen = True
    return {
        "status": STATUS_UNKNOWN if unknown_seen else STATUS_PROVEN_INFEASIBLE,
        "II": II,
        "min_registers": None,
        "mapping": None,
        "register_allocation": None,
    }


def minimize_routing_hops(nodes, edges, connections, II, max_hops=2, *, solver_name="g3"):
    """Minimum total routing hops at fixed ``II`` (M05, R scope)."""
    _check_int(II, 1, "II")
    _check_int(max_hops, 1, "max_hops")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    if not nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "II": II, "min_hops": 0, "mapping": {}, "routes": {}}

    domains, _ = _bounded_hop_time_domains(nodes, edges, II, max_hops)
    if domains is None:
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "min_hops": None, "mapping": None, "routes": None}

    all_dists = _shortest_hop_distances(connections)
    dists = {
        src: {dst: d for dst, d in dmap.items() if d <= max_hops}
        for src, dmap in all_dists.items()
    }

    best = None
    pes = sorted(connections)

    nxt = 1
    x = {}
    info_map = {}
    for u in nodes:
        for pe in pes:
            for t in domains[u]:
                x[(u, pe, t)] = nxt
                info_map[nxt] = (u, pe, t)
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

    # Edge lower-bound hop variables: for each edge (u, v, d) and distance k in 1..max_hops
    edge_hop_lits = []
    edge_hop_weights = []
    for u, v, d in edges:
        for pe_u in pes:
            for t_u in domains[u]:
                lu = x[(u, pe_u, t_u)]
                allowed = []
                for pe_v, hd in dists[pe_u].items():
                    min_delta = max(1, hd)
                    max_delta = max_hops * II
                    for t_v in domains[v]:
                        delta = t_v + d * II - t_u
                        if min_delta <= delta <= max_delta:
                            lv = x[(v, pe_v, t_v)]
                            allowed.append(lv)
                            if hd > 0:
                                hv = nxt
                                nxt += 1
                                clauses.append([-lu, -lv, hv])
                                edge_hop_lits.append(hv)
                                edge_hop_weights.append(hd)
                clauses.append([-lu, *allowed])

    # Unary proxy expansion for weighted PB sum(hd * hv) <= bound via CardEnc.atmost
    hop_proxies = []
    for hv, w in zip(edge_hop_lits, edge_hop_weights):
        if w == 1:
            hop_proxies.append(hv)
        else:
            for _ in range(w):
                p = nxt
                nxt += 1
                clauses.append([-hv, p])
                hop_proxies.append(p)

    top_id = nxt - 1
    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        while solver.solve():
            model = set(solver.get_model())
            selected = [v for v in info_map if v in model]
            mapping = {info_map[v][0]: (info_map[v][1], info_map[v][2]) for v in selected}
            routed = find_multihop_spacetime_routes(
                mapping, edges, connections, II, max_hops=max_hops, optimize_hops=True
            )
            if not routed["feasible"]:
                if not routed.get("complete", True):
                    return {
                        "status": STATUS_UNKNOWN,
                        "II": II,
                        "min_hops": best["min_hops"] if best else None,
                        "mapping": best["mapping"] if best else None,
                        "routes": best["routes"] if best else None,
                    }
                solver.add_clause([-v for v in selected])
                continue
            hops = routed["total_hops"]
            if best is None or hops < best["min_hops"]:
                best = {"min_hops": hops, "mapping": mapping, "routes": routed["routes"]}
            if hops == 0:
                break
            if not routed.get("complete", True):
                return {
                    "status": STATUS_UNKNOWN,
                    "II": II,
                    "min_hops": best["min_hops"],
                    "mapping": best["mapping"],
                    "routes": best["routes"],
                }
            # Block current mapping and tighten lower-bound sum of edge shortest-path hops <= hops - 1
            solver.add_clause([-v for v in selected])
            if len(hop_proxies) > hops - 1:
                card = CardEnc.atmost(lits=hop_proxies, bound=hops - 1, top_id=top_id)
                top_id = max(top_id, card.nv)
                for cl in card.clauses:
                    solver.add_clause(cl)

    if best is None:
        return {"status": STATUS_PROVEN_INFEASIBLE, "II": II, "min_hops": None, "mapping": None, "routes": None}
    return {
        "status": STATUS_PROVEN_FEASIBLE,
        "II": II,
        "min_hops": best["min_hops"],
        "mapping": best["mapping"],
        "routes": best["routes"],
    }


def solve_lexicographic_multi_obj(nodes, edges, connections, min_ii, max_ii, max_r=10):
    """Exact lexicographic optimization: ``min II -> min R -> min makespan`` (M09)."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    _check_int(max_r, 0, "max_r")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    mii = compute_mii(nodes, edges, len(connections)) if nodes else 1
    start_ii = max(min_ii, mii)

    for ii in range(start_ii, max_ii + 1):
        r_res = minimize_registers_fixed_ii(nodes, edges, connections, ii, max_r=max_r)
        if r_res["status"] == STATUS_PROVEN_INFEASIBLE:
            continue
        if r_res["status"] != STATUS_PROVEN_FEASIBLE:
            return {
                "status": STATUS_UNKNOWN,
                "II": None,
                "R": None,
                "makespan": None,
                "mapping": None,
                "register_allocation": None,
            }
        r_star = r_res["min_registers"]
        ms_res = _solve_min_makespan_core(nodes, edges, connections, ii, register_count=r_star)
        if ms_res["status"] != STATUS_PROVEN_FEASIBLE:
            if ms_res["status"] == STATUS_PROVEN_INFEASIBLE:
                raise AssertionError("feasible (II, R*) must admit a minimum makespan")
            return {
                "status": STATUS_UNKNOWN,
                "II": None,
                "R": None,
                "makespan": None,
                "mapping": None,
                "register_allocation": None,
            }
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "II": ii,
            "R": r_star,
            "makespan": ms_res["makespan"],
            "mapping": ms_res["mapping"],
            "register_allocation": ms_res["register_allocation"],
        }

    return {
        "status": STATUS_PROVEN_INFEASIBLE,
        "II": None,
        "R": None,
        "makespan": None,
        "mapping": None,
        "register_allocation": None,
    }


def enumerate_pareto_frontier(nodes, edges, connections, min_ii, max_ii, max_r=6):
    """Exact nondominated ``(II, R, makespan)`` Pareto frontier under declared bounds (M10)."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    _check_int(max_r, 0, "max_r")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    mii = compute_mii(nodes, edges, len(connections)) if nodes else 1
    start_ii = max(min_ii, mii)
    candidates = []
    unresolved_points = []

    for ii in range(start_ii, max_ii + 1):
        for r in range(0, max_r + 1):
            ms_res = _solve_min_makespan_core(nodes, edges, connections, ii, register_count=r)
            if ms_res["status"] == STATUS_PROVEN_FEASIBLE:
                candidates.append({
                    "II": ii,
                    "R": r,
                    "makespan": ms_res["makespan"],
                    "mapping": ms_res["mapping"],
                    "register_allocation": ms_res["register_allocation"],
                })
            elif ms_res["status"] != STATUS_PROVEN_INFEASIBLE:
                unresolved_points.append({"II": ii, "R": r, "status": ms_res["status"]})

    frontier = []
    for p in candidates:
        dominated = any(
            q is not p
            and q["II"] <= p["II"]
            and q["R"] <= p["R"]
            and q["makespan"] <= p["makespan"]
            and (q["II"], q["R"], q["makespan"]) != (p["II"], p["R"], p["makespan"])
            for q in candidates
        )
        if not dominated:
            frontier.append(p)

    frontier.sort(key=lambda pt: (pt["II"], pt["R"], pt["makespan"]))
    return {
        "status": STATUS_UNKNOWN if unresolved_points else (STATUS_PROVEN_FEASIBLE if frontier else STATUS_PROVEN_INFEASIBLE),
        "frontier": frontier,
        "all_feasible_minima": candidates,
        "unresolved_points": unresolved_points,
        "bounds": {"min_ii": min_ii, "max_ii": max_ii, "max_r": max_r},
    }
