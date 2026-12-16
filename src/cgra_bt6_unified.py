"""Small WP06 dispatcher composing the already validated BT6 directions."""

from src.cgra_bt6_direction_a2_core import solve_a2_min_ii
from src.cgra_bt6_direction_b2_propagation import solve_b2_min_ii
from src.cgra_bt6_direction_c2_bounds import (
    certified_c2_lower_ii_bound, solve_c2_o6_min_ii,
)
from src.cgra_compact_o456 import solve_compact_min_ii
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import register_allocation


MODES = (
    "o6_a2", "o6_b2", "o6_c2", "o6_b_b2", "o6_b2_c2",
    "o6_a2_b", "o6_bound_only",
)
FACTORIAL_MODES = tuple(f"o6_factorial_{index:04b}" for index in range(16))


def _b_bound_and_star(nodes, edges, links, register_count, start, max_ii, ra_timeout,
                      construct_star=True):
    outgoing = {pe: sorted(neighbors - {pe}) for pe, neighbors in links.items()}
    degree = max((len(neighbors) for neighbors in outgoing.values()), default=0)
    sinks = {node: set() for node in nodes}
    for u, v, _ in edges:
        if u != v:
            sinks[u].add(v)
    hub = max(nodes, key=lambda node: len(sinks[node]), default=None)
    fanout = len(sinks[hub]) if hub is not None else 0
    bound = (fanout + degree - 1) // degree if degree else fanout + 1
    ii = max(start, bound)
    trace = {"certified_fanout_bound": bound, "star_constructor_attempted": False,
             "star_constructed": False}
    if ii > max_ii or not nodes or not degree:
        return ii, None, trace
    if not construct_star or set(edges) != {(hub, v, 0) for v in nodes if v != hub}:
        return ii, None, trace
    trace["star_constructor_attempted"] = True
    pe = max(outgoing, key=lambda p: (len(outgoing[p]), -p))
    mapping = {hub: (pe, 0)}
    mapping.update({node: slot for node, slot in zip(
        (n for n in nodes if n != hub),
        ((p, t) for t in range(1, ii + 1) for p in outgoing[pe]))})
    if len(mapping) != len(nodes) or not validate_mapping(nodes, edges, links, ii, mapping)[0]:
        return ii, None, trace
    horizon = ii + 1
    folded = {node: (p, (time - horizon) % ii, (horizon - 1 - time) // ii)
              for node, (p, time) in mapping.items()}
    allocation = None
    if register_count is not None:
        allocation = register_allocation(folded, edges, ii, register_count,
                                         nodes=nodes, connections=links,
                                         timeout_seconds=ra_timeout)
        if allocation.get("proven_feasible") is not True:
            return ii, None, trace
    trace["star_constructed"] = True
    return ii, {"status": "PROVEN_FEASIBLE", "minimum_ii": ii, "certified_lb": ii,
                "mapping": mapping, "horizon": horizon, "folded_mapping": folded,
                "register_allocation": allocation}, trace


def solve_unified_min_ii(nodes, edges, links, register_count=None, *, mode,
                         min_ii=1, max_ii=30, ra_timeout_seconds=5.0,
                         wall_timeout=10.0):
    """Run the requested composition; O6/O6+B remain separate references."""
    common = dict(min_ii=min_ii, max_ii=max_ii,
                  ra_timeout_seconds=ra_timeout_seconds)
    if mode in FACTORIAL_MODES:
        bits = mode.rsplit("_", 1)[1]
        a2, b, b2, c2 = (bit == "1" for bit in bits)
        start = min_ii
        execution = []
        if c2:
            start = max(start, certified_c2_lower_ii_bound(
                nodes, edges, links, register_count, max_ii=max_ii))
            execution.append("C2_CERTIFIED_BOUND")
        if b:
            start, star, b_trace = _b_bound_and_star(
                nodes, edges, links, register_count, start, max_ii, ra_timeout_seconds)
            execution.append("B_CERTIFIED_BOUND")
            if b_trace["star_constructor_attempted"]:
                execution.append("B_STAR_CONSTRUCTOR")
            if star is not None:
                star.update(wp06_factors=dict(a2=a2, b=b, b2=b2, c2=c2),
                            actual_execution_trace=execution,
                            runtime_feature_trace=b_trace)
                return star
        if start > max_ii:
            return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                    "mapping": None, "certified_lb": start,
                    "wp06_factors": dict(a2=a2, b=b, b2=b2, c2=c2),
                    "actual_execution_trace": execution}
        if a2:
            execution.append("A2_EXACT_FALLBACK")
            result = solve_a2_min_ii(
                nodes, edges, links, register_count, min_ii=start, max_ii=max_ii,
                wall_timeout=wall_timeout, ra_timeout=ra_timeout_seconds)
        elif b2:
            execution.append("B2_PROPAGATION_AND_O6")
            result = solve_b2_min_ii(
                nodes, edges, links, register_count, min_ii=start, max_ii=max_ii,
                ra_timeout_seconds=ra_timeout_seconds)
        else:
            execution.append("O6_EXACT_FALLBACK")
            result = solve_compact_min_ii(nodes, edges, links, register_count,
                                          min_ii=start, max_ii=max_ii,
                                          ra_timeout_seconds=ra_timeout_seconds)
        result.update(wp06_factors=dict(a2=a2, b=b, b2=b2, c2=c2),
                      actual_execution_trace=execution)
        return result
    if mode not in MODES:
        raise ValueError(f"unknown WP06 mode: {mode!r}")

    execution = []
    if mode == "o6_a2":
        execution.append("A2_EXACT")
        result = solve_a2_min_ii(nodes, edges, links, register_count,
                                 min_ii=min_ii, max_ii=max_ii,
                                 wall_timeout=wall_timeout,
                                 ra_timeout=ra_timeout_seconds)
    elif mode == "o6_b2":
        execution.append("B2_PROPAGATION_AND_O6")
        result = solve_b2_min_ii(nodes, edges, links, register_count, **common)
    elif mode == "o6_c2":
        execution.append("C2_CERTIFIED_BOUND_AND_O6")
        result = solve_c2_o6_min_ii(nodes, edges, links, register_count, **common)
    elif mode == "o6_b_b2":
        start, star, b_trace = _b_bound_and_star(
            nodes, edges, links, register_count, min_ii, max_ii, ra_timeout_seconds)
        execution.append("B_CERTIFIED_BOUND")
        if b_trace["star_constructor_attempted"]:
            execution.append("B_STAR_CONSTRUCTOR")
        if star is not None:
            result = star
        elif start > max_ii:
            result = {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                      "certified_lb": start, "mapping": None}
        else:
            execution.append("B2_PROPAGATION_AND_O6")
            result = solve_b2_min_ii(nodes, edges, links, register_count,
                                     min_ii=start, max_ii=max_ii,
                                     ra_timeout_seconds=ra_timeout_seconds)
        result["runtime_feature_trace"] = {**result.get("runtime_feature_trace", {}),
                                           **b_trace, "b2_composed": "B2_PROPAGATION_AND_O6" in execution}
    elif mode == "o6_b2_c2":
        execution.append("C2_CERTIFIED_BOUND")
        bound = certified_c2_lower_ii_bound(nodes, edges, links, register_count,
                                            max_ii=max_ii)
        start = max(min_ii, bound)
        if start > max_ii:
            result = {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                      "certified_lb": start, "mapping": None}
        else:
            execution.append("B2_PROPAGATION_AND_O6")
            result = solve_b2_min_ii(nodes, edges, links, register_count,
                                     min_ii=start, max_ii=max_ii,
                                     ra_timeout_seconds=ra_timeout_seconds)
        result["direction_c2"] = {"lower_bound": bound}
    elif mode == "o6_a2_b":
        execution.extend(("A2_EXACT", "B_FANOUT_CAPACITY_PRUNE"))
        # A2 already applies B's necessary fanout capacity prune in its master.
        result = solve_a2_min_ii(nodes, edges, links, register_count,
                                 min_ii=min_ii, max_ii=max_ii,
                                 wall_timeout=wall_timeout,
                                 ra_timeout=ra_timeout_seconds)
        result["direction_b"] = {"integrated_fanout_capacity": True}
    else:  # B's certified fanout bound, then unpruned exact O6.
        start, _, b_trace = _b_bound_and_star(
            nodes, edges, links, register_count, min_ii, max_ii, ra_timeout_seconds,
            construct_star=False)
        if start > max_ii:
            result = {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                      "certified_lb": start, "mapping": None}
        else:
            result = solve_compact_min_ii(nodes, edges, links, register_count,
                                          min_ii=start, max_ii=max_ii,
                                          ra_timeout_seconds=ra_timeout_seconds)
        result["runtime_feature_trace"] = b_trace
        execution.extend(("B_CERTIFIED_BOUND", "O6_EXACT_FALLBACK"))
    result["actual_execution_trace"] = execution
    result["wp06_mode"] = mode
    return result
