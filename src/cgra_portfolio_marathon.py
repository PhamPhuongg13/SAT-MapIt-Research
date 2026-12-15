"""Budgeted exact temporal search with a complete O6-Prog fallback."""

from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE
from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED


def solve_portfolio_min_ii(
    nodes, edges, connections, register_count=None, *, min_ii=1, max_ii=12,
    max_temporal_checks=4, temporal_timeout_seconds=None, fallback="o6_prog",
    solver_name="g3", policy="conflict_budget", base_variant="O5", **kwargs,
):
    """Try a bounded temporal decomposition, then search fully with O6-Prog/O6.

    The bounded pass may prove a witness, or prove every II through max_ii
    infeasible. Any unresolved result restarts the complete search at min_ii.
    """
    if fallback not in ("o6_prog", "o6"):
        raise ValueError("fallback must be 'o6_prog' or 'o6'")
    exact = solve_exact_temporal_min_ii(
        nodes, edges, connections, register_count, min_ii=min_ii, max_ii=max_ii,
        max_temporal_checks=max_temporal_checks,
        temporal_timeout_seconds=temporal_timeout_seconds,
        ra_timeout_seconds=kwargs.get("ra_timeout_seconds", 25.0),
    )
    if exact["status"] in (STATUS_PROVEN_FEASIBLE, SEARCH_LIMIT_REACHED):
        exact["portfolio_trace"] = {"phase": "exact_temporal", "fallback": False}
        return exact

    if fallback == "o6_prog":
        result = solve_o6_progressive_min_ii(
            nodes, edges, connections, register_count, min_ii=min_ii, max_ii=max_ii,
            solver_name=solver_name, policy=policy, base_variant=base_variant, **kwargs,
        )
    else:
        from src.cgra_compact_o456 import solve_compact_min_ii
        result = solve_compact_min_ii(
            nodes, edges, connections, register_count, min_ii=min_ii, max_ii=max_ii,
            variant="O6", **kwargs,
        )
    result["portfolio_trace"] = {
        "phase": "fallback", "fallback": fallback,
        "exact_status": exact["status"],
        "unresolved_ii": exact.get("unresolved_ii"),
        "temporal_checks": exact.get("temporal_checks"),
    }
    return result
