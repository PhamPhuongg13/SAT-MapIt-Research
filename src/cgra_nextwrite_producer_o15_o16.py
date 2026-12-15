"""Shared circular no-write prefixes and producer-centric preservation."""

from functools import partial
from itertools import count

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import (
    _build_pe_time_index,
    _build_writers_by_slot,
    _iter_source_compatible_dests,
)
from src.cgra_v3_research import solve_v3_adaptive_min_ii

VARIANTS = ("O15", "O16", "O15+O16")


def iter_o15_o16_c3_clauses(
    placements, var_info, edges, connections, II, next_var, *,
    mode="adaptive", stats=None, variant="O15+O16",
):
    """Emit exact C3 topology/timing and shared no-write preservation clauses."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown next-write variant: {variant}")
    # O5 supplies the unchanged exact topology and timing projection.
    state = {}
    yield from iter_compact_c3_clauses(
        placements, var_info, edges, connections, II, next_var,
        mode=mode, stats=state, variant="O5", deferred={},
    )
    cursor = count(max(state["next_var"], max(var_info, default=0) + 1))
    index, times = _build_pe_time_index(placements, var_info, II)
    writers = _build_writers_by_slot(placements, var_info)
    prefixes = {}

    def no_write(pe, cycle, steps):
        key = pe, cycle, steps
        if key not in prefixes:
            pred = next(cursor)
            prefixes[key] = pred
            covered = [lit for step in range(1, steps + 1)
                       for lit in writers.get((pe, (cycle + step) % II), ())]
            for writer in covered:
                yield [-pred, -writer]
            # Exact iff all writers in the circular prefix are absent.
            yield [pred, *covered]
        return prefixes[key]

    # O16 aggregates consumer supports per producer placement and prefix.
    # O15+O16 routes that aggregate through the shared exact W predicate.
    required = {}
    for u, v, distance in dict.fromkeys(edges):
        for source in placements.get(u, ()):
            _, pe, cycle, _ = var_info[source]
            for dest, delay, link in _iter_source_compatible_dests(
                source, v, distance, pe, times[source], index, connections, II
            ):
                if link != 2:
                    continue
                for step in range(1, delay):
                    prefix = None
                    if variant in ("O15", "O15+O16"):
                        prefix = yield from no_write(pe, cycle, step)
                    if variant == "O15":
                        yield [-source, -dest, prefix]
                    else:
                        key = source, step
                        if key not in required:
                            required[key] = next(cursor)
                        guard = required[key]
                        # Every selected support activates Required. O16
                        # expands the prefix to slot guards; the combined form
                        # uses O15's shared exact prefix predicate.
                        yield [-source, -dest, guard]
                        if variant == "O16":
                            for writer in writers.get((pe, (cycle + step) % II), ()):
                                yield [-guard, -source, -writer]
                        else:
                            yield [-guard, -source, prefix]
    if stats is not None:
        stats.update(state)
        stats["next_var"] = next(cursor)


def solve_o15_o16_min_ii(nodes, edges, connections, register_count=None, *, variant, **kwargs):
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, policy_override="always_eager",
        eager_c3_generator=partial(iter_o15_o16_c3_clauses, variant=variant), **kwargs,
    )
