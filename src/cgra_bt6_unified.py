"""Small WP06 dispatcher composing the already validated BT6 directions."""

from src.cgra_bt_direction_b_fanout import solve_fanout_aware_min_ii
from src.cgra_bt6_direction_a2_core import solve_a2_min_ii
from src.cgra_bt6_direction_b2_propagation import solve_b2_min_ii
from src.cgra_bt6_direction_c2_bounds import (
    certified_c2_lower_ii_bound, solve_c2_o6_min_ii,
)
from src.cgra_compact_o456 import solve_compact_min_ii


MODES = (
    "o6_a2", "o6_b2", "o6_c2", "o6_b_b2", "o6_b2_c2",
    "o6_a2_b", "o6_bound_only",
)
FACTORIAL_MODES = tuple(f"o6_factorial_{index:04b}" for index in range(16))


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
        if c2:
            start = max(start, certified_c2_lower_ii_bound(
                nodes, edges, links, register_count, max_ii=max_ii))
        if b:
            star = solve_fanout_aware_min_ii(
                nodes, edges, links, register_count,
                min_ii=start, max_ii=max_ii,
                ra_timeout_seconds=ra_timeout_seconds)
            if star.get("runtime_feature_trace", {}).get("star_constructed"):
                star["wp06_factors"] = dict(a2=a2, b=b, b2=b2, c2=c2)
                return star
            start = max(start, star.get("certified_lb", start))
        if start > max_ii:
            return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                    "mapping": None, "certified_lb": start,
                    "wp06_factors": dict(a2=a2, b=b, b2=b2, c2=c2)}
        if a2:
            result = solve_a2_min_ii(
                nodes, edges, links, register_count, min_ii=start, max_ii=max_ii,
                wall_timeout=wall_timeout, ra_timeout=ra_timeout_seconds)
        elif b2:
            result = solve_b2_min_ii(
                nodes, edges, links, register_count, min_ii=start, max_ii=max_ii,
                ra_timeout_seconds=ra_timeout_seconds)
        else:
            result = solve_compact_min_ii(nodes, edges, links, register_count,
                                          min_ii=start, max_ii=max_ii,
                                          ra_timeout_seconds=ra_timeout_seconds)
        result["wp06_factors"] = dict(a2=a2, b=b, b2=b2, c2=c2)
        return result
    if mode not in MODES:
        raise ValueError(f"unknown WP06 mode: {mode!r}")

    if mode == "o6_a2":
        result = solve_a2_min_ii(nodes, edges, links, register_count,
                                 min_ii=min_ii, max_ii=max_ii,
                                 wall_timeout=wall_timeout,
                                 ra_timeout=ra_timeout_seconds)
    elif mode == "o6_b2":
        result = solve_b2_min_ii(nodes, edges, links, register_count, **common)
    elif mode == "o6_c2":
        result = solve_c2_o6_min_ii(nodes, edges, links, register_count, **common)
    elif mode == "o6_b_b2":
        # B supplies its certified fanout start and exact star constructor;
        # B2 filters every non-star before O6.
        star = solve_fanout_aware_min_ii(nodes, edges, links, register_count,
                                         **common)
        if (star.get("runtime_feature_trace", {}).get("star_constructed")
                or star.get("certified_lb", min_ii) > max_ii):
            result = star
        else:
            start = max(min_ii, star.get("certified_lb", min_ii))
            result = solve_b2_min_ii(nodes, edges, links, register_count,
                                     min_ii=start, max_ii=max_ii,
                                     ra_timeout_seconds=ra_timeout_seconds)
            result.setdefault("runtime_feature_trace", {}).update(
                fanout_bound_applied=True, b2_composed=True)
    elif mode == "o6_b2_c2":
        bound = certified_c2_lower_ii_bound(nodes, edges, links, register_count,
                                            max_ii=max_ii)
        result = solve_b2_min_ii(nodes, edges, links, register_count,
                                 min_ii=max(min_ii, bound), max_ii=max_ii,
                                 ra_timeout_seconds=ra_timeout_seconds)
        result["direction_c2"] = {"lower_bound": bound}
    elif mode == "o6_a2_b":
        # A2 already applies B's necessary fanout capacity prune in its master.
        result = solve_a2_min_ii(nodes, edges, links, register_count,
                                 min_ii=min_ii, max_ii=max_ii,
                                 wall_timeout=wall_timeout,
                                 ra_timeout=ra_timeout_seconds)
        result["direction_b"] = {"integrated_fanout_capacity": True}
    else:  # o6_bound_only: B2's no-pruning control over the O6 candidate domains.
        result = solve_b2_min_ii(nodes, edges, links, register_count,
                                 bound_only=True, **common)
    result["wp06_mode"] = mode
    return result
