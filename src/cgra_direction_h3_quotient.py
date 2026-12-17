"""True anonymous-coordinate quotient for structural twin placements.

Twin labels are removed from the SAT placement layer.  A group has one Boolean
per shared coordinate and an exact-k cardinality; a model is canonically lifted
before the existing mapping and M_abstract validators are applied.  C3/RA are
checked by exact lazy cuts, so no allocator-relevant constraint is projected
away.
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
    """Assign sorted occupied coordinates to sorted labels, one-to-one."""
    members = sorted(group, key=str)
    coords = sorted(set(coordinates), key=lambda x: (x[0], x[1]))
    if len(members) != len(coords):
        raise ValueError("a twin group needs exactly one distinct coordinate per member")
    return dict(zip(members, coords))


def _exactly(lits, count, top):
    return CardEnc.equals(lits=list(lits), bound=count, top_id=top, encoding=EncType.seqcounter)


def solve_direction_h3_min_ii(nodes, edges, links, register_count=4, *,
                              min_ii=1, max_ii=12, wall_timeout=10.0,
                              ra_timeout_seconds=2.0, solver_name="g3"):
    """Search exact minimum II using anonymous occupancy for detected twin groups.

    C3 and M_abstract RA are enforced by independent post-checks with blocking
    clauses. This preserves completeness while keeping their label-sensitive
    details out of the quotient formula.
    """
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    if register_count is not None and (type(register_count) is not int or register_count < 0):
        raise ValueError("register_count must be a non-negative integer or None")
    if (isinstance(wall_timeout, bool) or not isinstance(wall_timeout, (int, float))
            or not isfinite(wall_timeout) or wall_timeout <= 0):
        raise ValueError("wall_timeout must be positive and finite")
    groups = detect_structural_twin_groups(nodes, edges)
    grouped = {n for g in groups for n in g}
    deadline = monotonic() + wall_timeout
    trace = {"twin_groups": [list(g) for g in groups], "quotient_primary_vars": 0,
             "c1_clauses": 0, "c2_clauses": 0, "lazy_c3_cuts": 0,
             "ra_cuts": 0, "ra_calls": 0}
    start = max(min_ii, compute_mii(nodes, edges, len(links))) if nodes else min_ii

    for ii in range(start, max_ii + 1):
        if monotonic() >= deadline:
            return {"status": STATUS_TIMEOUT, "minimum_ii": None,
                    "mapping": None, "runtime_feature_trace": trace}
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            continue
        sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
        vi, p = sparse["var_info"], sparse["placements"]
        # Build one quotient variable per unique (PE, absolute-time) coordinate.
        objects, var_info, next_var = {}, {}, 1
        group_specs = []
        for group in groups:
            coordsets = [{(vi[l][1], inverse_fold(vi[l][2], vi[l][3], ii, horizon)) for l in p[n]}
                         for n in group]
            if not coordsets or any(s != coordsets[0] for s in coordsets[1:]):
                continue
            coords = sorted(coordsets[0])
            lits = []
            for pe, time in coords:
                lit = next_var; next_var += 1
                lits.append(lit); var_info[lit] = (tuple(group), pe, time)
            objects[("group", tuple(group))] = (lits, len(group))
            group_specs.append((tuple(group), coords, lits))
        represented = {n for g, _, _ in group_specs for n in g}
        for n in nodes:
            if n in represented:
                continue
            lits = []
            for old in p[n]:
                _, pe, cyc, it = vi[old]
                lit = next_var; next_var += 1
                lits.append(lit); var_info[lit] = (n, pe, inverse_fold(cyc, it, ii, horizon))
            objects[("node", n)] = (lits, 1)

        clauses = []
        # C1: exactly one for singleton nodes; exactly |G| for each quotient group.
        for obj, (lits, amount) in objects.items():
            if amount > len(lits):
                clauses.append([])
                continue
            enc = _exactly(lits, amount, next_var)
            clauses.extend(enc.clauses); next_var = max(next_var, enc.nv + 1)
            trace["c1_clauses"] += len(enc.clauses)
        # C2: every coordinate belongs to at most one (ordinary or anonymous) op.
        by_slot = defaultdict(list)
        for lit, (_, pe, time) in var_info.items():
            by_slot[pe, time % ii].append(lit)
        for lits in by_slot.values():
            for a in range(len(lits)):
                for b in range(a + 1, len(lits)):
                    clauses.append([-lits[a], -lits[b]])
                    trace["c2_clauses"] += 1
        trace["quotient_primary_vars"] = max(trace["quotient_primary_vars"], len(var_info))

        with Solver(name=solver_name, bootstrap_with=clauses) as solver:
            timer = None
            timed_out = [False]
            if wall_timeout is not None:
                def interrupt():
                    timed_out[0] = True
                    solver.interrupt()
                timer = threading.Timer(max(0.001, deadline - monotonic()), interrupt)
                timer.start()
            try:
                while monotonic() < deadline:
                    sat = solver.solve_limited(expect_interrupt=True)
                    if timed_out[0] or sat is None:
                        return {"status": STATUS_TIMEOUT, "minimum_ii": None,
                                "mapping": None, "runtime_feature_trace": trace}
                    if sat is False:
                        break
                    positive = {v for v in solver.get_model() if v > 0}
                    mapping = {}
                    selected = []
                    for group, coords, lits in group_specs:
                        occupied = [coord for coord, lit in zip(coords, lits) if lit in positive]
                        mapping.update(canonical_reconstruct_group(group, occupied))
                        selected.extend(lit for lit in lits if lit in positive)
                    for n in nodes:
                        if n in represented:
                            continue
                        lit = next(l for l in objects[("node", n)][0] if l in positive)
                        _, pe, time = var_info[lit]
                        mapping[n] = (pe, time); selected.append(lit)

                    valid, _ = validate_mapping(nodes, edges, links, ii, mapping)
                    if not valid:
                        solver.add_clause([-lit for lit in selected])
                        trace["lazy_c3_cuts"] += 1
                        continue
                    folded = {}
                    for n, (pe, time) in mapping.items():
                        cycle = (time - horizon) % ii
                        iteration = (horizon + cycle - time) // ii - 1
                        folded[n] = (pe, cycle, iteration)
                    if register_count is None:
                        alloc = None
                    else:
                        trace["ra_calls"] += 1
                        alloc = register_allocation(folded, edges, ii, register_count,
                            nodes=nodes, connections=links, timeout_seconds=ra_timeout_seconds)
                    if register_count is None or alloc.get("status") == STATUS_PROVEN_FEASIBLE:
                        return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": ii,
                                "certified_lb": ii, "mapping": mapping, "horizon": horizon,
                                "folded_mapping": folded, "register_allocation": alloc,
                                "runtime_feature_trace": trace}
                    if alloc.get("status") == STATUS_PROVEN_INFEASIBLE:
                        solver.add_clause([-lit for lit in selected]); trace["ra_cuts"] += 1
                        continue
                    if alloc.get("status") == STATUS_TIMEOUT:
                        return {"status": STATUS_TIMEOUT, "minimum_ii": None,
                                "mapping": None, "runtime_feature_trace": trace}
                    return {"status": "UNKNOWN", "minimum_ii": None, "mapping": None,
                            "runtime_feature_trace": trace}
            finally:
                if timer is not None:
                    timer.cancel()
    return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
            "certified_lb": max_ii + 1, "mapping": None, "runtime_feature_trace": trace}
