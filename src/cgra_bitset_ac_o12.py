"""O1 watched arc consistency and O2 shared timing/topology windows."""

from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from functools import lru_cache


def _bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


class SharedCompatibilityIndex:
    """Index one fixed-II placement snapshot, with a bounded window cache."""

    def __init__(self, placements, var_info, connections, II, *, max_cached_windows=8192):
        self.II = II
        by_pe = defaultdict(list)
        self.slots = defaultdict(list)
        self.coordinates = {}
        for node, literals in placements.items():
            for literal in literals:
                _, pe, cycle, iteration = var_info[literal]
                time = cycle - (iteration + 1) * II
                by_pe[node, pe].append((time, literal))
                self.coordinates[literal] = pe, time

        for literal, (node, pe, cycle, _) in var_info.items():
            if literal in self.coordinates:
                self.slots[pe, cycle].append((node, literal))

        self.literals = {node: [] for node in placements}
        self.positions = {}
        windows = {}
        for (node, pe), entries in by_pe.items():
            entries.sort()
            literals = self.literals[node]
            windows[node, pe] = len(literals), [time for time, _ in entries]
            for _, literal in entries:
                self.positions[literal] = len(literals)
                literals.append(literal)

        self.forward = {pe: (pe, *(other for other in neighbors if other != pe))
                        for pe, neighbors in connections.items()}
        reverse = defaultdict(list)
        for pe, neighbors in self.forward.items():
            for other in neighbors[1:]:
                reverse[other].append(pe)
        self.reverse = {pe: (pe, *neighbors) for pe, neighbors in reverse.items()}

        @lru_cache(maxsize=max_cached_windows)
        def window(node, pe, low, high):
            offset, times = windows.get((node, pe), (0, ()))
            return offset + bisect_left(times, low), offset + bisect_right(times, high)

        self.window = window

    def support_mask(self, literal, neighbor, distance, forward):
        pe, time = self.coordinates[literal]
        shift = time - distance * self.II if forward else time + distance * self.II
        if forward:
            low, high = shift + 1, shift + self.II
            reachable = self.forward
        else:
            low, high = shift - self.II, shift - 1
            reachable = self.reverse
        mask = 0
        for other in reachable.get(pe, (pe,)):
            start, stop = self.window(neighbor, other, low, high)
            if start != stop:
                mask |= ((1 << (stop - start)) - 1) << start
        return mask

    def compatible_destinations(self, source, neighbor, distance, live):
        """Yield the encoder's (literal, delay, link) records in D10 order."""
        pe, time = self.coordinates[source]
        shift = time - distance * self.II
        literals = self.literals[neighbor]
        for other in self.forward.get(pe, (pe,)):
            start, stop = self.window(neighbor, other, shift + 1, shift + self.II)
            allowed = (live >> start) & ((1 << (stop - start)) - 1)
            for offset in _bits(allowed):
                dest = literals[start + offset]
                yield dest, self.coordinates[dest][1] - shift, 1 if pe == other else 2

    def domain_masks(self, placements):
        return {node: sum(1 << self.positions[lit] for lit in literals)
                for node, literals in placements.items()}


def prune_bitset_placements(placements, var_info, edges, connections, II, *,
                            mode="arc", compatibility_index=None):
    """Return the Stage 6 arc or combined fixpoint with original literal IDs."""
    if mode not in ("arc", "combined"):
        raise ValueError("unknown bitset propagation mode")
    index = compatibility_index
    if index is None:
        index = SharedCompatibilityIndex(placements, var_info, connections, II,
                                         max_cached_windows=0)
    live = index.domain_masks(placements)
    counts = {"arc": 0, "occupancy": 0, "support_checks": 0}
    occupancy = mode == "combined"
    dirty = {}
    watched_by = defaultdict(list)
    dependents = defaultdict(dict)

    def remove(node, position, rule):
        live[node] ^= 1 << position
        counts[rule] += 1
        for arc, value in watched_by.pop((node, position), ()):
            dirty[arc] |= 1 << value

    for source, dest, distance in edges:
        if source == dest:
            if not 1 <= distance * II <= II:
                for position in _bits(live[source]):
                    remove(source, position, "arc")
            continue
        for arc in ((source, dest, distance, True), (dest, source, distance, False)):
            dirty[arc] = live[arc[0]]
            dependents[arc[1]][arc] = None

    queue = deque(dirty)
    pending = set(queue)
    # Self-edge deletions precede the initial singleton queue in Stage 6.
    singletons = deque(node for node, mask in live.items()
                       if occupancy and mask.bit_count() == 1)

    def changed(node):
        if occupancy and live[node].bit_count() == 1:
            singletons.append(node)
        for arc in dependents[node]:
            if arc not in pending:
                pending.add(arc)
                queue.append(arc)

    while singletons or queue:
        if singletons:
            node = singletons.popleft()
            if live[node]:
                literal = index.literals[node][live[node].bit_length() - 1]
                _, pe, cycle, _ = var_info[literal]
                for other_node, other in index.slots[pe, cycle]:
                    position = index.positions[other]
                    if other_node != node and live[other_node] & (1 << position):
                        remove(other_node, position, "occupancy")
                        changed(other_node)
            continue

        arc = queue.popleft()
        pending.remove(arc)
        node, neighbor, distance, forward = arc
        candidates = dirty[arc] & live[node]
        dirty[arc] = 0
        for position in _bits(candidates):
            literal = index.literals[node][position]
            counts["support_checks"] += 1
            supports = index.support_mask(literal, neighbor, distance, forward) & live[neighbor]
            if supports:
                # The reverse watch stores the last support in its bucket key.
                witness = (supports & -supports).bit_length() - 1
                watched_by[neighbor, witness].append((arc, position))
            else:
                remove(node, position, "arc")
        if candidates & ~live[node]:
            changed(node)

    return {lit: info for lit, info in var_info.items()
            if lit in index.positions and live[info[0]] & (1 << index.positions[lit])}, counts
