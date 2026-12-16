"""Independent exhaustive oracle for tiny modulo schedules and M_abstract RA.

The search is intentionally bounded to the supplied II range and graph sizes.
It does not import any mapper, SAT encoding, or register allocator.
"""

from itertools import combinations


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


def fixed_ii_witness(nodes, edges, connections, ii, *, model="A0", registers=None):
    """Return one legal ``node -> (PE, cycle)`` assignment, else ``None``."""
    nodes = tuple(nodes)
    edges = tuple(edges)
    if type(ii) is not int or ii < 1 or model not in ("A0", "A1"):
        raise ValueError("expected positive II and model A0 or A1")
    if len(set(nodes)) != len(nodes) or any(
        source not in nodes or destination not in nodes or type(distance) is not int or distance < 0
        for source, destination, distance in edges
    ):
        raise ValueError("expected unique nodes and non-negative edges with known endpoints")
    if model == "A1" and (type(registers) is not int or registers < 0):
        raise ValueError("A1 requires a non-negative register count")
    if not nodes:
        return {}
    slots = [(pe, cycle) for pe in sorted(connections) for cycle in range(ii)]
    if len(nodes) > len(slots):
        return None

    mapping = {}
    used = set()

    def valid_edges():
        for source, destination, distance in edges:
            if source not in mapping or destination not in mapping:
                continue
            source_pe, source_time = mapping[source]
            dest_pe, dest_time = mapping[destination]
            delay = dest_time + distance * ii - source_time
            if not 1 <= delay <= ii:
                return False
            if source_pe != dest_pe and dest_pe not in connections.get(source_pe, ()):
                return False
        return True

    def visit(index):
        if index == len(nodes):
            if not valid_edges():
                return None
            # Strict intermediate-cycle source-output preservation for routed edges.
            for source, destination, distance in edges:
                pe, start = mapping[source]
                dest_pe, dest_time = mapping[destination]
                delay = dest_time + distance * ii - start
                if pe != dest_pe and any(
                    other not in (source, destination) and op == pe
                    and (time - start) % ii in range(1, delay)
                    for other, (op, time) in mapping.items()
                ):
                    return None
            if model == "A1" and not _register_feasible(edges, ii, mapping, registers):
                return None
            return dict(mapping)
        node = nodes[index]
        for pe, cycle in slots:
            if (pe, cycle) in used:
                continue
            mapping[node] = (pe, cycle)
            used.add((pe, cycle))
            if valid_edges():
                result = visit(index + 1)
                if result is not None:
                    return result
            used.remove((pe, cycle))
            del mapping[node]
        return None

    return visit(0)


def minimum_ii_oracle(nodes, edges, connections, *, model="A0", registers=None, max_ii=4):
    """Return the least feasible II in ``[1, max_ii]``, or ``None``."""
    if type(max_ii) is not int or max_ii < 1:
        raise ValueError("max_ii must be a positive integer")
    for ii in range(1, max_ii + 1):
        if fixed_ii_witness(nodes, edges, connections, ii, model=model, registers=registers) is not None:
            return ii
    return None
