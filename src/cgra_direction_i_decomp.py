"""Direction I: structural routing with a constructive probe and exact O6."""

from time import monotonic
from math import ceil

from src.cgra_b3p_phase_lifted import _b3_search, STATUS_UNKNOWN_LOCAL
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, register_allocation


def _single_directed_cycle(nodes, edges):
    """Return cycle distance if the graph is exactly one directed simple cycle."""
    if not nodes or len(edges) != len(nodes):
        return None
    outgoing, incoming = {n: [] for n in nodes}, {n: [] for n in nodes}
    for u, v, d in edges:
        outgoing[u].append((v, d))
        incoming[v].append(u)
    if any(len(outgoing[n]) != 1 or len(incoming[n]) != 1 for n in nodes):
        return None
    seen, node, distance = set(), nodes[0], 0
    while node not in seen:
        seen.add(node)
        node, d = outgoing[node][0]
        distance += d
    return distance if node == nodes[0] and len(seen) == len(nodes) else None


def weak_components(nodes, edges):
    """Return weak components while retaining isolated nodes."""
    adjacency = {n: set() for n in nodes}
    for u, v, _ in edges:
        adjacency[u].add(v)
        adjacency[v].add(u)
    remaining, result = set(nodes), []
    while remaining:
        root = min(remaining, key=str)
        component, stack = set(), [root]
        while stack:
            node = stack.pop()
            if node in component:
                continue
            component.add(node)
            stack.extend(adjacency[node] - component)
        remaining -= component
        result.append(tuple(n for n in nodes if n in component))
    return tuple(result)


def solve_direction_i_min_ii(nodes, edges, links, register_count=None, *, min_ii=1,
                             max_ii=30, ra_timeout_seconds=5.0,
                             constructive_seconds=0.25, constructive_budget=100_000,
                             wall_timeout=30.0, **kwargs):
    """Probe each II constructively, then let O6 decide unresolved cases exactly.

    Component information and exact cycle recognition are exposed in the trace;
    placement still uses joint resource constraints across all components.
    """
    if not (type(min_ii) is int and type(max_ii) is int and 1 <= min_ii <= max_ii):
        raise ValueError("expected 1 <= min_ii <= max_ii")
    nodes, edges = tuple(nodes), tuple(tuple(edge) for edge in edges)
    if len(set(nodes)) != len(nodes) or any(
        len(edge) != 3 or edge[0] not in nodes or edge[1] not in nodes
        or type(edge[2]) is not int or edge[2] < 0 for edge in edges
    ):
        raise ValueError("expected unique nodes and non-negative edges with known endpoints")
    started = monotonic()
    cycle_distance = _single_directed_cycle(nodes, edges)
    components = weak_components(nodes, edges)
    probe_trace = []
    # Summing 1 <= edge_delay <= II around a recurrence cycle gives L <= D*II.
    first_ii = max(min_ii, ceil(len(nodes) / cycle_distance)) if cycle_distance else min_ii
    if cycle_distance == 0:
        return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None,
                "certified_lb": max_ii + 1, "mapping": None,
                "runtime_feature_trace": {"direction_i": {
                    "cycle_distance": 0, "component_sizes": list(map(len, components)),
                    "recurrence_cycle_infeasible": True, "probes": []}}}
    for ii in range(first_ii, max_ii + 1):
        remaining = wall_timeout - (monotonic() - started)
        if remaining <= 0:
            return {"status": "UNKNOWN", "minimum_ii": None, "unresolved_ii": ii,
                    "mapping": None, "runtime_feature_trace": {"direction_i": {
                        "cycle_distance": cycle_distance, "component_sizes": list(map(len, components)),
                        "probes": probe_trace}}}
        probe_deadline = monotonic() + min(constructive_seconds, remaining)
        found, allocation = _b3_search(nodes, edges, links, ii, register_count,
                                       probe_deadline, constructive_budget)
        if found not in (None, STATUS_UNKNOWN_LOCAL):
            from src.cgra_search_stage6 import _fold_absolute_mapping
            shift = -min((time for _, time in found.values()), default=0)
            found = {node: (pe, time + shift) for node, (pe, time) in found.items()}
            horizon = max(1, max((time for _, time in found.values()), default=0) + 1)
            folded = _fold_absolute_mapping(found, ii, horizon)
            if register_count is not None:
                allocation = register_allocation(
                    folded, edges, ii, register_count, nodes=nodes, connections=links,
                    timeout_seconds=max(.001, wall_timeout - (monotonic() - started)),
                )
                if allocation.get("proven_feasible") is not True:
                    found = None
                else:
                    return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": ii, "mapping": found,
                            "horizon": horizon, "folded_mapping": folded,
                            "register_allocation": allocation, "method": "Direction-I constructive",
                            "runtime_feature_trace": {"direction_i": {
                                "cycle_distance": cycle_distance, "component_sizes": list(map(len, components)),
                                "probes": probe_trace + [{"ii": ii, "result": "feasible"}]}}}
            else:
                return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": ii, "mapping": found,
                        "horizon": horizon, "folded_mapping": folded,
                        "register_allocation": allocation, "method": "Direction-I constructive",
                        "runtime_feature_trace": {"direction_i": {
                            "cycle_distance": cycle_distance, "component_sizes": list(map(len, components)),
                            "probes": probe_trace + [{"ii": ii, "result": "feasible"}]}}}
        probe_trace.append({"ii": ii, "result": "budget_exhausted" if found == STATUS_UNKNOWN_LOCAL else "no_witness"})
        remaining = wall_timeout - (monotonic() - started)
        if remaining <= 0:
            return {"status": "UNKNOWN", "minimum_ii": None, "unresolved_ii": ii,
                    "mapping": None, "runtime_feature_trace": {"direction_i": {
                        "cycle_distance": cycle_distance, "component_sizes": list(map(len, components)),
                        "probes": probe_trace}}}
        exact = solve_compact_min_ii(
            nodes, edges, links, register_count, min_ii=ii, max_ii=ii,
            variant="O6", ra_timeout_seconds=min(ra_timeout_seconds, remaining), **kwargs)
        if exact.get("status") == STATUS_PROVEN_FEASIBLE:
            exact["method"] = "O6 exact fallback"
            exact.setdefault("runtime_feature_trace", {})["direction_i"] = {
                "cycle_distance": cycle_distance, "component_sizes": list(map(len, components)),
                "probes": probe_trace}
            return exact
        if exact.get("status") != SEARCH_LIMIT_REACHED:
            exact.setdefault("runtime_feature_trace", {})["direction_i"] = {
                "cycle_distance": cycle_distance, "component_sizes": list(map(len, components)),
                "probes": probe_trace}
            return exact
    return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None,
            "certified_lb": max_ii + 1, "mapping": None,
            "runtime_feature_trace": {"direction_i": {
                "cycle_distance": cycle_distance, "component_sizes": list(map(len, components)),
                "probes": probe_trace}}}
