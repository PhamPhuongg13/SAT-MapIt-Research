"""Certified C2 lower-II pruning for arbitrary unit-latency DFGs."""

from functools import lru_cache
from time import perf_counter

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED, _check_int, _checked_connections, _checked_graph,
    compute_res_ii,
)
from src.minimum_ii_domain import recurrence_bound_scc


def _certificate(kind, ii, **evidence):
    return {"kind": kind, "ii": ii, "bound": ii + 1, **evidence}


def _difference_constraints(nodes, edges, ii):
    """Return a negative-cycle witness or feasible potentials and exact bounds."""
    arcs = [(u, v, (1 - d) * ii) for u, v, d in edges]
    arcs += [(v, u, d * ii - 1) for u, v, d in edges]
    potential = dict.fromkeys(nodes, 0)
    predecessor = {}
    for _ in nodes:
        updated = None
        for u, v, weight in arcs:
            if potential[u] + weight < potential[v]:
                potential[v] = potential[u] + weight
                predecessor[v] = (u, v, weight)
                updated = v
        if updated is None:
            break
    else:
        if nodes:
            for _ in nodes:
                updated = predecessor[updated][0]
            cycle = [predecessor[updated]]
            while cycle[-1][0] != updated:
                cycle.append(predecessor[cycle[-1][0]])
            cycle.reverse()
            return _certificate("difference_constraints", ii, cycle=cycle,
                                total_weight=sum(w for _, _, w in cycle)), None

    # Floyd-Warshall is compact and gives exact all-pairs difference bounds.
    dist = {u: {v: (0 if u == v else float("inf")) for v in nodes} for u in nodes}
    for u, v, weight in arcs:
        dist[u][v] = min(dist[u][v], weight)
    for k in nodes:
        for u in nodes:
            if dist[u][k] == float("inf"):
                continue
            for v in nodes:
                dist[u][v] = min(dist[u][v], dist[u][k] + dist[k][v])
    relative = {(u, v): (-dist[v][u], dist[u][v]) for u in nodes for v in nodes
                 if dist[u][v] != float("inf") and dist[v][u] != float("inf")}
    return None, (potential, relative)


def _maximum_matching(candidates):
    """Size of a small bipartite matching: consumers to PE/phase slots."""
    owner = {}

    def augment(node, seen):
        for slot in candidates[node]:
            if slot in seen:
                continue
            seen.add(slot)
            if slot not in owner or augment(owner[slot], seen):
                owner[slot] = node
                return True
        return False

    return sum(augment(node, set()) for node in candidates)


def _local_capacity_certificates(nodes, edges, links, ii, temporal):
    _, relative = temporal
    successors = {u: set() for u in nodes}
    for u, v, _ in edges:
        if u != v:
            successors[u].add(v)
    for root, consumers in successors.items():
        if not consumers:
            continue
        candidates_by_root_phase = []
        best = 0
        best_witness = None
        for root_pe in links:
            accessible = {root_pe, *links[root_pe]}
            for root_phase in range(ii):
                candidates = {}
                for v in consumers:
                    lo, hi = relative[root, v]
                    # Intersect tight time differences with each direct edge's
                    # exact 1..II window before projecting onto modulo phases.
                    deltas = set()
                    for u, w, distance in edges:
                        if u == root and w == v:
                            deltas.update(range(max(lo, 1 - distance * ii),
                                                min(hi, (1 - distance) * ii) + 1))
                    residues = {(root_phase + delta) % ii for delta in deltas}
                    candidates[v] = {(pe, phase) for pe in accessible for phase in residues
                                     if (pe, phase) != (root_pe, root_phase)}
                capacity = _maximum_matching(candidates)
                if best_witness is None or capacity > best:
                    best = capacity
                    best_witness = (root_pe, root_phase, candidates)
                if capacity == len(consumers):
                    break
            if best == len(consumers):
                break
        if best < len(consumers):
            pe, phase, candidates = best_witness
            yield _certificate(
                "first_overwrite_local_capacity", ii, root=root,
                consumers=sorted(consumers, key=str), root_pe=pe,
                root_phase=phase, candidate_slots={
                    v: sorted(slots) for v, slots in candidates.items()
                }, capacity=best,
            )


def _topology_certificate(nodes, links, ii):
    if len(nodes) > len(links) * ii:
        return _certificate("resource_slots", ii, nodes=len(nodes),
                            pe_count=len(links), capacity=len(links) * ii)
    return None


@lru_cache(maxsize=512)
def _cached_ii_certificates(nodes, edges, links_items, ii):
    links = {p: set(ns) for p, ns in links_items}
    top = _topology_certificate(nodes, links, ii)
    if top:
        return (top,)
    temporal, constraints = _difference_constraints(nodes, edges, ii)
    if temporal:
        return (temporal,)
    return tuple(_local_capacity_certificates(nodes, edges, links, ii, constraints))


def certified_c2_lower_ii_bound(nodes, edges, links, register_count=None, *, max_ii=None):
    """Return the first II outside certified topology/time/local-capacity failures.

    Register pressure is intentionally omitted: the accepted M_abstract lifetime
    constraints do not imply a cheaper complete prefix test than O6's allocator.
    """
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    if register_count is not None:
        _check_int(register_count, 0, "register_count")
    max_ii = max_ii if max_ii is not None else max(1, len(nodes))
    _check_int(max_ii, 1, "max_ii")
    res = compute_res_ii(len(nodes), len(links))
    rec, _ = recurrence_bound_scc(nodes, edges)
    ii = max(1, res, rec)
    while ii <= max_ii and _cached_ii_certificates(
        nodes, edges, tuple((p, tuple(sorted(ns))) for p, ns in sorted(links.items())), ii
    ):
        ii += 1
    return ii


def solve_c2_o6_min_ii(nodes, edges, links, register_count=None, *, min_ii=1,
                       max_ii=12, **kwargs):
    """Skip the certified infeasible prefix, then run the exact O6 search."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    start = perf_counter()
    bound = certified_c2_lower_ii_bound(nodes, edges, links, register_count, max_ii=max_ii)
    bounds_time = perf_counter() - start
    lower = max(min_ii, bound)
    if lower > max_ii:
        result = {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None,
                  "certified_lb": lower, "mapping": None,
                  "runtime_feature_trace": {}}
    else:
        result = solve_compact_min_ii(nodes, edges, links, register_count,
                                      min_ii=lower, max_ii=max_ii, **kwargs)
    return {**result, "direction_c2": {"lower_bound": bound},
            "bounds_time_seconds": bounds_time,
            "certified_skipped_iis": list(range(min_ii, min(lower, max_ii + 1)))}
