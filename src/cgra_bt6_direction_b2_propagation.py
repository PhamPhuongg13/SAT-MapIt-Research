"""First-overwrite-aware domain propagation for arbitrary DFGs.

B2 is a necessary-condition filter. It only removes placements when every
first-overwrite phase fails an exact consumer-to-placement matching.
"""

from collections import defaultdict

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_domain_stage6 import tight_offset_time_domains
from src.cgra_min_ii_verified import _check_int, _checked_connections, _checked_graph
from src.cgra_verified import inverse_fold


def _matching(adjacency):
    """Return whether a bipartite graph has a matching covering its left side."""
    if any(not choices for choices in adjacency.values()):
        return False
    # Cheap necessary check before augmenting paths.
    forced = [next(iter(choices)) for choices in adjacency.values() if len(choices) == 1]
    if len(set(forced)) != len(forced) or len(set().union(*adjacency.values())) < len(adjacency):
        return False
    owner = {}

    def augment(consumer, seen):
        for placement in adjacency[consumer]:
            if placement in seen:
                continue
            seen.add(placement)
            if placement not in owner or augment(owner[placement], seen):
                owner[placement] = consumer
                return True
        return False

    return all(augment(consumer, set()) for consumer in adjacency)


def _supported(producer, node, domains, edges, links, ii):
    p, t = producer
    outgoing = defaultdict(set)
    for u, v, distance in edges:
        if u != v:
            outgoing[u].add(v)
    consumers = outgoing[node]
    if not consumers:
        return True
    deps = defaultdict(list)
    for u, v, distance in edges:
        if u == node and v != node:
            deps[v].append(distance)

    for overwrite in range(1, ii + 1):
        adjacency = {}
        for consumer in consumers:
            choices = set()
            for q, time in domains[consumer]:
                deltas = [time + d * ii - t for d in deps[consumer]]
                if not deltas or any(not 1 <= delta <= ii for delta in deltas):
                    continue
                if q != p:
                    if q not in links.get(p, ()) or any(delta > overwrite for delta in deltas):
                        continue
                else:
                    allowed = range(overwrite, ii) if overwrite < ii else ()
                    if any(delta not in allowed for delta in deltas):
                        continue
                slot = (q, time % ii)
                if slot != (p, t % ii):
                    choices.add(slot)
            adjacency[consumer] = choices
        if _matching(adjacency):
            return True
    return False


def b2_propagate_domains(nodes, edges, links, ii, register_count=None, *,
                         domains=None, pass_cap=32, matching_budget=None,
                         bound_only=False):
    """Tighten ``(PE, absolute-time)`` domains to a B2 fixed point.

    ``matching_budget`` is accepted for caller compatibility. Matching is
    deterministic and never truncated; a pass cap only limits further rounds.
    """
    _check_int(ii, 1, "ii")
    _check_int(pass_cap, 1, "pass_cap")
    if register_count is not None:
        _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    current = {n: set(domains[n]) for n in nodes} if domains is not None else None
    if current is None:
        time_domains, _, _ = tight_offset_time_domains(nodes, edges, ii)
        if time_domains is None:
            return {"domains": {n: set() for n in nodes}, "passes": 0,
                    "empty": True, "removed": 0}
        current = {n: {(p, t) for p in links for t in time_domains[n]} for n in nodes}
    if any(not current[n] for n in nodes):
        return {"domains": current, "passes": 0, "empty": True, "removed": 0}
    if bound_only:
        return {"domains": current, "passes": 0, "empty": False, "removed": 0}

    removed = 0
    for pass_number in range(1, pass_cap + 1):
        changed = False
        for node in nodes:
            for candidate in tuple(current[node]):
                if not _supported(candidate, node, current, edges, links, ii):
                    current[node].remove(candidate)
                    removed += 1
                    changed = True
        if any(not current[n] for n in nodes) or not changed:
            break
    return {"domains": current, "passes": pass_number, "empty": any(not current[n] for n in nodes),
            "removed": removed}


def solve_b2_min_ii(nodes, edges, links, register_count=None, *, min_ii=1, max_ii=12,
                    ra_timeout_seconds=25.0, pass_cap=32, bound_only=False,
                    variant="O6", **kwargs):
    """Run exact O6 over domains filtered by B2 at each candidate II."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    try:
        nodes, edges = _checked_graph(nodes, edges)
    except ValueError as error:
        # A zero-distance directed cycle contradicts strictly positive edge delay.
        if str(error) != "zero-distance dependencies must form a DAG":
            raise
        return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
                "certified_lb": max_ii + 1, "mapping": None,
                "runtime_feature_trace": {"zero_distance_cycle_certificate": True,
                                          "b2_pruned_iis": list(range(min_ii, max_ii + 1)),
                                          "b2_removed_literals": 0, "b2_passes": {}, "o6_calls": 0}}
    links = _checked_connections(links)
    trace = {"b2_pruned_iis": [], "b2_removed_literals": 0, "b2_passes": {}, "o6_calls": 0}
    for ii in range(min_ii, max_ii + 1):
        # Reconstruct the exact finite candidates that O6's stage-6 domain builder uses.
        from src.cgra_domain_stage6 import tight_offset_time_domains, build_sparse_placements
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            trace["b2_pruned_iis"].append(ii)
            continue
        sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
        choices = {n: {(sparse["var_info"][lit][1],
                        inverse_fold(sparse["var_info"][lit][2], sparse["var_info"][lit][3], ii, horizon))
                       for lit in sparse["placements"][n]} for n in nodes}
        prop = b2_propagate_domains(nodes, edges, links, ii, register_count,
                                    domains=choices, pass_cap=pass_cap, bound_only=bound_only)
        trace["b2_passes"][ii] = prop["passes"]
        trace["b2_removed_literals"] += prop["removed"]
        if prop["empty"]:
            trace["b2_pruned_iis"].append(ii)
            continue
        allowed = prop["domains"]

        def filter_placements(placements, var_info):
            return {lit: info for lit, info in var_info.items()
                    if (info[1], inverse_fold(info[2], info[3], ii, horizon)) in allowed[info[0]]}

        trace["o6_calls"] += 1
        result = solve_compact_min_ii(nodes, edges, links, register_count,
                                      min_ii=ii, max_ii=ii, variant=variant,
                                      hall_filter=filter_placements, **kwargs)
        if result.get("minimum_ii") == ii:
            result["runtime_feature_trace"].update(trace)
            result["runtime_feature_trace"]["b2_removed_literals"] = trace["b2_removed_literals"]
            return result
        if result.get("unresolved_ii") == ii or result.get("status") not in ("SEARCH_LIMIT_REACHED", "PROVEN_INFEASIBLE"):
            result["runtime_feature_trace"].update(trace)
            return result
    return {"status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
            "certified_lb": max_ii + 1, "mapping": None, "runtime_feature_trace": trace}
