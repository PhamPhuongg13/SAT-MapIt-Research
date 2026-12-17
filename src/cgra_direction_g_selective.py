"""Selective symmetry-aware exact mapper (Direction G)."""

from src.cgra_bt_direction_b_fanout import solve_fanout_aware_min_ii
from src.cgra_min_ii_verified import _checked_graph, _checked_connections
from src.cgra_symmetry_breaking import detect_structural_twin_groups, solve_o6_sb_min_ii


def structural_features(nodes, edges, connections):
    """Return relabeling-invariant graph/topology features used for dispatch."""
    out = {n: set() for n in nodes}
    for u, v, _ in edges:
        if u != v:
            out[u].add(v)
    degrees = sorted(map(len, out.values()), reverse=True)
    pe_degrees = sorted((len(set(v) - {p}) for p, v in connections.items()), reverse=True)
    edge_density = (sum(degrees) / (len(nodes) * max(1, len(nodes) - 1))) if len(nodes) > 1 else 0.0
    pure_star = False
    if len(nodes) > 1 and len(edges) == len(nodes) - 1:
        for hub in nodes:
            if all((hub, n, 0) in edges for n in nodes if n != hub) and all(
                u == hub and v != hub and d == 0 for u, v, d in edges
            ):
                pure_star = True
                break
    max_out = degrees[0] if degrees else 0
    max_pe = pe_degrees[0] if pe_degrees else 0
    sparse_hub_pressure = max_out >= max(8, 2 * max_pe) and edge_density <= 0.25
    return {
        "pure_star": pure_star,
        "max_out_degree": max_out,
        "max_pe_degree": max_pe,
        "edge_density": edge_density,
        "select_b2": (max_out > max_pe and edge_density <= 0.05) or sparse_hub_pressure,
    }


def solve_direction_g_min_ii(nodes, edges, connections, register_count=None, *,
                             min_ii=1, max_ii=12, ra_timeout_seconds=25.0,
                             mode="full", pass_cap=32, enable_stab_sb=None,
                             **kwargs):
    """Run exact O6 with invariant structural dispatch and trace each backend."""
    try:
        nodes, edges = _checked_graph(nodes, edges)
    except ValueError as error:
        if str(error) != "zero-distance dependencies must form a DAG":
            raise
        return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                "certified_lb": max_ii + 1, "mapping": None,
                "runtime_feature_trace": {"zero_distance_cycle_certificate": True,
                                          "direction_g": {"primary_backend": "structural_certificate"}}}
    links = _checked_connections(connections)
    features = structural_features(nodes, edges, links)
    trace = {"direction_g": {**features, "primary_backend": None, "fallback": None}}
    fanout_lb = min_ii
    if features["pure_star"]:
        pe_capacity = max((len(set(v) - {p}) for p, v in links.items()), default=0)
        fanout_lb = max(min_ii, (len(nodes) + pe_capacity - 2) // pe_capacity) if pe_capacity else max(min_ii, len(nodes))
        trace["direction_g"]["fanout_lower_bound"] = fanout_lb
        if fanout_lb > max_ii and mode != "full":
            return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                    "mapping": None, "certified_lb": fanout_lb,
                    "runtime_feature_trace": trace}

    # The B construction is exact for a verified zero-distance pure star.
    if features["pure_star"] and mode == "full":
        candidate = solve_fanout_aware_min_ii(
            nodes, edges, links, register_count, min_ii=min_ii, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout_seconds,
        )
        if candidate.get("minimum_ii") is not None:
            candidate.setdefault("runtime_feature_trace", {}).update(trace)
            candidate["runtime_feature_trace"]["direction_g"]["primary_backend"] = "pure_star_construct"
            return candidate
        trace["direction_g"]["fallback"] = "pure_star_result_unresolved"
        if fanout_lb > max_ii:
            candidate.setdefault("runtime_feature_trace", {}).update(trace)
            candidate["runtime_feature_trace"]["direction_g"]["primary_backend"] = "certified_fanout_bound"
            return candidate

    twins = detect_structural_twin_groups(nodes, edges)
    small_twins = not twins or max(map(len, twins)) <= 3
    use_stab = small_twins if enable_stab_sb is None else enable_stab_sb
    use_b2 = mode in ("full", "selb") and features["select_b2"]
    if mode == "bbound":
        use_b2 = False
    result = solve_o6_sb_min_ii(
        nodes, edges, links, register_count, min_ii=max(min_ii, fanout_lb), max_ii=max_ii,
        ra_timeout_seconds=ra_timeout_seconds, enable_twin_sb=True,
        enable_stab_sb=use_stab, enable_b2=use_b2, pass_cap=pass_cap, **kwargs,
    )
    result.setdefault("runtime_feature_trace", {}).update(trace)
    result["runtime_feature_trace"]["direction_g"].update({
        "primary_backend": "o6_sb_twin", "b2_enabled": use_b2,
        "stab_enabled": use_stab, "twin_group_sizes": [len(g) for g in twins],
    })
    return result
