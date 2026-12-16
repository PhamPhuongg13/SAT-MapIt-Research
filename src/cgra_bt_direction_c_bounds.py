"""Certified lower-II pruning for the unit-latency O6 A0/A1 model."""

from heapq import heappop, heappush
from itertools import count
from time import perf_counter

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED,
    _check_int,
    _checked_connections,
    _checked_graph,
    compute_res_ii,
)
from src.minimum_ii_domain import recurrence_bound_scc


def _certificate(kind, ii, **evidence):
    return {"kind": kind, "ii": ii, "bound": ii + 1, **evidence}


def _difference_constraints(nodes, edges, ii):
    # An arc (u,v,w) represents t[v] <= t[u] + w.
    arcs = [(u, v, (1 - d) * ii) for u, v, d in edges]
    arcs += [(v, u, d * ii - 1) for u, v, d in edges]
    potential = dict.fromkeys(nodes, 0)
    predecessor = {}
    for _ in nodes:
        changed = False
        for u, v, weight in arcs:
            if potential[u] + weight < potential[v]:
                potential[v] = potential[u] + weight
                predecessor[v] = (u, v, weight)
                updated = v
                changed = True
        if not changed:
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
    forward = {u: [] for u in nodes}
    reverse = {u: [] for u in nodes}
    for u, v, w in arcs:
        reduced = w + potential[u] - potential[v]
        forward[u].append((v, reduced))
        reverse[v].append((u, reduced))
    return None, (potential, forward, reverse)


def _distances(graph, root, targets):
    serial = count()
    pending = set(targets)
    distances = {root: 0}
    queue = [(0, next(serial), root)]
    while pending and queue:
        distance, _, u = heappop(queue)
        if distance != distances[u]:
            continue
        pending.discard(u)
        for v, weight in graph[u]:
            candidate = distance + weight
            if v not in distances or candidate < distances[v]:
                distances[v] = candidate
                heappush(queue, (candidate, next(serial), v))
    return distances


def _ball_layers(graph, root):
    reached = {root}
    frontier = reached
    while frontier:
        frontier = {v for u in frontier for v in graph[u]} - reached
        reached = reached | frontier
        if frontier:
            yield reached


def _directions(nodes, edges, links):
    for direction in ("out", "in"):
        dfg = {u: set() for u in nodes}
        pes = {p: set() for p in links}
        for u, v, _ in edges:
            if u != v:
                (dfg[u] if direction == "out" else dfg[v]).add(v if direction == "out" else u)
        for p, neighbors in links.items():
            for q in neighbors - {p}:
                (pes[p] if direction == "out" else pes[q]).add(q if direction == "out" else p)
        yield direction, dfg, pes


def _spatial_checks(directions, ii, constraints):
    potential, forward, reverse = constraints
    for direction, dfg, pes in directions:
        max_neighbors = max(map(len, pes.values()))
        pe_layers = [list(_ball_layers(pes, p)) for p in pes]
        for root, neighbors in dfg.items():
            for hops, ball in enumerate(_ball_layers(dfg, root), 1):
                if len(ball) <= ii:
                    continue
                sizes = [len(layers[min(hops, len(layers)) - 1]) if layers else 1
                         for layers in pe_layers]
                capacity = ii * max(sizes)
                if len(ball) > capacity:
                    yield _certificate("pe_ball", ii, direction=direction, root=root,
                                       hops=hops, nodes=sorted(ball, key=str),
                                       pe_ball_sizes=dict(zip(pes, sizes)), capacity=capacity)
                    break

            if len(neighbors) <= max_neighbors:
                continue
            upper = _distances(forward, root, neighbors)
            backward = _distances(reverse, root, neighbors)
            residues = set()
            windows = []
            for v in sorted(neighbors, key=str):
                shift = potential[v] - potential[root]
                lo, hi = shift - backward[v], shift + upper[v]
                windows.append((v, lo, hi))
                residues.update(t % ii for t in range(lo, min(hi + 1, lo + ii)))
            capacities = {p: (len(adjacent) + 1) * len(residues) - (0 in residues)
                          for p, adjacent in pes.items()}
            capacity = max(capacities.values())
            if len(neighbors) > capacity:
                yield _certificate("local_bandwidth", ii, direction=direction, root=root,
                                   windows=windows, residues=sorted(residues),
                                   capacity_by_pe=capacities, capacity=capacity)


def certified_bounds_report(nodes, edges, links, register_count=None, *, max_ii=None):
    """Return the certified prefix and its witnesses; a surviving II may be UNSAT."""
    nodes, edges = _checked_graph(nodes, edges)
    links = _checked_connections(links)
    if register_count is not None:
        _check_int(register_count, 0, "register_count")
    if max_ii is None:
        max_ii = max(1, len(nodes))
    _check_int(max_ii, 1, "max_ii")

    res = compute_res_ii(len(nodes), len(links))
    rec, cycle = recurrence_bound_scc(nodes, edges)
    certificates = []
    if res > 1:
        certificates.append(_certificate("res_mii", res - 1, node_count=len(nodes),
                                         pe_count=len(links), covers_prefix=True))
    if rec > 1:
        certificates.append(_certificate("rec_mii", rec - 1, cycle=cycle,
                                         latency=len(cycle), distance=sum(d for _, _, d in cycle),
                                         covers_prefix=True))

    directions = list(_directions(nodes, edges, links))
    lower = max(1, res, rec)
    while lower <= max_ii:
        temporal, constraints = _difference_constraints(nodes, edges, lower)
        rejected = [temporal] if temporal else list(_spatial_checks(directions, lower, constraints))
        if not rejected:
            break
        certificates.extend(rejected)
        lower += 1
    return {"lower_bound": lower, "res_mii": res, "rec_mii": rec,
            "certificates": certificates}


def certified_lower_ii_bound(nodes, edges, links, register_count=None):
    """Return the integer bound; use certified_bounds_report for its witnesses."""
    return certified_bounds_report(nodes, edges, links, register_count)["lower_bound"]


def solve_certified_bounds_o6_min_ii(
    nodes, edges, links, register_count=None, *, min_ii=1, max_ii=12, **kwargs,
):
    """Start O6 at the first II outside the certified infeasible prefix."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    nodes, edges = tuple(nodes), tuple(map(tuple, edges))
    links = _checked_connections(links)
    start = perf_counter()
    report = certified_bounds_report(nodes, edges, links, register_count, max_ii=max_ii)
    bounds_time = perf_counter() - start
    lower = max(min_ii, report["lower_bound"])
    if lower > max_ii:
        result = {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None,
                  "certified_lb": lower, "mapping": None, "runtime_feature_trace": {}}
    else:
        result = solve_compact_min_ii(
            nodes, edges, links, register_count, min_ii=lower, max_ii=max_ii, **kwargs,
        )
    return {**result, "direction_c": report, "bounds_time_seconds": bounds_time,
            "certified_skipped_iis": list(range(min_ii, min(lower, max_ii + 1)))}
