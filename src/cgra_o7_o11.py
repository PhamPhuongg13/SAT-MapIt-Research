"""Experimental placement and occupancy encodings for V3's eager search."""

from collections import defaultdict
from functools import partial

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream, iter_amo_clauses
from src.cgra_v3_research import solve_v3_adaptive_min_ii

VARIANTS = ("O7+O6", "O11")


def iter_o7_o11_clauses(
    placements, var_info, edges, connections, II, next_var, *,
    variant, mode="adaptive", amo_mode="hybrid", stats=None, exact_occupancy=False,
):
    """Emit C1–C3 while retaining the sparse primary X decoder interface."""
    cursor = max(next_var, max(var_info, default=0) + 1)
    state = {}
    if variant == "O7+O6":
        yield from _iter_c1_stream(placements, cursor, amo_mode, 6, state)
        shared_slots = set()

        def shared_occupancy(slot, writers, occ, fresh):
            shared_slots.add(slot)
            # The final Sinz prefix covers every writer except the last.
            start = next(fresh)
            clauses, end = iter_amo_clauses(writers, start, "sequential")
            for _ in range(start + 1, end):
                next(fresh)
            yield from clauses
            yield [-(end - 1), occ]
            yield [-writers[-1], occ]
            if exact_occupancy:
                yield [-occ, *writers]

        yield from iter_compact_c3_clauses(
            placements, var_info, edges, connections, II, state["next_var"],
            mode=mode, stats=state, occupancy_encoder=shared_occupancy,
        )
        yield from _iter_c2_stream(
            placements, var_info, state["next_var"], amo_mode, 6, state,
            skip_slots=shared_slots,
        )
    elif variant == "O11":
        slot_users = defaultdict(list)
        for literals in placements.values():
            slots = {}
            quotients = {}
            # ALO over legal X pairs rules out holes in the sparse product.
            yield list(literals)
            for lit in literals:
                _, pe, cycle, iteration = var_info[lit]
                slot = pe, cycle
                if slot not in slots:
                    slots[slot] = cursor
                    slot_users[slot].append(cursor)
                    cursor += 1
                q = -iteration - 1
                if q not in quotients:
                    quotients[q] = cursor
                    cursor += 1
                yield [-lit, slots[slot]]
                yield [-lit, quotients[q]]
            for selectors in (slots, quotients):
                clauses, cursor = iter_amo_clauses(selectors.values(), cursor, amo_mode)
                yield from clauses

        for users in slot_users.values():
            clauses, cursor = iter_amo_clauses(users, cursor, amo_mode)
            yield from clauses
        yield from iter_compact_c3_clauses(
            placements, var_info, edges, connections, II, cursor, mode=mode, stats=state,
        )
    else:
        raise ValueError(f"unknown C05 variant: {variant}")

    if stats is not None:
        stats.update(state)


def solve_o7_o11_min_ii(nodes, edges, connections, register_count=None, *, variant, **kwargs):
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, policy_override="always_eager",
        eager_formula_generator=partial(iter_o7_o11_clauses, variant=variant), **kwargs,
    )
