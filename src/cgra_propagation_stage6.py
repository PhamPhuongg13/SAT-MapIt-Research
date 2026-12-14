"""Sound pre-SAT C2 singleton propagation and C3 arc consistency."""

from bisect import bisect_left, bisect_right
from collections import defaultdict, deque


PROPAGATION_MODES = ("none", "occupancy", "arc_once", "arc", "combined")


def prune_placements(placements, var_info, edges, connections, II, mode):
    """Return surviving literals and rule counts. No heuristic deletion is used.

    C3 arcs test pairwise timing and directed topology only. Output preservation
    remains in the encoder because it depends on a third placement.
    """
    if mode not in PROPAGATION_MODES:
        raise ValueError("unknown propagation")
    counts = {"occupancy": 0, "arc": 0, "support_checks": 0}
    if mode == "none":
        return var_info, counts

    live = {node: set(literals) for node, literals in placements.items()}
    use_occupancy = mode in ("occupancy", "combined")
    use_arc = mode in ("arc_once", "arc", "combined")
    slots = defaultdict(list)
    by_pe = defaultdict(list)
    times = {}
    if use_occupancy or use_arc:
        for literal, (node, pe, cycle, iteration) in var_info.items():
            if use_occupancy:
                slots[pe, cycle].append(literal)
            if use_arc:
                time = cycle - (iteration + 1) * II
                times[literal] = time
                by_pe[node, pe].append((time, literal))
    windows = {}
    reverse_links = defaultdict(set)
    if use_arc:
        for key, entries in by_pe.items():
            entries.sort()
            windows[key] = ([time for time, _ in entries], [literal for _, literal in entries])
        for source_pe, neighbors in connections.items():
            for destination_pe in neighbors:
                reverse_links[destination_pe].add(source_pe)

    def remove(node, literal, rule):
        live[node].remove(literal)
        counts[rule] += 1

    arcs = []
    dependents = defaultdict(list)
    if use_arc:
        for source, destination, distance in edges:
            if source == destination:
                if not 1 <= distance * II <= II:
                    for literal in tuple(live[source]):
                        remove(source, literal, "arc")
                continue
            for arc in ((source, destination, distance, True),
                        (destination, source, distance, False)):
                arcs.append(arc)
                dependents[arc[1]].append(arc)

    singletons = deque(node for node in live if len(live[node]) == 1) if use_occupancy else deque()
    arc_queue = deque(dict.fromkeys(arcs))
    pending = set(arc_queue)

    def changed(node):
        if use_occupancy and len(live[node]) == 1:
            singletons.append(node)
        if mode != "arc_once":
            for arc in dependents[node]:
                if arc not in pending:
                    pending.add(arc)
                    arc_queue.append(arc)

    def has_support(literal, neighbor, distance, forward):
        counts["support_checks"] += 1
        _, pe, _, _ = var_info[literal]
        time = times[literal]
        if forward:
            low, high = time + 1 - distance * II, time + (1 - distance) * II
            reachable = connections[pe]
        else:
            low, high = time + (distance - 1) * II, time + distance * II - 1
            reachable = reverse_links[pe]
        for candidate_pe in {pe, *reachable}:
            candidate_times, candidates = windows.get((neighbor, candidate_pe), ((), ()))
            start = bisect_left(candidate_times, low)
            end = bisect_right(candidate_times, high)
            if any(candidates[index] in live[neighbor] for index in range(start, end)):
                return True
        return False

    while singletons or arc_queue:
        if singletons:
            node = singletons.popleft()
            if not live[node]:
                continue
            literal, = live[node]
            _, pe, cycle, _ = var_info[literal]
            for other in slots[pe, cycle]:
                other_node = var_info[other][0]
                if other_node != node and other in live[other_node]:
                    remove(other_node, other, "occupancy")
                    changed(other_node)
            continue

        arc = arc_queue.popleft()
        pending.remove(arc)
        node, neighbor, distance, forward = arc
        unsupported = [
            literal for literal in live[node] if not has_support(literal, neighbor, distance, forward)
        ]
        for literal in unsupported:
            remove(node, literal, "arc")
        if unsupported:
            changed(node)

    return {literal: info for literal, info in var_info.items() if literal in live[info[0]]}, counts
