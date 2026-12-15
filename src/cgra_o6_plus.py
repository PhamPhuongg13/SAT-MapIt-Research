"""Projection-preserving shared-guard variants of the compact O6 encoding."""

from bisect import bisect_left
from collections import defaultdict
from functools import partial
from itertools import count

from src.cgra_encoding_stage6 import (
    _build_pe_time_index, _build_writers_by_slot, _iter_c1_stream,
    _iter_c2_stream, iter_amo_clauses,
)
from src.cgra_v3_research import solve_v3_adaptive_min_ii

VARIANTS = ("O6-B", "O6-C", "O6-BC")


def iter_o6_plus_clauses(placements, var_info, edges, connections, II, next_var,
                         *, variant, mode="adaptive", stats=None):
    """Emit topology, timing and preservation clauses with optional sharing."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown O6+ variant: {variant}")
    share_sources = variant in ("O6-B", "O6-BC")
    share_c2 = variant in ("O6-C", "O6-BC")
    fresh = count(max(next_var, max(var_info, default=0) + 1))
    state = {}
    c1_start = next(fresh)
    yield from _iter_c1_stream(placements, c1_start, "hybrid", 6, state)
    fresh = count(state["next_var"])
    index, times = _build_pe_time_index(placements, var_info, II)
    by_pe = defaultdict(dict)
    by_time, time_keys, timing = {}, {}, {}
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
        thresholds = timing[node] = [next(fresh) for _ in keys[1:]]
        for low, high in zip(thresholds, thresholds[1:]):
            yield [-high, low]
        for i, time in enumerate(keys):
            for lit in groups[time]:
                if i:
                    yield [-lit, thresholds[i - 1]]
                if i < len(thresholds):
                    yield [-lit, -thresholds[i]]

    def threshold(node, time):
        rank = bisect_left(time_keys[node], time)
        return True if rank == 0 else False if rank == len(time_keys[node]) else timing[node][rank - 1]

    def implication(premise, consequence):
        if consequence is True:
            return None
        if consequence is False:
            return premise
        return [*premise, consequence]

    def occupancy(slot):
        if slot not in occ:
            vals = writers[slot]
            occ[slot] = vals[0] if len(vals) == 1 else next(fresh)
            if len(vals) > 1:
                for lit in vals:
                    yield [-lit, occ[slot]]
        return occ[slot]

    grouped_guards = defaultdict(list)
    seen = set()
    relevant_slots = set()

    def preservation(edge, v, distance, source):
        if II <= 1:
            return
        pe = var_info[source][1]
        cycle = var_info[source][2]
        for dest_pe, dest_lits in by_pe[v].items():
            if dest_pe == pe or dest_pe not in connections.get(pe, ()):
                continue
            for step in range(1, II):
                slot = pe, (cycle + step) % II
                if slot not in writers:
                    continue
                query = threshold(v, times[source] + step + 1 - distance * II)
                if query is False:
                    continue
                same_pe = by_pe[v].get(pe)
                key = (slot, v, distance, times[source] + step + 1 - distance * II,
                       same_pe, edge)
                if share_sources:
                    grouped_guards[key].append(source)
                else:
                    guard = yield from occupancy(slot)
                    clause = [-source, *([same_pe] if same_pe is not None else []), -guard]
                    if query is not True:
                        clause.append(-query)
                    if tuple(clause) not in seen:
                        seen.add(tuple(clause)); yield clause
                relevant_slots.add(slot)

    for u, v, distance in dict.fromkeys(edges):
        for pe, channel in by_pe[u].items():
            yield [-channel, *(p for q, p in by_pe[v].items()
                               if q == pe or q in connections.get(pe, ()))]
        if time_keys[u] and time_keys[v]:
            offset = distance * II
            for time in time_keys[u]:
                q = threshold(v, time + 1 - offset)
                p = threshold(u, time)
                clause = implication([] if p is True else [-p], q)
                if clause is not None:
                    yield clause
            for time in time_keys[v]:
                q = threshold(u, time + offset - II)
                p = threshold(v, time)
                clause = implication([] if p is True else [-p], q)
                if clause is not None:
                    yield clause
        for source in placements[u]:
            yield from preservation((u, v, distance), v, distance, source)

    for (slot, v, distance, query_time, same_pe, edge), sources in grouped_guards.items():
        guard = yield from occupancy(slot)
        q = threshold(v, query_time)
        sources = list(dict.fromkeys(sources))
        required = next(fresh)
        for source in sources:
            yield [-source, required]
        yield [-required, *sources]
        clause = [-required]
        if same_pe is not None:
            clause.append(same_pe)
        clause.append(-guard)
        if q is not True:
            clause.append(-q)
        clause = list(dict.fromkeys(clause))
        if tuple(clause) not in seen:
            seen.add(tuple(clause)); yield clause

    if share_c2:
        c2_cursor = next(fresh)
        for slot in sorted(relevant_slots):
            vals = writers[slot]
            if len(vals) > 1:
                amo, c2_cursor = iter_amo_clauses(vals, c2_cursor, "sequential")
                yield from amo
        c2_state = {}
        yield from _iter_c2_stream(placements, var_info, c2_cursor, "hybrid", 6,
                                   c2_state, skip_slots=relevant_slots)
        c2_cursor = c2_state["next_var"]
        end = max(c2_cursor, next(fresh))
    else:
        c2_state = {}
        yield from _iter_c2_stream(placements, var_info, next(fresh), "hybrid", 6, c2_state)
        end = c2_state["next_var"]
    if stats is not None:
        stats.update(state)
        stats["next_var"] = end


def solve_o6_plus_min_ii(nodes, edges, connections, register_count=None, *, variant, **kwargs):
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, policy_override="always_eager",
        eager_formula_generator=partial(iter_o6_plus_clauses, variant=variant), **kwargs,
    )
