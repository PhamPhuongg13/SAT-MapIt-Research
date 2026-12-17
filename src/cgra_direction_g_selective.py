"""Selective symmetry-aware exact mapper (Direction G)."""

from src.cgra_bt_direction_b_fanout import solve_fanout_aware_min_ii
from src.cgra_min_ii_verified import _checked_graph, _checked_connections
from src.cgra_symmetry_breaking import detect_structural_twin_groups, solve_o6_sb_min_ii
from src.cgra_domain_stage6 import tight_offset_time_domains


def _matching_size(candidates):
    """Maximum consumer-to-slot matching for one relaxed producer view."""
    owners = {}

    def augment(consumer, seen):
        for slot in candidates[consumer]:
            if slot in seen:
                continue
            seen.add(slot)
            if slot not in owners or augment(owners[slot], seen):
                owners[slot] = consumer
                return True
        return False

    return sum(augment(consumer, set()) for consumer in candidates)


def _producer_capacity(node, consumers, edges, links, II, domains):
    """Relaxed maximum fanout assignable for a fixed producer at this II."""
    outgoing = [(u, v, d) for u, v, d in edges if u == node and v != node]
    best = 0
    for source_time in domains[node]:
        for source_pe in links:
            for overwrite in range(1, II + 1):
                candidates = {}
                for consumer in consumers:
                    slots = set()
                    for target_time in domains[consumer]:
                        slot = (source_pe, source_time % II)
                        deltas = [target_time + d * II - source_time
                                  for u, v, d in outgoing if v == consumer]
                        if len(deltas) != sum(v == consumer for _, v, _ in outgoing):
                            continue
                        for target_pe in links:
                            if target_pe == source_pe:
                                if any(not (overwrite <= delta < II) for delta in deltas):
                                    continue
                            else:
                                if target_pe not in links[source_pe]:
                                    continue
                                if any(not (1 <= delta <= II and delta <= overwrite)
                                       for delta in deltas):
                                    continue
                            if any(not 1 <= delta <= II for delta in deltas):
                                continue
                            candidate_slot = (target_pe, target_time % II)
                            if candidate_slot != slot:
                                slots.add(candidate_slot)
                    candidates[consumer] = slots
                best = max(best, _matching_size(candidates))
                if best == len(consumers):
                    return best
    return best


def certified_fanout_lower_bound(nodes, edges, links, min_ii=1, max_ii=12):
    """Return the first II not refuted by a certified per-producer fanout test.

    The test is a relaxation of a complete mapping: for each producer it keeps
    its tight time domain, PE topology, one-slot-per-cycle occupancy among the
    producer and its distinct consumers, edge delays, and a common overwrite
    window. Other nodes are omitted, so a surviving II is not claimed feasible.
    """
    from src.cgra_min_ii_verified import _check_int
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    fans = {node: set() for node in nodes}
    for source, destination, _ in edges:
        if source != destination:
            fans[source].add(destination)
    for II in range(min_ii, max_ii + 1):
        domains, _, _ = tight_offset_time_domains(nodes, edges, II)
        if domains is None:
            continue
        impossible = False
        for node, consumers in fans.items():
            if consumers and _producer_capacity(
                node, consumers, edges, links, II, domains
            ) < len(consumers):
                impossible = True
                break
        if not impossible:
            return II
    return max_ii + 1


def _matching_size_budgeted(candidates, budget=256):
    """Return an exact match size, or None when the work budget is exhausted."""
    owners, work = {}, 0

    def augment(consumer, seen):
        nonlocal work
        for slot in candidates[consumer]:
            work += 1
            if work > budget:
                return None
            if slot in seen:
                continue
            seen.add(slot)
            if slot not in owners:
                owners[slot] = consumer
                return True
            result = augment(owners[slot], seen)
            if result is None:
                return None
            if result:
                owners[slot] = consumer
                return True
        return False

    count = 0
    for consumer in candidates:
        result = augment(consumer, set())
        if result is None:
            return None
        count += result
    return count


def _producer_capacity_v2(node, consumers, edges, links, II, domains):
    """Exact relaxed capacity with safe identical-view and budget fallbacks."""
    outgoing = [(u, v, d) for u, v, d in edges if u == node and v != node]
    best, match_cache = 0, {}
    for source_time in domains[node]:
        for source_pe in links:
            for overwrite in range(1, II + 1):
                candidates = {}
                for consumer in consumers:
                    slots = set()
                    deltas_for_consumer = [d for u, v, d in outgoing if v == consumer]
                    for target_time in domains[consumer]:
                        deltas = [target_time + d * II - source_time
                                  for d in deltas_for_consumer]
                        if not deltas:
                            continue
                        for target_pe in links:
                            if target_pe == source_pe:
                                if any(not (overwrite <= delta < II) for delta in deltas):
                                    continue
                            elif (target_pe not in links[source_pe]
                                  or any(not (1 <= delta <= II and delta <= overwrite)
                                         for delta in deltas)):
                                continue
                            if any(not 1 <= delta <= II for delta in deltas):
                                continue
                            slot = (target_pe, target_time % II)
                            if slot != (source_pe, source_time % II):
                                slots.add(slot)
                    candidates[consumer] = slots
                # Identical induced bipartite graphs have identical matching sizes;
                # this key does not assume any PE automorphism or topology symmetry.
                key = tuple((consumer, tuple(sorted(candidates[consumer])))
                            for consumer in consumers)
                if key not in match_cache:
                    size = _matching_size_budgeted(candidates)
                    match_cache[key] = (_matching_size(candidates) if size is None else size)
                best = max(best, match_cache[key])
                if best == len(consumers):
                    return best
    return best


def certified_fanout_lower_bound_v2(nodes, edges, links, min_ii=1, max_ii=12):
    """Certified fanout bound with analytical skips and exact matching fallback."""
    from src.cgra_min_ii_verified import _check_int
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    fans = {node: set() for node in nodes}
    for source, destination, _ in edges:
        if source != destination:
            fans[source].add(destination)
    max_pe_degree = max((len(neighbors - {pe}) for pe, neighbors in links.items()), default=0)
    for II in range(min_ii, max_ii + 1):
        domains, _, _ = tight_offset_time_domains(nodes, edges, II)
        if domains is None:
            continue
        impossible = False
        for node, consumers in fans.items():
            if not consumers:
                continue
            # At most II target phases on each adjacent PE and II on the source PE,
            # minus the producer's occupied slot. This is an upper bound even on
            # asymmetric topologies and tight domains.
            reachable_slots = max(
                ((len(neighbors - {pe}) + 1) * II - 1
                 for pe, neighbors in links.items()), default=0
            )
            if len(consumers) > reachable_slots:
                impossible = True
                break
            # Small fanouts cannot exceed the cheap per-PE bottleneck threshold.
            if len(consumers) <= max_pe_degree + 1:
                continue
            if _producer_capacity_v2(node, consumers, edges, links, II, domains) < len(consumers):
                impossible = True
                break
        if not impossible:
            return II
    return max_ii + 1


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
    fanout_lb = certified_fanout_lower_bound(nodes, edges, links, min_ii, max_ii)
    trace["direction_g"]["fanout_lower_bound"] = fanout_lb
    if fanout_lb > max_ii:
        return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                "mapping": None, "certified_lb": fanout_lb,
                "runtime_feature_trace": trace}

    # The B construction is exact for a verified zero-distance pure star.
    constructive_star = False
    if features["pure_star"]:
        hub = next(node for node in nodes if all((node, leaf, 0) in edges
                         for leaf in nodes if leaf != node))
        constructive_star = set(edges) == {(hub, leaf, 0) for leaf in nodes if leaf != hub}
        capacity = max((len(set(neighbors) - {pe}) for pe, neighbors in links.items()), default=0)
        constructive_star = constructive_star and capacity > 0 and len(nodes) - 1 <= capacity * max_ii
    if (features["pure_star"] and mode in ("full", "lite")
            and (mode == "full" or constructive_star)):
        candidate = solve_fanout_aware_min_ii(
            nodes, edges, links, register_count, min_ii=min_ii, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout_seconds,
        )
        if candidate.get("minimum_ii") is not None:
            candidate.setdefault("runtime_feature_trace", {}).update(trace)
            candidate["runtime_feature_trace"]["direction_g"]["primary_backend"] = "pure_star_construct"
            return candidate
        if candidate.get("runtime_feature_trace", {}).get("ra_calls", 0):
            candidate.setdefault("runtime_feature_trace", {}).update(trace)
            candidate["runtime_feature_trace"]["direction_g"]["fallback"] = "star_register_allocation_unresolved"
            return candidate
        trace["direction_g"]["fallback"] = "pure_star_result_unresolved"

    twins = detect_structural_twin_groups(nodes, edges)
    small_twins = not twins or max(map(len, twins)) <= 3
    use_stab = (False if mode in ("bound_sbtwin", "lite") else
                small_twins if enable_stab_sb is None else enable_stab_sb)
    use_b2 = mode in ("full", "selb") and features["select_b2"]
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


def solve_direction_g_lite_min_ii(nodes, edges, connections, register_count=None, **kwargs):
    """WP27 baseline entry point retained for direct v1/v2 comparisons."""
    return solve_direction_g_min_ii(nodes, edges, connections, register_count,
                                    mode="lite", **kwargs)


def solve_direction_g_lite_v2_min_ii(nodes, edges, connections, register_count=None, *,
                                      min_ii=1, max_ii=12, ra_timeout_seconds=25.0,
                                      pass_cap=32, enable_stab_sb=None, **kwargs):
    """G-Lite v2: direct star construction, then a selectively exact fanout bound."""
    try:
        nodes, edges = _checked_graph(nodes, edges)
    except ValueError as error:
        if str(error) != "zero-distance dependencies must form a DAG":
            raise
        return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                "certified_lb": max_ii + 1, "mapping": None,
                "runtime_feature_trace": {"zero_distance_cycle_certificate": True,
                                          "direction_g_v2": {"primary_backend": "structural_certificate"}}}
    links = _checked_connections(connections)
    features = structural_features(nodes, edges, links)
    trace = {"direction_g_v2": {**features, "primary_backend": None,
                                 "fallback": None}}
    if features["pure_star"]:
        candidate = solve_fanout_aware_min_ii(
            nodes, edges, links, register_count, min_ii=min_ii, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout_seconds,
        )
        if candidate.get("minimum_ii") is not None:
            candidate.setdefault("runtime_feature_trace", {}).update(trace)
            candidate["runtime_feature_trace"]["direction_g_v2"]["primary_backend"] = "pure_star_construct"
            return candidate
        if candidate.get("runtime_feature_trace", {}).get("ra_calls", 0):
            candidate.setdefault("runtime_feature_trace", {}).update(trace)
            candidate["runtime_feature_trace"]["direction_g_v2"]["fallback"] = "star_register_allocation_unresolved"
            return candidate

    fanout_lb = certified_fanout_lower_bound_v2(nodes, edges, links, min_ii, max_ii)
    trace["direction_g_v2"]["fanout_lower_bound"] = fanout_lb
    if fanout_lb > max_ii:
        return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                "mapping": None, "certified_lb": fanout_lb,
                "runtime_feature_trace": trace}
    twins = detect_structural_twin_groups(nodes, edges)
    use_stab = (not twins or max(map(len, twins)) <= 3) if enable_stab_sb is None else bool(enable_stab_sb)
    result = solve_o6_sb_min_ii(
        nodes, edges, links, register_count, min_ii=max(min_ii, fanout_lb),
        max_ii=max_ii, ra_timeout_seconds=ra_timeout_seconds,
        enable_twin_sb=True, enable_stab_sb=use_stab, enable_b2=False,
        pass_cap=pass_cap, **kwargs,
    )
    result.setdefault("runtime_feature_trace", {}).update(trace)
    result["runtime_feature_trace"]["direction_g_v2"].update({
        "primary_backend": "o6_sb_twin", "stab_enabled": use_stab,
        "twin_group_sizes": [len(group) for group in twins],
    })
    return result


def dir_g_lite(nodes, edges, links, register_count=None, **kwargs):
    """G-Lite: certified lower bounds, pure-star construction, then O6+Twin."""
    return solve_direction_g_min_ii(nodes, edges, links, register_count, mode="lite", **kwargs)


def dir_g_bound_sbtwin(nodes, edges, links, register_count=None, **kwargs):
    """Certified lower bounds followed by O6 with SB-Twin only."""
    return solve_direction_g_min_ii(nodes, edges, links, register_count,
                                    mode="bound_sbtwin", **kwargs)
