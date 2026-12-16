"""Adaptive exact minimum-II solver composed from the verified WP06/WP07 parts."""

from time import monotonic

from src.cgra_b3p_phase_lifted import solve_b3p_fixed_ii
from src.cgra_bt6_direction_a2_core import solve_a2_min_ii
from src.cgra_bt6_direction_b2_propagation import solve_b2_min_ii
from src.cgra_bt6_direction_c2_bounds import certified_c2_lower_ii_bound
from src.cgra_bt6_unified import _b_bound_and_star
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED
from src.cgra_search_stage6 import _fold_absolute_mapping


def _fanout_and_degree(nodes, edges, links):
    sinks = {node: set() for node in nodes}
    for u, v, _ in edges:
        if u != v:
            sinks[u].add(v)
    return max(map(len, sinks.values()), default=0), max(
        (len(set(ns) - {pe}) for pe, ns in links.items()), default=0)


def solve_night_unified_min_ii(nodes, edges, links, register_count=None, *,
                               min_ii=1, max_ii=30, ra_timeout_seconds=5.0,
                               wall_timeout=30.0, per_ii_budget_seconds=0.5,
                               b3_search_budget=2_000_000, fallback="o6", use_b2=True):
    """Search from certified bounds; constructive attempts never imply UNSAT."""
    if fallback not in ("o6", "a2"):
        raise ValueError("fallback must be 'o6' or 'a2'")
    started = monotonic()
    bound = certified_c2_lower_ii_bound(nodes, edges, links, register_count, max_ii=max_ii)
    b_start, star, b_trace = _b_bound_and_star(
        nodes, edges, links, register_count, max(min_ii, bound), max_ii,
        ra_timeout_seconds)
    lower = max(min_ii, bound, b_start)
    trace = {"certified_c2_lower_ii": bound, "certified_b_lower_ii": b_start,
             "star_attempted": b_trace["star_constructor_attempted"],
             "star_constructed": b_trace["star_constructed"], "per_ii": []}
    if star is not None:
        star.update(method="B-star", actual_execution_trace=["C2_BOUND", "B_BOUND", "B_STAR"],
                    runtime_feature_trace=trace)
        return star
    if lower > max_ii:
        return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None,
                "certified_lb": lower, "mapping": None, "runtime_feature_trace": trace}
    max_fanout, max_degree = _fanout_and_degree(nodes, edges, links)
    for ii in range(lower, max_ii + 1):
        remaining = wall_timeout - (monotonic() - started)
        if remaining <= 0:
            return {"status": "UNKNOWN", "minimum_ii": None, "unresolved_ii": ii,
                    "reason": "WALL_TIMEOUT", "runtime_feature_trace": trace}
        attempt = solve_b3p_fixed_ii(
            nodes, edges, links, register_count, ii=ii,
            budget_seconds=min(per_ii_budget_seconds, remaining),
            search_budget=b3_search_budget, fallback=False)
        trace["per_ii"].append({"ii": ii, "b3_status": attempt["status"]})
        if attempt["status"] == "PROVEN_FEASIBLE":
            offset = -min((time for _, time in attempt["mapping"].values()), default=0)
            mapping = {node: (pe, time + offset) for node, (pe, time) in attempt["mapping"].items()}
            horizon = max((time for _, time in mapping.values()), default=0) + 1
            folded = _fold_absolute_mapping(mapping, ii, horizon)
            allocation = attempt.get("register_allocation")
            if register_count is not None:
                from src.register_allocator_verified import register_allocation as allocate
                allocation = allocate(folded, edges, ii, register_count,
                    nodes=nodes, connections=links, timeout_seconds=max(.001, wall_timeout - (monotonic() - started)))
            if register_count is None or allocation.get("proven_feasible") is True:
                attempt.update(mapping=mapping, register_allocation=allocation,
                               minimum_ii=ii, horizon=horizon, folded_mapping=folded,
                               certified_lb=ii, runtime_feature_trace=trace,
                               actual_execution_trace=["C2_BOUND", "B_BOUND", "B3-P"])
                return attempt
        fallbacks = []
        if fallback == "a2":
            fallbacks.append("a2")
        if use_b2 and max_fanout > max_degree:
            fallbacks.append("b2")
        if fallback != "a2":
            fallbacks.append("o6")
        for strategy in fallbacks:
            remaining = wall_timeout - (monotonic() - started)
            if remaining <= 0:
                break
            if strategy == "b2":
                result = solve_b2_min_ii(nodes, edges, links, register_count,
                    min_ii=ii, max_ii=ii, ra_timeout_seconds=min(ra_timeout_seconds, remaining))
            elif strategy == "a2":
                result = solve_a2_min_ii(nodes, edges, links, register_count,
                    min_ii=ii, max_ii=ii, wall_timeout=remaining,
                    ra_timeout=min(ra_timeout_seconds, remaining))
            else:
                result = solve_compact_min_ii(nodes, edges, links, register_count,
                    min_ii=ii, max_ii=ii, ra_timeout_seconds=min(ra_timeout_seconds, remaining))
            trace["per_ii"][-1][strategy + "_status"] = result.get("status")
            if result.get("minimum_ii") == ii:
                result["runtime_feature_trace"] = trace
                result["actual_execution_trace"] = ["C2_BOUND", "B_BOUND", "B3-P", strategy.upper()]
                return result
            if result.get("unresolved_ii") == ii or result.get("status") not in (
                    "PROVEN_INFEASIBLE", SEARCH_LIMIT_REACHED):
                result["runtime_feature_trace"] = trace
                return result
        # B3-P is incomplete; only an exact fallback may advance past this II.
        if not any(trace["per_ii"][-1].get(key + "_status") in ("PROVEN_INFEASIBLE", SEARCH_LIMIT_REACHED)
                   for key in fallbacks):
            return {"status": "UNKNOWN", "minimum_ii": None, "unresolved_ii": ii,
                    "mapping": None, "runtime_feature_trace": trace}
    return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None,
            "certified_lb": max_ii + 1, "mapping": None, "runtime_feature_trace": trace}
