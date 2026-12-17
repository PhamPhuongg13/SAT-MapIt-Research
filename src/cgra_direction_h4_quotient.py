"""H4 exact quotient C3 and conflict-local learning for anonymous twin occupancy.

Timing/link conflicts are projected pairwise. Preservation is projected only
when both dependency endpoints are singletons; ambiguous lifted-label cases use
the exact validator/full-model cut. RA failures always use full-model cuts.
"""
from collections import defaultdict
from math import isfinite
import threading
from time import monotonic

from pysat.card import CardEnc, EncType
from pysat.solvers import Solver

from src.cgra_domain_stage6 import tight_offset_time_domains, build_sparse_placements
from src.cgra_min_ii_verified import _check_int, _checked_connections, _checked_graph, compute_mii
from src.cgra_symmetry_breaking import detect_structural_twin_groups
from src.cgra_verified import inverse_fold
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE, STATUS_PROVEN_INFEASIBLE, STATUS_TIMEOUT,
    register_allocation,
)


def canonical_reconstruct_group(group, coordinates):
    members = sorted(group, key=str)
    coords = sorted(set(coordinates), key=lambda x: (x[0], x[1]))
    if len(members) != len(coords):
        raise ValueError("a twin group needs exactly one distinct coordinate per member")
    return dict(zip(members, coords))


def _exactly(lits, count, top):
    return CardEnc.equals(lits=list(lits), bound=count, top_id=top, encoding=EncType.seqcounter)


def _solve(nodes, edges, links, register_count, *, strategy, min_ii, max_ii,
           wall_timeout, ra_timeout_seconds, solver_name):
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    if register_count is not None and (type(register_count) is not int or register_count < 0):
        raise ValueError("register_count must be a non-negative integer or None")
    if isinstance(wall_timeout, bool) or not isinstance(wall_timeout, (int, float)) or not isfinite(wall_timeout) or wall_timeout <= 0:
        raise ValueError("wall_timeout must be positive and finite")
    groups = detect_structural_twin_groups(nodes, edges)
    node_group = {n: tuple(g) for g in groups for n in g}
    deadline = monotonic() + wall_timeout
    trace = {"strategy": strategy, "twin_groups": [list(g) for g in groups],
             "initial_vars": 0, "final_vars": 0, "initial_clauses": 0,
             "final_clauses": 0, "initial_literals": 0, "final_literals": 0,
             "quotient_primary_vars": 0, "lazy_c3_cuts": 0,
             "binary_cuts": 0, "ternary_cuts": 0, "full_cuts": 0,
             "ra_cuts": 0, "ra_calls": 0, "sat_calls": 0, "learned_literals": 0,
             "direct_timing_link_clauses": 0, "direct_preservation_clauses": 0}
    start = max(min_ii, compute_mii(nodes, edges, len(links))) if nodes else min_ii
    for ii in range(start, max_ii + 1):
        if monotonic() >= deadline:
            break
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            continue
        sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
        old_vi, placements = sparse["var_info"], sparse["placements"]
        objects, var_info, next_var, group_specs = {}, {}, 1, []
        for group in groups:
            coordsets = [{(old_vi[l][1], inverse_fold(old_vi[l][2], old_vi[l][3], ii, horizon)) for l in placements[n]} for n in group]
            if not coordsets or any(s != coordsets[0] for s in coordsets[1:]):
                continue
            coords = sorted(coordsets[0]); lits = []
            for pe, time in coords:
                lit = next_var; next_var += 1; lits.append(lit)
                var_info[lit] = (tuple(group), pe, time)
            objects[("group", tuple(group))] = (lits, len(group))
            group_specs.append((tuple(group), coords, lits))
        represented = {n for g, _, _ in group_specs for n in g}
        for n in nodes:
            if n not in represented:
                lits = []
                for old in placements[n]:
                    _, pe, cyc, it = old_vi[old]
                    lit = next_var; next_var += 1; lits.append(lit)
                    var_info[lit] = (n, pe, inverse_fold(cyc, it, ii, horizon))
                objects[("node", n)] = (lits, 1)
        clauses = []
        for lits, amount in objects.values():
            if amount > len(lits):
                clauses.append([]); continue
            enc = _exactly(lits, amount, next_var); clauses.extend(enc.clauses)
            next_var = max(next_var, enc.nv + 1)
        by_slot = defaultdict(list)
        for lit, (_, pe, time) in var_info.items(): by_slot[pe, time % ii].append(lit)
        for lits in by_slot.values():
            for a in range(len(lits)):
                for b in range(a + 1, len(lits)): clauses.append([-lits[a], -lits[b]])

        lit_by_object = defaultdict(list)
        for lit, (obj, pe, time) in var_info.items():
            lit_by_object[obj].append((lit, (pe, time)))
        def node_lits(n):
            return lit_by_object[node_group.get(n, n)]
        # Exact projected timing and directed-link conflicts. A twin group's
        # incident edge multiset is identical, so each occupied coordinate is
        # subject to the same constraint irrespective of canonical label.
        if strategy in ("a", "ab"):
            for u, v, d in edges:
                if u == v:
                    for lu, (pu, tu) in node_lits(u):
                        delay = tu + d * ii - tu
                        if not 1 <= delay <= ii: clauses.append([-lu]); trace["direct_timing_link_clauses"] += 1
                    continue
                for lu, (pu, tu) in node_lits(u):
                    for lv, (pv, tv) in node_lits(v):
                        delay = tv + d * ii - tu
                        if not (1 <= delay <= ii) or (pu != pv and pv not in links.get(pu, set())):
                            clauses.append([-lu, -lv]); trace["direct_timing_link_clauses"] += 1
            # Preservation is label-independent when source and destination
            # are singletons: every other occupied node on a protected source
            # slot is a real overwriter. Twin endpoint cases stay on fallback.
            for u, v, d in edges:
                if u == v or u in node_group or v in node_group: continue
                for lu, (pu, tu) in node_lits(u):
                    for lv, (pv, tv) in node_lits(v):
                        delay = tv + d * ii - tu
                        if pu == pv or not 1 < delay <= ii: continue
                        for step in range(1, delay):
                            for lw in by_slot.get((pu, (tu + step) % ii), ()):
                                obj, _, _ = var_info[lw]
                                if obj in (u, v): continue
                                clauses.append([-lu, -lv, -lw]); trace["direct_preservation_clauses"] += 1

        trace["quotient_primary_vars"] = max(trace["quotient_primary_vars"], len(var_info))
        trace["initial_vars"] = max(trace["initial_vars"], next_var - 1)
        trace["initial_clauses"] = max(trace["initial_clauses"], len(clauses))
        trace["initial_literals"] = max(trace["initial_literals"], sum(map(len, clauses)))
        with Solver(name=solver_name, bootstrap_with=clauses) as solver:
            learned_literals = 0
            timer = None; timed_out = [False]
            def interrupt(): timed_out.__setitem__(0, True); solver.interrupt()
            timer = threading.Timer(max(.001, deadline - monotonic()), interrupt); timer.start()
            try:
                while monotonic() < deadline:
                    trace["sat_calls"] += 1
                    sat = solver.solve_limited(expect_interrupt=True)
                    if timed_out[0] or sat is None: break
                    if sat is False: break
                    positive = {v for v in solver.get_model() if v > 0}
                    mapping, selected = {}, []
                    for group, coords, lits in group_specs:
                        occupied = [coord for coord, lit in zip(coords, lits) if lit in positive]
                        mapping.update(canonical_reconstruct_group(group, occupied)); selected.extend(l for l in lits if l in positive)
                    for n in nodes:
                        if n in represented: continue
                        lit = next(l for l in objects[("node", n)][0] if l in positive)
                        _, pe, time = var_info[lit]; mapping[n] = (pe, time); selected.append(lit)
                    valid, reasons = validate_mapping(nodes, edges, links, ii, mapping)
                    if not valid:
                        learned = False
                        if strategy in ("b", "ab"):
                            def selected_lit(node):
                                obj = node_group.get(node, node)
                                coordinate = mapping[node]
                                return next((lit for lit, coord in lit_by_object[obj] if coord == coordinate), None)
                            for reason in reasons:
                                edge = reason.get("edge")
                                if edge and reason["kind"] in ("timing", "connectivity"):
                                    lu, lv = selected_lit(edge[0]), selected_lit(edge[1])
                                    if lu and lv:
                                        solver.add_clause([-lu, -lv]); learned_literals += 2; trace["learned_literals"] += 2; trace["binary_cuts"] += 1; learned = True
                                elif edge and reason["kind"] == "preservation":
                                    u, v, _ = edge; w = reason["overwriter"]
                                    if u not in node_group and v not in node_group:
                                        lits = [selected_lit(n) for n in (u, v, w)]
                                        if all(lits):
                                            solver.add_clause([-l for l in lits]); learned_literals += 3; trace["learned_literals"] += 3; trace["ternary_cuts"] += 1; learned = True
                        if not learned:
                            solver.add_clause([-lit for lit in selected]); learned_literals += len(selected); trace["learned_literals"] += len(selected); trace["full_cuts"] += 1
                        trace["lazy_c3_cuts"] += 1; continue
                    folded = {n: (pe, (time - horizon) % ii, (horizon - 1 - time) // ii) for n, (pe, time) in mapping.items()}
                    if register_count is None: alloc = None
                    else:
                        trace["ra_calls"] += 1
                        alloc = register_allocation(folded, edges, ii, register_count, nodes=nodes, connections=links, timeout_seconds=ra_timeout_seconds)
                    if register_count is None or alloc.get("status") == STATUS_PROVEN_FEASIBLE:
                        trace["final_vars"] = next_var - 1; trace["final_clauses"] = solver.nof_clauses(); trace["final_literals"] = trace["initial_literals"] + learned_literals
                        return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": ii, "certified_lb": ii, "mapping": mapping,
                                "horizon": horizon, "folded_mapping": folded, "register_allocation": alloc, "runtime_feature_trace": trace}
                    if alloc.get("status") == STATUS_PROVEN_INFEASIBLE:
                        solver.add_clause([-l for l in selected]); learned_literals += len(selected); trace["learned_literals"] += len(selected); trace["ra_cuts"] += 1; trace["full_cuts"] += 1; continue
                    if alloc.get("status") == STATUS_TIMEOUT:
                        return {"status": STATUS_TIMEOUT, "reason": "RA_TIMEOUT", "unresolved_ii": ii,
                                "minimum_ii": None, "mapping": None, "runtime_feature_trace": trace}
                    return {"status": "UNKNOWN", "reason": "RA_UNKNOWN", "unresolved_ii": ii,
                            "minimum_ii": None, "mapping": None, "runtime_feature_trace": trace}
            finally:
                timer.cancel()
    trace["final_vars"] = trace["initial_vars"]
    trace["final_clauses"] = trace["initial_clauses"] + trace["full_cuts"] + trace["binary_cuts"] + trace["ternary_cuts"]
    trace["final_literals"] = trace["initial_literals"] + trace["learned_literals"]
    return {"status": STATUS_TIMEOUT if monotonic() >= deadline else "SEARCH_LIMIT_REACHED",
            "minimum_ii": None, "mapping": None, "runtime_feature_trace": trace}


def solve_direction_h4a_min_ii(nodes, edges, links, register_count=4, *, min_ii=1, max_ii=12,
                               wall_timeout=10.0, ra_timeout_seconds=2.0, solver_name="g3"):
    return _solve(nodes, edges, links, register_count, strategy="a", min_ii=min_ii, max_ii=max_ii,
                  wall_timeout=wall_timeout, ra_timeout_seconds=ra_timeout_seconds, solver_name=solver_name)


def solve_direction_h4b_min_ii(nodes, edges, links, register_count=4, *, min_ii=1, max_ii=12,
                               wall_timeout=10.0, ra_timeout_seconds=2.0, solver_name="g3"):
    return _solve(nodes, edges, links, register_count, strategy="b", min_ii=min_ii, max_ii=max_ii,
                  wall_timeout=wall_timeout, ra_timeout_seconds=ra_timeout_seconds, solver_name=solver_name)


def solve_direction_h4ab_min_ii(nodes, edges, links, register_count=4, *, min_ii=1, max_ii=12,
                                wall_timeout=10.0, ra_timeout_seconds=2.0, solver_name="g3"):
    return _solve(nodes, edges, links, register_count, strategy="ab", min_ii=min_ii, max_ii=max_ii,
                  wall_timeout=wall_timeout, ra_timeout_seconds=ra_timeout_seconds, solver_name=solver_name)
