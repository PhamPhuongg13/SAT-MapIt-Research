"""Independent exhaustive oracle for tiny modulo schedules and M_abstract RA.

It does not import any mapper, SAT encoding, or register allocator. A bounded
search that exhausts its assignment budget returns ``BOUNDED_UNRESOLVED``.
"""

from itertools import combinations


BOUNDED_UNRESOLVED = "BOUNDED_UNRESOLVED"
DEFAULT_SEARCH_BUDGET = 1_000_000


def _colorable(graph, count):
    order = sorted(graph, key=lambda n: len(graph[n]), reverse=True)
    colors = {}

    def visit(index):
        if index == len(order):
            return True
        node = order[index]
        used = {colors[other] for other in graph[node] if other in colors}
        for color in range(count):
            if color not in used:
                colors[node] = color
                if visit(index + 1):
                    return True
                del colors[node]
        return False

    return visit(0)


def _register_feasible(edges, ii, mapping, register_count):
    """Check the oracle's M_abstract lifetime interference graph."""
    occupied = {(pe, time % ii) for pe, time in mapping.values()}
    intervals = {}
    for source, destination, distance in edges:
        pe, start = mapping[source]
        dest_pe, dest_time = mapping[destination]
        delay = dest_time + distance * ii - start
        if pe == dest_pe and delay >= 2 and any(
            (pe, (start + step) % ii) in occupied for step in range(1, delay)
        ):
            intervals[source] = max(intervals.get(source, start % ii), start % ii + delay)
    by_pe = {}
    for producer, end in intervals.items():
        by_pe.setdefault(mapping[producer][0], {})[producer] = (mapping[producer][1] % ii, end)
    for ranges in by_pe.values():
        graph = {node: set() for node in ranges}
        for left, right in combinations(ranges, 2):
            a, b = ranges[left]
            c, d = ranges[right]
            if any(a < d + shift and c + shift < b for shift in (-ii, 0, ii)):
                graph[left].add(right)
                graph[right].add(left)
        if not _colorable(graph, register_count):
            return False
    return True


def _time_domains(nodes, edges, ii):
    """Bound each node's offset from a component root by simple paths.

    For every edge u->v with iteration distance d, legal schedules require
    1-d*II <= t_v-t_u <= (1-d)*II. Summing these bounds along simple paths
    bounds all relative times. A component root can be shifted into [0, II)
    because a whole-component II shift preserves phases and every constraint.
    """
    adjacency = {node: [] for node in nodes}
    for u, v, distance in edges:
        lo, hi = 1 - distance * ii, (1 - distance) * ii
        adjacency[u].append((v, lo, hi))
        adjacency[v].append((u, -hi, -lo))

    remaining, domains = set(nodes), {}
    node_order = {node: i for i, node in enumerate(nodes)}
    while remaining:
        root = min(remaining, key=node_order.__getitem__)
        component, stack = {root}, [root]
        while stack:
            u = stack.pop()
            for v, _, _ in adjacency[u]:
                if v not in component:
                    component.add(v)
                    stack.append(v)
        remaining -= component
        bounds = {node: [0, 0] for node in component}
        seen = {root}

        def walk(u, lo, hi):
            for v, edge_lo, edge_hi in adjacency[u]:
                if v in component and v not in seen:
                    next_lo, next_hi = lo + edge_lo, hi + edge_hi
                    bounds[v][0] = min(bounds[v][0], next_lo)
                    bounds[v][1] = max(bounds[v][1], next_hi)
                    seen.add(v)
                    walk(v, next_lo, next_hi)
                    seen.remove(v)

        walk(root, 0, 0)
        domains[root] = range(ii)
        for node in component - {root}:
            domains[node] = range(bounds[node][0], bounds[node][1] + 1)
    return domains


def _search(nodes, edges, connections, ii, accept, search_budget):
    nodes, edges = tuple(nodes), tuple(edges)
    if len(set(nodes)) != len(nodes) or any(
        u not in nodes or v not in nodes or type(d) is not int or d < 0
        for u, v, d in edges
    ):
        raise ValueError("expected unique nodes and non-negative edges with known endpoints")
    if not nodes:
        return {}
    pes = tuple(sorted(connections))
    if len(nodes) > len(pes) * ii:
        return None
    domains, mapping, used = _time_domains(nodes, edges, ii), {}, set()
    explored = 0

    def valid_edges():
        for u, v, distance in edges:
            if u not in mapping or v not in mapping:
                continue
            up, ut = mapping[u]
            vp, vt = mapping[v]
            delay = vt + distance * ii - ut
            if not 1 <= delay <= ii:
                return False
            if up != vp and vp not in connections.get(up, ()):
                return False
        return True

    def visit(index):
        nonlocal explored
        explored += 1
        if explored > search_budget:
            return BOUNDED_UNRESOLVED
        if index == len(nodes):
            for u, v, distance in edges:
                pe, start = mapping[u]
                dest_pe, dest_time = mapping[v]
                delay = dest_time + distance * ii - start
                if pe != dest_pe and any(
                    other not in (u, v) and op == pe
                    and (time - start) % ii in range(1, delay)
                    for other, (op, time) in mapping.items()
                ):
                    return None
            return dict(mapping) if accept(edges, ii, mapping) else None
        node = nodes[index]
        for pe in pes:
            for time in domains[node]:
                slot = (pe, time % ii)
                if slot in used:
                    continue
                mapping[node] = (pe, time)
                used.add(slot)
                if valid_edges():
                    result = visit(index + 1)
                    if result is not None:
                        return result
                used.remove(slot)
                del mapping[node]
        return None

    return visit(0)


def _always(edges, ii, mapping):
    return True


def placement_witness(nodes, edges, connections, ii, *, search_budget=DEFAULT_SEARCH_BUDGET):
    """Return an A0 placement, ``None`` if infeasible, or unresolved sentinel."""
    if type(ii) is not int or ii < 1:
        raise ValueError("expected positive II")
    if type(search_budget) is not int or search_budget < 1:
        raise ValueError("search_budget must be a positive integer")
    return _search(nodes, edges, connections, ii, _always, search_budget)


def register_feasible(edges, ii, mapping, registers):
    """Independently evaluate RA feasibility for a complete placement."""
    if type(ii) is not int or ii < 1 or type(registers) is not int or registers < 0:
        raise ValueError("expected positive II and non-negative register count")
    return _register_feasible(tuple(edges), ii, mapping, registers)


def fixed_ii_witness(nodes, edges, connections, ii, *, model="A0", registers=None,
                     search_budget=DEFAULT_SEARCH_BUDGET):
    """Return a legal assignment, ``None`` if infeasible, or unresolved sentinel."""
    if type(ii) is not int or ii < 1 or model not in ("A0", "A1"):
        raise ValueError("expected positive II and model A0 or A1")
    if type(search_budget) is not int or search_budget < 1:
        raise ValueError("search_budget must be a positive integer")
    if model == "A1" and (type(registers) is not int or registers < 0):
        raise ValueError("A1 requires a non-negative register count")
    accept = _always if model == "A0" else lambda e, i, m: _register_feasible(e, i, m, registers)
    return _search(nodes, edges, connections, ii, accept, search_budget)


def minimum_ii_oracle(nodes, edges, connections, *, model="A0", registers=None, max_ii=4,
                      search_budget=DEFAULT_SEARCH_BUDGET):
    """Return least feasible II, ``None`` if disproven through max_ii, or unresolved."""
    if type(max_ii) is not int or max_ii < 1:
        raise ValueError("max_ii must be a positive integer")
    for ii in range(1, max_ii + 1):
        result = fixed_ii_witness(nodes, edges, connections, ii, model=model,
                                  registers=registers, search_budget=search_budget)
        if result == BOUNDED_UNRESOLVED:
            return BOUNDED_UNRESOLVED
        if result is not None:
            return ii
    return None
