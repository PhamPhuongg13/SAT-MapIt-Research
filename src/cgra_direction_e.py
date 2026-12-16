"""Direction E: certified B2 pruning with direct exact O6 handoff.

This avoids spending B3-P's constructive-search budget before O6 on graphs
where pilot evidence shows the attempt only adds latency. B2 removals are
necessary-condition pruning; every remaining II is decided by O6.
"""

from src.cgra_bt6_direction_b2_propagation import solve_b2_min_ii
from src.cgra_compact_o456 import solve_compact_min_ii


def solve_direction_e_min_ii(nodes, edges, links, register_count=None, *,
                             min_ii=1, max_ii=30, ra_timeout_seconds=5.0,
                             **kwargs):
    """Run exact O6 with B2 first-overwrite pruning, without B3-P presearch."""
    # Pilot evidence shows B3-P and B2 both delay dense O6-friendly instances.
    # Sparse hub cases retain B2's certified early-II pruning.
    direct = len(edges) >= len(nodes)
    if direct:
        result = solve_compact_min_ii(
            nodes, edges, links, register_count, min_ii=min_ii, max_ii=max_ii,
            variant="O6", ra_timeout_seconds=ra_timeout_seconds, **kwargs)
    else:
        result = solve_b2_min_ii(
            nodes, edges, links, register_count, min_ii=min_ii, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout_seconds, **kwargs)
    trace = result.setdefault("runtime_feature_trace", {})
    trace["direction_e"] = {
        "b3p_skipped": True,
        "route": "direct_o6" if direct else "b2_then_o6",
        "reason": "pilot-guided route; B2 only on sparse hub-like graphs",
        "b2_pruned_iis": list(trace.get("b2_pruned_iis", ())),
    }
    result["actual_execution_trace"] = (["O6_EXACT"] if direct
                                         else ["B2_FIRST_OVERWRITE", "O6_EXACT"])
    return result
