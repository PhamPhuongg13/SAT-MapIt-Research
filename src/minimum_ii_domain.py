"""Stage 4 recurrence traversal and bounded time domains."""

from collections import deque

from src.cgra_c3_stage6 import encode_c3_relation
from src.cgra_verified import build_L, encode_C1, encode_C2
from src.cgra_propagation_stage6 import prune_placements


# 1. Directed SCCs via two iterative DFS passes.
def _strong_components(nodes, outgoing, incoming):
    finished = []
    seen = set()
    for root in nodes:
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(outgoing[root]))]
        while stack:
            node, neighbors = stack[-1]
            edge = next(neighbors, None)
            if edge is None:
                finished.append(node)
                stack.pop()
                continue
            destination, _ = edge
            if destination not in seen:
                seen.add(destination)
                stack.append((destination, iter(outgoing[destination])))

    seen.clear()
    for root in reversed(finished):
        if root in seen:
            continue
        component = [root]
        seen.add(root)
        stack = [root]
        while stack:
            for source in incoming[stack.pop()]:
                if source not in seen:
                    seen.add(source)
                    component.append(source)
                    stack.append(source)
        yield component


# 2. Enumerate simple cycles only inside SCCs.
def recurrence_cycles(nodes, edges, latency):
    index = {node: i for i, node in enumerate(nodes)}
    outgoing = {node: [] for node in nodes}
    incoming = {node: [] for node in nodes}
    for source, destination, distance in edges:
        outgoing[source].append((destination, distance))
        incoming[destination].append(source)

    for component in _strong_components(nodes, outgoing, incoming):
        members = set(component)
        internal = {
            node: [(v, d) for v, d in outgoing[node] if v in members]
            for node in component
        }
        for root in component:
            if not internal[root]:
                continue
            on_path = {root}
            stack = [(root, iter(internal[root]), latency[root], 0)]
            while stack:
                node, neighbors, total_latency, total_distance = stack[-1]
                edge = next(neighbors, None)
                if edge is None:
                    on_path.remove(node)
                    stack.pop()
                    continue
                destination, distance = edge
                if destination == root:
                    yield total_latency, total_distance + distance
                elif destination not in on_path and index[destination] > index[root]:
                    on_path.add(destination)
                    stack.append((destination, iter(internal[destination]),
                                  total_latency + latency[destination], total_distance + distance))


def recurrence_bound_relaxation(nodes, edges):
    """Exact rounded recurrence bound for a checked unit-latency graph.

    Distances are nonnegative and the zero-distance subgraph is acyclic.
    The caller must enforce those conditions.
    """
    node_count = len(nodes)

    def has_positive_cycle(ii):
        weights = [(u, v, 1 - ii * distance) for u, v, distance in edges]
        offsets = dict.fromkeys(nodes, 0)
        for _ in nodes:
            updated = False
            for source, destination, weight in weights:
                required = offsets[source] + weight
                if required > offsets[destination]:
                    offsets[destination] = required
                    updated = True
            if not updated:
                return False
        return node_count > 0

    low, high = 0, node_count
    while low < high:
        mid = (low + high) // 2
        if has_positive_cycle(mid):
            low = mid + 1
        else:
            high = mid
    return low


# 3. Bound absolute candidate times without scanning gaps between offsets.
def offset_time_domains(nodes, edges, II):
    adjacency = {node: [] for node in nodes}
    for source, destination, distance in edges:
        shift = (1 - distance) * II
        adjacency[source].append((destination, shift, 1 - II, 0))
        adjacency[destination].append((source, -shift, 0, II - 1))

    domains = {}
    bounds = {}
    for root in nodes:
        if root in bounds:
            continue
        bounds[root] = (0, 0, II - 1)
        component = [root]
        queue = deque([root])
        while queue:
            node = queue.popleft()
            offset, low, high = bounds[node]
            for neighbor, shift, low_step, high_step in adjacency[node]:
                if neighbor in bounds:
                    continue
                bounds[neighbor] = (offset + shift, low + low_step, high + high_step)
                component.append(neighbor)
                queue.append(neighbor)
        earliest = min(offset + low for offset, low, _ in (bounds[n] for n in component))
        translation = -(earliest // II) * II
        for node in component:
            offset, low, high = bounds[node]
            base = offset + translation
            domains[node] = (base + low, base + high + 1)
    horizon = max((stop for _, stop in domains.values()), default=0)
    return domains, horizon


# 4. Reuse the Stage 2 constraints on either finite domain.
DOMAIN_POLICIES = ("v1", "legacy", "offset", "adaptive")


def select_time_domain(nodes, edges, II, placement_count, legacy_horizon, legacy_limit, policy):
    """Return the chosen domain name and, for offset, its compact intervals."""
    if policy not in DOMAIN_POLICIES:
        raise ValueError("unknown domain_policy")
    if policy == "legacy" or (
        policy == "v1" and legacy_horizon * placement_count <= legacy_limit
    ):
        return "legacy", None, legacy_horizon
    domains, horizon = offset_time_domains(nodes, edges, II)
    if policy == "adaptive" and sum(hi - lo for lo, hi in domains.values()) >= (
        len(nodes) * legacy_horizon
    ):
        return "legacy", None, legacy_horizon
    return "offset", domains, horizon


def build_offset_problem(nodes, edges, connections, II, domains, horizon, *, c3_encoding="v1",
                         propagation="none"):
    """Construct CNF for per-node half-open intervals."""
    var_info = {}
    for node in nodes:
        start, stop = domains[node]
        for pe in connections:
            for time in range(start, stop):
                var_info[len(var_info) + 1] = (
                    node, pe, (time - horizon) % II, (horizon - 1 - time) // II,
                )

    next_var = max(var_info, default=0) + 1
    placements = build_L(var_info, nodes)
    if propagation != "none":
        var_info, pruning_counts = prune_placements(
            placements, var_info, edges, connections, II, propagation,
        )
        placements = build_L(var_info, nodes)
    clauses, next_var = encode_C1(placements, next_var)
    clauses += encode_C2(placements, var_info, II, nodes)
    dependency_clauses, next_var = encode_c3_relation(
        placements, var_info, edges, connections, II, next_var, mode=c3_encoding,
    )
    clauses += dependency_clauses
    problem = {
        "clauses": clauses,
        "L": placements,
        "var_info": var_info,
        "horizon": horizon,
        "next_var": next_var,
        "c3_clauses": len(dependency_clauses),
    }
    if propagation != "none":
        problem["pruning_counts"] = pruning_counts
    return problem


def recurrence_bound_scc(nodes, edges):
    """Return the exact unit-latency bound and a cycle ruling out bound - 1."""
    outgoing = {node: [] for node in nodes}
    incoming = {node: [] for node in nodes}
    for source, destination, distance in edges:
        outgoing[source].append((destination, distance))
        incoming[destination].append(source)
    best = 0
    witness = ()
    for component in _strong_components(nodes, outgoing, incoming):
        members = set(component)
        internal = [(u, v, d) for u in component for v, d in outgoing[u] if v in members]
        if not internal or len(component) <= best:
            continue

        low, high = best, len(component)
        while low < high:
            ii = (low + high) // 2
            if _positive_cycle(component, internal, ii):
                low = ii + 1
            else:
                high = ii
        if low > best:
            best = low
            witness = _positive_cycle(component, internal, best - 1)
            if not witness:
                raise AssertionError("recurrence lower bound lacks a positive cycle")
    return best, witness


def _positive_cycle(nodes, edges, ii):
    offsets = dict.fromkeys(nodes, 0)
    predecessor = {}
    for _ in nodes:
        updated = None
        for source, destination, distance in edges:
            required = offsets[source] + 1 - ii * distance
            if required > offsets[destination]:
                offsets[destination] = required
                predecessor[destination] = (source, destination, distance)
                updated = destination
        if updated is None:
            return ()
    # N predecessor steps land on a cycle downstream of the final relaxation.
    node = updated
    for _ in nodes:
        node = predecessor[node][0]
    anchor = node
    cycle = []
    while True:
        edge = predecessor[node]
        cycle.append(edge)
        node = edge[0]
        if node == anchor:
            break
    if sum(1 - ii * distance for _, _, distance in cycle) <= 0:
        raise AssertionError("expected a strictly positive recurrence certificate")
    return tuple(reversed(cycle))
