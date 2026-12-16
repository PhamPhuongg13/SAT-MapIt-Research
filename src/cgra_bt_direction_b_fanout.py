"""First-overwrite capacity bounds and exact scheduling for isolated stars."""

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED, _check_int, _checked_connections, _checked_graph,
)
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, register_allocation


def solve_fanout_aware_min_ii(
    nodes, edges, connections, register_count=None, *,
    min_ii=1, max_ii=12, ra_timeout_seconds=25.0,
):
    """Find minimum II with a directed hub capacity bound and O6 fallback."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    if register_count is not None:
        _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(connections)
    outgoing = {pe: sorted(neighbors - {pe}) for pe, neighbors in links.items()}
    hub_pe = max(outgoing, key=lambda pe: (len(outgoing[pe]), -pe))
    degree = len(outgoing[hub_pe])

    sinks = {node: set() for node in nodes}
    for u, v, _ in edges:
        if u != v:
            sinks[u].add(v)
    hub = max(nodes, key=lambda node: len(sinks[node]), default=None)
    fanout = len(sinks[hub]) if nodes else 0

    # A same-PE consumer at delay s bounds every remote consumer by s.
    bound = (fanout + degree - 1) // degree if degree else fanout + 1
    start = max(min_ii, bound)
    trace = {"fanout_lower_bound": bound, "star_constructed": False, "ra_calls": 0}
    if start > max_ii:
        return {
            "status": SEARCH_LIMIT_REACHED, "minimum_ii": None, "mapping": None,
            "certified_lb": start, "runtime_feature_trace": trace,
        }

    # Only a complete distance-zero star has unconditionally interchangeable leaves.
    if not degree or not fanout or set(edges) != {(hub, v, 0) for v in nodes if v != hub}:
        result = solve_compact_min_ii(
            nodes, edges, links, register_count, min_ii=start, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout_seconds,
        )
        result["runtime_feature_trace"].update(fanout_lower_bound=bound, star_constructed=False)
        return result

    ii = start
    slots = ((pe, delay) for delay in range(1, ii + 1) for pe in outgoing[hub_pe])
    leaves = (node for node in nodes if node != hub)
    mapping = {hub: (hub_pe, 0), **dict(zip(leaves, slots))}
    valid, reasons = validate_mapping(nodes, edges, links, ii, mapping)
    if not valid:
        raise AssertionError(f"star construction invalid: {reasons}")

    horizon = ii + 1
    folded = {node: (pe, (time - horizon) % ii, (horizon - 1 - time) // ii)
              for node, (pe, time) in mapping.items()}
    allocation = None
    if register_count is not None:
        trace["ra_calls"] += 1
        allocation = register_allocation(
            folded, edges, ii, register_count, nodes=nodes, connections=links,
            timeout_seconds=ra_timeout_seconds,
        )
        if allocation.get("proven_feasible") is not True:
            return {
                "status": allocation["status"], "minimum_ii": None, "mapping": None,
                "certified_lb": ii, "unresolved_ii": ii, "runtime_feature_trace": trace,
            }
    trace["star_constructed"] = True
    return {
        "status": STATUS_PROVEN_FEASIBLE, "minimum_ii": ii, "certified_lb": ii,
        "mapping": mapping, "horizon": horizon, "folded_mapping": folded,
        "register_allocation": allocation, "runtime_feature_trace": trace,
    }
