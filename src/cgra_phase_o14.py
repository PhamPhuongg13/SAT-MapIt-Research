"""Modulo-phase preservation variants for the abstract minimum-II model."""

from collections import defaultdict
from functools import partial

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _build_writers_by_slot
from src.cgra_v3_research import solve_v3_adaptive_min_ii

VARIANTS = ("O14-A", "O14-B", "O14-C", "O14-D")


def iter_o14_clauses(placements, var_info, edges, connections, II, next_var, *, variant="O14-D", mode="adaptive", stats=None):
    """Stream O5 order/topology constraints plus exact cyclic-phase preservation.

    A uses placement-pair guards, B source-phase channels, C adds destination
    phase channels, and D shares occupancy channels for periodic writer slots.
    """
    if variant not in VARIANTS:
        raise ValueError(f"unknown O14 variant: {variant}")
    cursor = max(next_var, max(var_info, default=0) + 1)
    state = {}
    # O5 timing and topology remain unchanged; defer O6's unfolded-time guards.
    yield from iter_compact_c3_clauses(
        placements, var_info, edges, connections, II, cursor, mode=mode,
        variant="O5", deferred=state, stats=state,
    )
    fresh = max(cursor, state.get("next_var", cursor))
    writers = _build_writers_by_slot(placements, var_info)
    occ = {}
    source_groups = defaultdict(list)
    dest_groups = defaultdict(list)
    for node, literals in placements.items():
        for lit in literals:
            _, pe, cycle, _ = var_info[lit]
            source_groups[node, pe, cycle].append(lit)
            dest_groups[node, pe, cycle].append(lit)

    source_channels = {}
    if variant != "O14-A":
        for key, literals in source_groups.items():
            channel = fresh
            fresh += 1
            source_channels[key] = channel
            for lit in literals:
                yield [-lit, channel]
            yield [-channel, *literals]

    dest_channels = {}
    if variant in ("O14-C", "O14-D"):
        # D[v,c,k] is deliberately keyed by source phase c and destination k.
        for u, v, _ in dict.fromkeys(edges):
            for c in range(II):
                for dest_pe in connections:
                    for k in range(II):
                        literals = dest_groups.get((v, dest_pe, k), ())
                        key = (v, c, dest_pe, k)
                        if not literals or key in dest_channels:
                            continue
                        channel = fresh
                        fresh += 1
                        dest_channels[key] = channel
                        for lit in literals:
                            yield [-lit, channel]
                        yield [-channel, *literals]

    def occupied(slot):
        nonlocal fresh
        if slot not in occ:
            users = writers.get(slot, ())
            if len(users) == 1:
                occ[slot] = users[0]
            else:
                channel = fresh
                fresh += 1
                occ[slot] = channel
                for lit in users:
                    yield [-lit, channel]
                yield [-channel, *users]
        return occ[slot]

    seen = set()
    for u, v, _distance in edges:
        edge = (u, v, _distance)
        if edge in seen:
            continue
        seen.add(edge)
        sources = placements[u]
        if variant == "O14-A":
            for source in sources:
                _, pe, cycle, _ = var_info[source]
                for dest in placements[v]:
                    _, dest_pe, dest_cycle, _ = var_info[dest]
                    if dest_pe == pe or dest_pe not in connections.get(pe, ()):
                        continue
                    delay = (dest_cycle - cycle) % II or II
                    for step in range(1, delay):
                        for writer in writers.get((pe, (cycle + step) % II), ()):
                            yield [-source, -dest, -writer]
            continue

        for pe in {var_info[x][1] for x in sources}:
            for cycle in range(II):
                group = source_groups.get((u, pe, cycle), ())
                if not group:
                    continue
                source = source_channels[u, pe, cycle]
                for dest_pe in connections.get(pe, ()):
                    if dest_pe == pe:
                        continue
                    for dest_cycle in range(II):
                        dest_literals = dest_groups.get((v, dest_pe, dest_cycle), ())
                        if not dest_literals:
                            continue
                        if variant in ("O14-C", "O14-D"):
                            dest = dest_channels.get((v, cycle, dest_pe, dest_cycle))
                            if dest is None:
                                continue
                            guards = ((source, dest),)
                        else:
                            guards = tuple((source, lit) for lit in dest_literals)
                        delay = (dest_cycle - cycle) % II or II
                        for step in range(1, delay):
                            slot = pe, (cycle + step) % II
                            if slot not in writers:
                                continue
                            if variant == "O14-D":
                                occ_lit = yield from occupied(slot)
                                for a, b in guards:
                                    yield [-a, -b, -occ_lit]
                            else:
                                for a, b in guards:
                                    for writer in writers[slot]:
                                        yield [-a, -b, -writer]

    if stats is not None:
        stats["next_var"] = fresh


def solve_o14_min_ii(nodes, edges, connections, register_count=None, *, variant="O14-D", **kwargs):
    """Run the eager V3 minimum-II search with one O14 encoding variant."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown O14 variant: {variant}")
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, policy_override="always_eager",
        eager_c3_generator=partial(iter_o14_clauses, variant=variant), **kwargs,
    )
