"""Compose certified II prefixes with an exact O6 search or star construction."""

from src.cgra_bt_direction_a_benders import solve_benders_min_ii
from src.cgra_bt_direction_b_fanout import solve_fanout_aware_min_ii
from src.cgra_bt_direction_c_bounds import certified_bounds_report
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED, _check_int, _checked_connections, _checked_graph,
)

DIRECTIONS = ("", "A", "B", "C", "AB", "AC", "BC", "ABC")


def solve_unified_min_ii(
    nodes, edges, links, register_count=None, *, directions="B",
    min_ii=1, max_ii=30, ra_timeout_seconds=5.0, benders_wall_timeout=10.0,
):
    """Solve over the requested II interval using the selected directions."""
    if directions not in DIRECTIONS:
        raise ValueError("directions must be one of " + repr(DIRECTIONS))
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    if register_count is not None:
        _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    start = min_ii
    trace = {}
    if "C" in directions:
        report = certified_bounds_report(nodes, edges, links, register_count, max_ii=max_ii)
        trace["direction_c"] = report
        start = max(start, report["lower_bound"])

    search = solve_compact_min_ii
    if "B" in directions:
        search = solve_fanout_aware_min_ii
        if "A" in directions:
            sinks = {node: set() for node in nodes}
            for u, v, _ in edges:
                if u != v:
                    sinks[u].add(v)
            hub = max(nodes, key=lambda node: len(sinks[node]), default=None)
            fanout = len(sinks[hub]) if nodes else 0
            degree = max(len(neighbors - {pe}) for pe, neighbors in links.items())
            bound = (fanout + degree - 1) // degree if degree else fanout + 1
            trace["fanout_lower_bound"] = bound
            start = max(start, bound)
            # The constructive path needs no temporal master.
            if not (degree and fanout and set(edges) == {(hub, v, 0) for v in nodes if v != hub}):
                search = solve_benders_min_ii
    elif "A" in directions:
        search = solve_benders_min_ii

    if start > max_ii:
        result = dict(status=SEARCH_LIMIT_REACHED, minimum_ii=None, mapping=None,
                      certified_lb=start)
        backend = "certified_prefix"
    elif search is solve_benders_min_ii:
        result = search(nodes, edges, links, register_count, min_ii=start, max_ii=max_ii,
                        wall_timeout=benders_wall_timeout, ra_timeout=ra_timeout_seconds)
        backend = "benders"
    else:
        result = search(nodes, edges, links, register_count, min_ii=start, max_ii=max_ii,
                        ra_timeout_seconds=ra_timeout_seconds)
        backend = "fanout" if "B" in directions else "O6"
    return {**result, "direction_d": dict(directions=directions, backend=backend,
                                          dispatch_min_ii=start, **trace)}
