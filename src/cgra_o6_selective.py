"""Selective O6 preservation hybrids (WP04/WP22).

All branches use exact encodings already present in O6/O14/O15/O16. The
selection rules affect size/runtime only; projection equivalence is preserved.
"""

from collections import defaultdict
from functools import partial

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import (
    _build_pe_time_index,
    _build_writers_by_slot,
    _iter_source_compatible_dests,
)
from src.cgra_v3_research import solve_v3_adaptive_min_ii

VARIANTS = ("O6-E", "O6-F", "O6-G", "O6-H")
SELECTION_PROOF = {
    "O6-E": "PROVED: exact phase-pair preservation is selected for dense iteration-offset producers; otherwise exact O6 threshold preservation.",
    "O6-F": "PROVED: exact shared no-write prefixes are selected for long preservation spans; otherwise exact O6 threshold preservation.",
    "O6-G": "PROVED: exact producer Required aggregation is selected for high-fanout producers; otherwise exact O6 threshold preservation.",
    "O6-H": "PROVED correctness, CONJECTURED performance: per-edge structural cost chooses between exact O6 thresholds and exact phase-pair/earliest-overwrite clauses.",
}


def iter_o6_selective_clauses(
    placements, var_info, edges, connections, II, next_var, *, variant="O6-E",
    mode="adaptive", stats=None,
):
    if variant not in VARIANTS:
        raise ValueError(f"unknown selective O6 variant: {variant}")
    state = {}
    base_max = max(var_info, default=0)
    # Defer O6 preservation while retaining its exact topology and timing.
    base = iter_compact_c3_clauses(
        placements, var_info, edges, connections, II, next_var, mode=mode,
        variant="O5", deferred=state, stats=state,
    )
    for clause in base:
        if clause:
            base_max = max(base_max, max(map(abs, clause)))
        yield clause
    index, times = _build_pe_time_index(placements, var_info, II)
    writers = _build_writers_by_slot(placements, var_info)
    fresh = max(state["next_var"], base_max + 1)
    occ = {}
    required = {}
    outgoing = defaultdict(set)
    for u, v, distance in dict.fromkeys(edges):
        outgoing[u].add((v, distance))

    def occupancy(slot):
        nonlocal fresh
        if slot not in occ:
            ws = writers[slot]
            if len(ws) == 1:
                occ[slot] = ws[0]
            else:
                occ[slot] = fresh
                fresh += 1
                for w in ws:
                    yield [-w, occ[slot]]
        return occ[slot]

    def phase_pair(edge, source):
        """O14-A exact earliest-overwrite clauses for a source/destination pair."""
        u, v, distance = edge
        _, pe, cycle, _ = var_info[source]
        for dest in placements[v]:
            _, dpe, dcycle, _ = var_info[dest]
            if dpe == pe or dpe not in connections.get(pe, ()):
                continue
            delay = (dcycle - cycle) % II or II
            for step in range(1, delay):
                slot = pe, (cycle + step) % II
                if slot in writers:
                    guard = yield from occupancy(slot)
                    yield [-source, -dest, -guard]

    def phase_factor(edge):
        """O14-B style exact source-phase channels and phase interval guards."""
        nonlocal fresh
        u, v, _distance = edge
        groups = defaultdict(list)
        for source in placements[u]:
            _, pe, cycle, _ = var_info[source]
            groups[pe, cycle].append(source)
        for (pe, cycle), sources in groups.items():
            channel = fresh
            fresh += 1
            for source in sources:
                yield [-source, channel]
            yield [-channel, *sources]
            for dest in placements[v]:
                _, dest_pe, dest_cycle, _ = var_info[dest]
                if dest_pe == pe or dest_pe not in connections.get(pe, ()):
                    continue
                delay = (dest_cycle - cycle) % II or II
                for step in range(1, delay):
                    slot = pe, (cycle + step) % II
                    if slot in writers:
                        guard = yield from occupancy(slot)
                        yield [-channel, -dest, -guard]

    def pair_preserve(edge, source):
        """Exact O6 pairwise preservation for sources not selected for a hybrid."""
        u, v, distance = edge
        _, pe, cycle, _ = var_info[source]
        for dest, delay, link in _iter_source_compatible_dests(
            source, v, distance, pe, times[source], index, connections, II
        ):
            if link == 2:
                for step in range(1, delay):
                    slot = pe, (cycle + step) % II
                    if slot in writers:
                        guard = yield from occupancy(slot)
                        yield [-source, -dest, -guard]

    def nextwrite(edge, source):
        """O15 exact circular no-write prefix for compatible long spans."""
        nonlocal fresh
        u, v, distance = edge
        _, pe, cycle, _ = var_info[source]
        for dest, delay, link in _iter_source_compatible_dests(
            source, v, distance, pe, times[source], index, connections, II
        ):
            if link != 2:
                continue
            for step in range(1, delay):
                key = (pe, cycle, step)
                if key not in required:
                    guard = fresh
                    # Here Required denotes all intermediate slots empty.
                    covered = [w for i in range(1, step + 1)
                               for w in writers.get((pe, (cycle + i) % II), ())]
                    yield [guard, *covered]
                    for w in covered:
                        yield [-guard, -w]
                    fresh += 1
                    required[key] = guard
                yield [-source, -dest, required[key]]

    for edge in dict.fromkeys(edges):
        u, v, distance = edge
        offsets = {var_info[lit][3] for lit in placements[u]}
        dense = len(offsets) >= 4
        fanout = len(outgoing[u])
        if variant == "O6-E" and dense:
            yield from phase_factor(edge)
            continue
        for source in placements[u]:
            _, pe, cycle, _iteration = var_info[source]
            compatible = list(_iter_source_compatible_dests(
                source, v, distance, pe, times[source], index, connections, II
            ))
            long_span = any(delay >= max(3, II // 2) for _, delay, _ in compatible)
            phase_cost = sum(delay - 1 for _, delay, link in compatible if link == 2)
            threshold_cost = max(0, II - 1) if compatible else 0
            use_phase = (variant == "O6-E" and dense)
            use_prefix = (variant == "O6-F" and long_span)
            use_aggregate = (variant == "O6-G" and fanout >= 3)
            if variant == "O6-H":
                # Structural estimate; both alternatives are exact. Speed benefit is conjectural.
                use_phase = phase_cost < threshold_cost
            if use_phase:
                yield from phase_pair(edge, source)
            elif use_prefix:
                yield from nextwrite(edge, source)
            elif use_aggregate:
                for dest, delay, link in compatible:
                    if link != 2:
                        continue
                    for step in range(1, delay):
                        key = (source, step)
                        if key not in required:
                            required[key] = fresh
                            fresh += 1
                        req = required[key]
                        yield [-source, -dest, req]
                        for writer in writers.get((pe, (cycle + step) % II), ()):
                            yield [-req, -source, -writer]
            else:
                yield from pair_preserve(edge, source)
    if stats is not None:
        stats.update(state)
        stats["next_var"] = fresh


def solve_o6_selective_min_ii(nodes, edges, connections, register_count=None, *, variant="O6-E", **kwargs):
    if variant not in VARIANTS:
        raise ValueError(f"unknown selective O6 variant: {variant}")
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, policy_override="always_eager",
        eager_c3_generator=partial(iter_o6_selective_clauses, variant=variant), **kwargs,
    )
