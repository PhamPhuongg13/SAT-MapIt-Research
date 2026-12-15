"""O6 mapping constraints integrated with register allocation and pressure cuts."""

from collections import defaultdict
from itertools import combinations, count, product
from time import perf_counter

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_ra_core_o10 import RA_MODES, extract_ra_cut, iter_zero_register_clauses
from src.cgra_v3_research import solve_v3_adaptive_min_ii


def iter_o6_ra_clauses(placements, var_info, edges, connections, ii, next_var, *,
                       stats=None, register_count=None, static_r0=True,
                       pressure=True):
    """O6 plus static R=0 and O24 necessary per-cycle register pressure."""
    stats = stats if stats is not None else {}
    yield from iter_compact_c3_clauses(
        placements, var_info, edges, connections, ii, next_var,
        mode="adaptive", stats=stats, variant="O6",
    )
    fresh = count(stats["next_var"])
    if register_count == 0 and static_r0:
        count_static = 0
        for clause in iter_zero_register_clauses(var_info, edges, ii):
            count_static += 1
            yield clause
        stats["static_r0_clauses"] = count_static
    if not pressure or register_count not in (0, 1, 2):
        return

    by_node = defaultdict(list)
    for lit, (node, pe, cycle, iteration) in var_info.items():
        by_node[node].append((lit, pe, cycle, iteration))

    # A producer is live in a slot only when an actual same-PE edge needs an
    # IR and an intervening selected operation clobbers the output register.
    supports = defaultdict(set)
    for u, v, distance in dict.fromkeys(edges):
        for src, dst in product(by_node[u], by_node[v]):
            sl, pe, cs, its = src
            dl, dest_pe, cd, itd = dst
            if pe != dest_pe:
                continue
            delta = (its - itd + distance) * ii + cd - cs
            if not (1 < delta <= ii):
                continue
            for step in range(1, delta):
                cycle = (cs + step) % ii
                for writer_entries in by_node.values():
                    for writer, wpe, wc, _ in writer_entries:
                        if wpe == pe and wc == cycle and writer not in (sl, dl):
                            supports[u, pe, cycle].add((sl, dl, writer))

    active = defaultdict(list)
    count_pressure = 0
    for (producer, pe, cycle), guards in supports.items():
        guard_lits = []
        for literals in sorted(guards):
            guard = next(fresh)
            guard_lits.append(guard)
            for lit in literals:
                count_pressure += 1
                yield [-guard, lit]
            count_pressure += 1
            yield [-lit for lit in literals] + [guard]
        occupancy = next(fresh)
        for guard in guard_lits:
            count_pressure += 1
            yield [-guard, occupancy]
        count_pressure += 1
        yield [-occupancy, *guard_lits]
        active[pe, cycle].append(occupancy)

    width = register_count + 2
    for literals in active.values():
        for subset in combinations(sorted(set(literals)), width):
            count_pressure += 1
            yield [-lit for lit in subset]
    stats["o24_pressure_clauses"] = count_pressure
    stats["next_var"] = next(fresh)


def solve_o6_ra_min_ii(nodes, edges, connections, register_count=None, *,
                       ra_mode="RA-2", static_r0=True, pressure=True, **kwargs):
    """Run O6 with RA-0, G05 (RA-1), or certified minimal producer cuts (RA-2)."""
    if ra_mode not in RA_MODES:
        raise ValueError(f"unknown RA mode: {ra_mode}")
    stats = {"cut_count": 0, "cut_proof_seconds": 0.0}
    extra_stats = {"static_r0_clauses": 0, "o24_pressure_clauses": 0}

    def generator(placements, info, graph_edges, links, ii, next_var, *, mode, stats=None):
        yield from iter_o6_ra_clauses(
            placements, info, graph_edges, links, ii, next_var, stats=stats,
            register_count=register_count, static_r0=static_r0, pressure=pressure,
        )
        for key in extra_stats:
            extra_stats[key] += stats.get(key, 0)

    def cut(mapping, info, graph_edges, ii, registers, allocation, selected, *, horizon=None):
        start = perf_counter()
        result = extract_ra_cut(
            ra_mode, mapping, info, graph_edges, ii, registers, allocation, selected,
        )
        stats["cut_proof_seconds"] += perf_counter() - start
        if result is not None:
            stats["cut_count"] += 1
        return result

    result = solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count,
        policy_override="always_eager", eager_c3_generator=generator,
        ra_cut_callback=cut, **kwargs,
    )
    result["ra_cut_stats"] = stats
    result.update(extra_stats)
    return result
