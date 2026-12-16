"""Projection-preserving C3 encoders for the V3 abstract minimum-II search."""

from bisect import bisect_left
from collections import defaultdict
from functools import partial
from itertools import count

from src.cgra_encoding_stage6 import (
    _build_pe_time_index,
    _build_writers_by_slot,
    _iter_source_compatible_dests,
)
from src.cgra_v3_research import solve_v3_adaptive_min_ii

VARIANTS = ("O4", "O5", "O6")


def iter_compact_c3_clauses(
    placements, var_info, edges, connections, II, next_var, mode="adaptive", *,
    stats=None, variant="O6", deferred=None, occupancy_encoder=None,
):
    """Stream topology, timing and preservation clauses under the existing C1/C2."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown compact variant: {variant}")
    fresh = count(max(next_var, max(var_info, default=0) + 1))
    index, times = _build_pe_time_index(placements, var_info, II)
    by_pe = defaultdict(dict)
    by_time = {}
    time_keys = {}
    timing = {}
    writers = _build_writers_by_slot(placements, var_info)
    occ = {}

    for (node, pe), (_, lits) in index.items():
        channel = next(fresh)
        by_pe[node][pe] = channel
        for lit in lits:
            yield [-lit, channel]
        yield [-channel, *lits]

    for node, literals in placements.items():
        groups = defaultdict(list)
        for lit in literals:
            groups[times[lit]].append(lit)
        keys = time_keys[node] = sorted(groups)
        if variant == "O4":
            equal = by_time[node] = {}
            for time in keys:
                channel = equal[time] = next(fresh)
                for lit in groups[time]:
                    yield [-lit, channel]
                yield [-channel, *groups[time]]
        else:
            thresholds = timing[node] = [next(fresh) for _ in keys[1:]]
            for lower, higher in zip(thresholds, thresholds[1:]):
                yield [-higher, lower]
            for i, time in enumerate(keys):
                for lit in groups[time]:
                    if i:
                        yield [-lit, thresholds[i - 1]]
                    if i < len(thresholds):
                        yield [-lit, -thresholds[i]]

    def threshold(node, time):
        rank = bisect_left(time_keys[node], time)
        if rank == 0:
            return True
        if rank == len(time_keys[node]):
            return False
        return timing[node][rank - 1]

    def emit(clause, test, positive=True):
        if isinstance(test, bool):
            if test != positive:
                yield clause
        else:
            yield [*clause, test if positive else -test]

    def occupancy(slot):
        if slot not in occ:
            literals = writers[slot]
            occ[slot] = literals[0] if len(literals) == 1 else next(fresh)
            if len(literals) > 1:
                if occupancy_encoder is None:
                    for writer in literals:
                        yield [-writer, occ[slot]]
                else:
                    yield from occupancy_encoder(slot, literals, occ[slot], fresh)
        return occ[slot]

    def preserve(v, distance, source, threshold_promotion):
        offset = distance * II
        _, pe, cycle, _ = var_info[source]
        if threshold_promotion:
            cross = any(q != pe and q in connections.get(pe, ()) for q in by_pe[v])
            if cross:
                for step in range(1, II):
                    slot = pe, (cycle + step) % II
                    test = threshold(v, times[source] + step + 1 - offset)
                    if slot in writers and test is not False:
                        same_pe = [by_pe[v][pe]] if pe in by_pe[v] else []
                        guard = yield from occupancy(slot)
                        yield from emit([-source, *same_pe, -guard], test, positive=False)
        elif II > 1:
            for dest, delay, link in _iter_source_compatible_dests(
                source, v, distance, pe, times[source], index, connections, II
            ):
                if link == 2:
                    for step in range(1, delay):
                        slot = pe, (cycle + step) % II
                        if slot not in writers:
                            continue
                        guard = yield from occupancy(slot)
                        yield [-source, -dest, -guard]


    for u, v, distance in dict.fromkeys(edges):
        offset = distance * II
        for pe, channel in by_pe[u].items():
            neighbors = connections.get(pe, ())
            yield [-channel, *(p for q, p in by_pe[v].items() if q == pe or q in neighbors)]

        if variant == "O4":
            for t, channel in by_time[u].items():
                dest = time_keys[v]
                lo = bisect_left(dest, t + 1 - offset)
                hi = bisect_left(dest, t + II + 1 - offset)
                yield [-channel, *(by_time[v][s] for s in dest[lo:hi])]
        elif time_keys[u] and time_keys[v]:
            for t in time_keys[u]:
                lower = threshold(u, t)
                premise = [] if lower is True else [-lower]
                yield from emit(premise, threshold(v, t + 1 - offset))
            for t in time_keys[v]:
                lower = threshold(v, t)
                premise = [] if lower is True else [-lower]
                yield from emit(premise, threshold(u, t + offset - II))

        if deferred is None:
            for source in placements[u]:
                yield from preserve(v, distance, source, variant == "O6")
    if deferred is not None:
        deferred["promote"] = preserve

    if stats is not None:
        stats["next_var"] = next(fresh)


def solve_compact_min_ii(nodes, edges, connections, register_count=None, *, variant="O6", **kwargs):
    """Run the V3 eager search with the selected compact C3 encoding."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown compact variant: {variant}")
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, policy_override="always_eager",
        eager_c3_generator=partial(iter_compact_c3_clauses, variant=variant), **kwargs,
    )
