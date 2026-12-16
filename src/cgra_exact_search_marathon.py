"""Exact temporal-master / O6 spatial-subproblem minimum-II search."""

from dataclasses import dataclass
from time import perf_counter

from pysat.solvers import Solver

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_domain_stage6 import build_sparse_placements, tight_offset_time_domains
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED,
    _checked_connections,
    _checked_graph,
    compute_res_ii,
    get_selected_literals,
)
from src.cgra_v3_research import hall_matching_resource_check
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    register_allocation,
)


@dataclass(frozen=True)
class ArchitectureContext:
    """II-independent inputs reused across each II attempt."""

    nodes: tuple
    edges: tuple
    connections: dict
    recurrence_lb: int
    recurrence_witness: tuple


def _context(nodes, edges, connections):
    from src.minimum_ii_domain import recurrence_bound_scc

    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    recurrence_lb, recurrence_witness = recurrence_bound_scc(nodes, edges)
    return ArchitectureContext(nodes, edges, connections, recurrence_lb, recurrence_witness)


def _temporal_bounds(context, II):
    """Drop bounds one at a time only when retained arcs imply them."""
    edges = tuple(dict.fromkeys(context.edges))
    arcs = set()
    for source, destination, distance in edges:
        arcs.update(((source, destination, (1 - distance) * II),
                     (destination, source, distance * II - 1)))
    kept = set(arcs)
    node_order = {node: index for index, node in enumerate(context.nodes)}
    arc_order = lambda arc: (node_order[arc[0]], node_order[arc[1]], arc[2])
    for arc in sorted(arcs, key=arc_order):
        source, destination, weight = arc
        dist = {node: float("inf") for node in context.nodes}
        dist[source] = 0
        for _ in range(len(context.nodes) - 1):
            changed = False
            for u, v, cost in sorted(kept - {arc}, key=arc_order):
                if dist[u] == float("inf"):
                    continue
                if dist[u] + cost < dist[v]:
                    dist[v] = dist[u] + cost
                    changed = True
            if not changed:
                break
        negative_cycle = any(
            dist[u] != float("inf") and dist[u] + cost < dist[v]
            for u, v, cost in kept - {arc}
        )
        if negative_cycle:
            continue
        if dist[destination] <= weight and dist[destination] != float("inf"):
            kept.remove(arc)
            continue
    return tuple(sorted(kept, key=arc_order))


def _master_assignments(context, domains, II):
    """Build and enumerate time-only assignments; each rejected vector gets a no-good."""
    nodes = context.nodes
    time_lits = {}
    next_var = 1
    for node in nodes:
        time_lits[node] = {}
        for time in domains[node]:
            time_lits[node][time] = next_var
            next_var += 1
    master = Solver(name="g3")
    for node in nodes:
        lits = list(time_lits[node].values())
        master.add_clause(lits)
        for i, lit in enumerate(lits):
            for other in lits[i + 1:]:
                master.add_clause([-lit, -other])
    clauses = set()
    for source, destination, weight in _temporal_bounds(context, II):
        for source_time, source_lit in time_lits[source].items():
            allowed = [
                time_lits[destination][destination_time]
                for destination_time in time_lits[destination]
                if destination_time <= source_time + weight
            ]
            clause = tuple([-source_lit, *allowed])
            if clause not in clauses:
                clauses.add(clause)
                master.add_clause(clause)
    return master, time_lits


def solve_exact_temporal_min_ii(
    nodes, edges, connections, register_count=None, *, min_ii=1, max_ii=12,
    ra_timeout_seconds=25.0, use_hall_check=True, max_temporal_checks=None,
    temporal_timeout_seconds=None,
):
    """Search IIs exactly using temporal no-goods and a complete O6 spatial check."""
    if (max_temporal_checks is not None
            and (not isinstance(max_temporal_checks, int) or isinstance(max_temporal_checks, bool)
                 or max_temporal_checks < 0)):
        raise ValueError("max_temporal_checks must be a non-negative integer or None")
    if temporal_timeout_seconds is not None and temporal_timeout_seconds < 0:
        raise ValueError("temporal_timeout_seconds must be >= 0")
    context = _context(nodes, edges, connections)
    if not context.nodes:
        return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": min_ii, "mapping": {},
                "horizon": 1, "folded_mapping": {}, "register_allocation": None}
    start_ii = max(
        min_ii, compute_res_ii(len(context.nodes), len(context.connections)),
        context.recurrence_lb,
    )
    if start_ii > max_ii:
        return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None}

    for II in range(start_ii, max_ii + 1):
        checks = 0
        deadline = (None if temporal_timeout_seconds is None
                    else perf_counter() + temporal_timeout_seconds)
        domains, horizon, _ = tight_offset_time_domains(context.nodes, context.edges, II)
        if domains is None:
            continue
        sparse = build_sparse_placements(context.nodes, domains, context.connections, II, horizon)
        placements, var_info = sparse["placements"], sparse["var_info"]
        if use_hall_check and not hall_matching_resource_check(placements, var_info, context.nodes)["feasible"]:
            continue
        master, time_lits = _master_assignments(context, domains, II)
        try:
            while True:
                if ((max_temporal_checks is not None and checks >= max_temporal_checks)
                        or (deadline is not None and perf_counter() >= deadline)):
                    return {"status": STATUS_UNKNOWN, "minimum_ii": None,
                            "unresolved_ii": II, "mapping": None,
                            "temporal_checks": checks, "reason": "TEMPORAL_BUDGET"}
                master_sat = master.solve()
                if master_sat is None:
                    return {"status": STATUS_UNKNOWN, "minimum_ii": None,
                            "unresolved_ii": II, "mapping": None,
                            "temporal_checks": checks, "reason": "TEMPORAL_SOLVER_UNKNOWN"}
                if master_sat is False:
                    break
                checks += 1
                model = set(master.get_model())
                chosen_times = {
                    node: next(t for t, lit in time_lits[node].items() if lit in model)
                    for node in context.nodes
                }
                selected_times = [time_lits[node][chosen_times[node]] for node in context.nodes]
                restricted = {
                    node: [lit for lit in placements[node]
                           if var_info[lit][2] - (var_info[lit][3] + 1) * II
                           == chosen_times[node] - horizon]
                    for node in context.nodes
                }
                if any(not restricted[node] for node in context.nodes):
                    master.add_clause([-lit for lit in selected_times])
                    continue
                with Solver(name="g3") as spatial:
                    c1, c2, c3 = {}, {}, {}
                    nxt = max(var_info, default=0) + 1
                    for clause in _iter_c1_stream(restricted, nxt, "hybrid", 6, c1):
                        spatial.add_clause(clause)
                    nxt = c1["next_var"]
                    for clause in _iter_c2_stream(restricted, var_info, nxt, "hybrid", 6, c2):
                        spatial.add_clause(clause)
                    nxt = c2["next_var"]
                    for clause in iter_compact_c3_clauses(
                        restricted, var_info, context.edges, context.connections, II,
                        nxt, mode="adaptive", stats=c3, variant="O6",
                    ):
                        spatial.add_clause(clause)
                    while True:
                        spatial_sat = spatial.solve()
                        if spatial_sat is None:
                            return {"status": STATUS_UNKNOWN, "minimum_ii": None,
                                    "unresolved_ii": II, "mapping": None,
                                    "temporal_checks": checks, "reason": "SPATIAL_SOLVER_UNKNOWN"}
                        if spatial_sat is False:
                            break
                        chosen = get_selected_literals(spatial.get_model(), var_info, context.nodes)
                        mapping = decode_mapping(chosen, var_info, II, horizon)
                        if not validate_mapping(context.nodes, context.edges, context.connections, II, mapping)[0]:
                            raise AssertionError("temporal decomposition returned an invalid mapping")
                        folded = {
                            var_info[lit][0]: (var_info[lit][1], var_info[lit][2], var_info[lit][3])
                            for lit in chosen
                        }
                        if register_count is None:
                            return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": II,
                                    "mapping": mapping, "horizon": horizon,
                                    "folded_mapping": folded, "register_allocation": None}
                        alloc = register_allocation(
                            folded, context.edges, II, register_count, nodes=context.nodes,
                            connections=context.connections, timeout_seconds=ra_timeout_seconds,
                        )
                        if alloc.get("status") == STATUS_PROVEN_FEASIBLE and alloc.get("proven_feasible") is True:
                            return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": II,
                                    "mapping": mapping, "horizon": horizon,
                                    "folded_mapping": folded,
                                    "register_allocation": alloc}
                        if alloc.get("status") in (STATUS_TIMEOUT, STATUS_UNKNOWN):
                            return {"status": alloc["status"], "minimum_ii": None,
                                    "unresolved_ii": II, "mapping": None}
                        if alloc.get("status") != STATUS_PROVEN_INFEASIBLE or alloc.get("proven_infeasible") is not True:
                            return {"status": STATUS_UNKNOWN, "minimum_ii": None,
                                    "unresolved_ii": II, "mapping": None}
                        spatial.add_clause([-lit for lit in chosen])
                # This cut excludes only a complete temporal assignment whose
                # unrestricted O6 spatial subproblem has no feasible placement.
                master.add_clause([-lit for lit in selected_times])
        finally:
            master.delete()
    return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None, "mapping": None}
