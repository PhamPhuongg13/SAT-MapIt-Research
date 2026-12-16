"""Structurally selected temporal/O6 minimum-II portfolio."""

from src.cgra_domain_stage6 import tight_offset_time_domains
from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii
from src.cgra_min_ii_verified import compute_res_ii
from src.minimum_ii_domain import recurrence_bound_scc
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE
from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED


PORTFOLIOS = ("o19_o6prog", "o6_prog", "o6")


def extract_structural_features(nodes, edges, connections, *, min_ii=1):
    """Return explainable DFG, architecture and domain-size estimates."""
    nodes, edges = tuple(nodes), tuple(edges)
    n, m = len(nodes), len(edges)
    outdegree = dict.fromkeys(nodes, 0)
    for source, _, _ in edges:
        outdegree[source] += 1
    recurrence_edges = sum(distance > 0 for _, _, distance in edges)
    start_ii = max(min_ii, compute_res_ii(n, len(connections)), recurrence_bound_scc(nodes, edges)[0])
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, start_ii)
    # Empty domains mean this lower-bound II is structurally infeasible. Keep
    # feature extraction defined so the exact search can continue at higher II.
    widths = ({node: 0 for node in nodes} if domains is None
              else {node: len(domains[node]) for node in nodes})
    placements = sum(widths.values()) * len(connections)
    # A conservative order-of-growth proxy: placement variables, pairwise AMO,
    # and per-edge placement compatibility. It is a policy estimate, not a CNF count.
    estimated_cnf_size = placements + sum(
        widths[node] * (widths[node] - 1) // 2 * len(connections) ** 2
        for node in nodes
    ) + m * max(1, placements // max(1, n))
    return {
        "node_count": n,
        "edge_count": m,
        "edge_density": m / (n * (n - 1)) if n > 1 else 0.0,
        "recurrence_density": recurrence_edges / m if m else 0.0,
        "max_fanout": max(outdegree.values(), default=0),
        "mean_fanout": m / n if n else 0.0,
        "temporal_slack": sum(max(0, width - 1) for width in widths.values()),
        "estimated_cnf_size": estimated_cnf_size,
        "estimated_placements": placements,
        "estimated_horizon": horizon,
        "start_ii": start_ii,
    }


def select_structural_portfolio(features):
    """Pick by input structure only; thresholds are deterministic screening heuristics."""
    if features["node_count"] >= 24 or features["estimated_cnf_size"] >= 1_000_000:
        return "o6"
    if (features["recurrence_density"] >= 0.20
            or features["max_fanout"] >= 6
            or features["temporal_slack"] >= 500):
        return "o19_o6prog"
    return "o6_prog"


def should_skip_temporal_prepass(features):
    """Skip only the bounded prepass when structure predicts little value."""
    return (
        features["node_count"] >= 24
        or features["max_fanout"] >= 6
        or features["edge_density"] >= 0.25
        or features["recurrence_density"] >= 0.20
        or features["temporal_slack"] >= 500
    )


def _o6(nodes, edges, connections, register_count, *, min_ii, max_ii, **kwargs):
    from src.cgra_compact_o456 import solve_compact_min_ii
    return solve_compact_min_ii(nodes, edges, connections, register_count,
                                min_ii=min_ii, max_ii=max_ii, variant="O6", **kwargs)


def solve_portfolio_min_ii(
    nodes, edges, connections, register_count=None, *, min_ii=1, max_ii=12,
    max_temporal_checks=4, temporal_timeout_seconds=None, fallback="adaptive",
    solver_name="g3", policy="conflict_budget", base_variant="O5", **kwargs,
):
    """Run bounded temporal search, then the selected complete structural portfolio.

    ``max_temporal_checks`` caps temporal assignments checked, not seconds.
    ``temporal_timeout_seconds`` independently caps elapsed temporal-search time.
    An unresolved temporal result restarts the complete [min_ii, max_ii] search.
    """
    nodes, edges = tuple(nodes), tuple(tuple(edge) for edge in edges)
    requested = fallback
    if fallback in ("adaptive", "skip_aware"):
        features = extract_structural_features(nodes, edges, connections, min_ii=min_ii)
        selected = select_structural_portfolio(features)
        skip_temporal = fallback == "skip_aware" and should_skip_temporal_prepass(features)
    elif fallback in PORTFOLIOS:
        features, selected, skip_temporal = None, fallback, False
    else:
        raise ValueError("fallback must be 'adaptive', 'skip_aware' or one of " + ", ".join(PORTFOLIOS))
    if "timeout_seconds" in kwargs and selected != "o6_prog":
        raise ValueError("timeout_seconds is supported only by the o6_prog fallback; "
                         "temporal_timeout_seconds limits only the temporal pass")

    exact = ({"status": "SKIPPED", "minimum_ii": None, "temporal_checks": 0}
             if skip_temporal else solve_exact_temporal_min_ii(
                 nodes, edges, connections, register_count, min_ii=min_ii, max_ii=max_ii,
                 max_temporal_checks=max_temporal_checks,
                 temporal_timeout_seconds=temporal_timeout_seconds,
                 ra_timeout_seconds=kwargs.get("ra_timeout_seconds", 25.0),
             ))
    if exact["status"] in (STATUS_PROVEN_FEASIBLE, SEARCH_LIMIT_REACHED):
        exact["portfolio_trace"] = {
            "phase": "exact_temporal", "fallback": False,
            "selected": selected, "structural_features": features,
            "requested_algorithm": requested,
            "selected_algorithm": selected,
            "winning_algorithm": "exact_temporal_o6_spatial",
            "fallback_path": None,
            "solver_status": exact["status"],
            "unresolved_ii": exact.get("unresolved_ii"),
            "temporal_unresolved_ii": exact.get("unresolved_ii"),
            "stop_reason": exact.get("reason") or exact["status"],
        }
        return exact

    fallback_path = []
    if selected == "o19_o6prog":
        from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
        fallback_path.append("o9_progressive_cegar")
        result = solve_progressive_min_ii(
            nodes, edges, connections, register_count, min_ii=min_ii, max_ii=max_ii,
            promotion="threshold", max_refinements=kwargs.pop("o19_max_refinements", 2),
            **kwargs,
        )
        if result.get("status") not in ("TIMEOUT", "UNKNOWN", "UNSUPPORTED"):
            result["portfolio_trace"] = {
                "phase": "o19", "selected": selected,
                "structural_features": features,
                "temporal_status": exact["status"],
                "requested_algorithm": requested,
                "selected_algorithm": selected,
                "winning_algorithm": "o9_progressive_cegar",
                "fallback_path": "exact_temporal->o9_progressive_cegar",
                "solver_status": result.get("status"),
                "unresolved_ii": exact.get("unresolved_ii"),
                "temporal_unresolved_ii": exact.get("unresolved_ii"),
                "stop_reason": result.get("reason") or result.get("failure_reason") or result.get("status"),
            }
            return result
        fallback_path.append("o6_progressive")
        result = solve_o6_progressive_min_ii(
            nodes, edges, connections, register_count, min_ii=min_ii, max_ii=max_ii,
            solver_name=solver_name, policy=policy, base_variant=base_variant, **kwargs,
        )
        actual = "o6_prog"
    elif selected == "o6_prog":
        fallback_path.append("o6_progressive")
        result = solve_o6_progressive_min_ii(
            nodes, edges, connections, register_count, min_ii=min_ii, max_ii=max_ii,
            solver_name=solver_name, policy=policy, base_variant=base_variant, **kwargs,
        )
        actual = selected
    else:
        fallback_path.append("o6_eager")
        result = _o6(nodes, edges, connections, register_count,
                     min_ii=min_ii, max_ii=max_ii, **kwargs)
        actual = selected
    result["portfolio_trace"] = {
        "phase": "fallback", "fallback": actual, "selected": selected,
        "exact_status": exact["status"],
        "temporal_prepass_skipped": skip_temporal,
        "unresolved_ii": exact.get("unresolved_ii"),
        "temporal_checks": exact.get("temporal_checks"),
        "structural_features": features,
        "requested_algorithm": requested,
        "selected_algorithm": selected,
        "winning_algorithm": fallback_path[-1],
        "fallback_path": "exact_temporal->" + "->".join(fallback_path),
        "solver_status": result.get("status"),
        "temporal_unresolved_ii": exact.get("unresolved_ii"),
        "unresolved_ii": result.get("unresolved_ii", exact.get("unresolved_ii")),
        "stop_reason": result.get("reason") or result.get("failure_reason") or result.get("status"),
    }
    return result
