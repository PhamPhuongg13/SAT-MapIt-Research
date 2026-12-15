"""Certified conflict cuts for the default M_abstract register model."""

from collections import defaultdict
from itertools import product
from time import perf_counter

from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED, _check_int, _checked_connections, _checked_graph,
    build_blocking_clause, compute_mii,
)
from src.cgra_search_stage6 import extract_ra_conflict_clause, solve_fixed_ii_lazy_ra_cuts
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    color_interference_graph,
    compute_dependency_delay,
    intermediate_cycles,
)

RA_MODES = ("RA-0", "RA-1", "RA-2")


def iter_zero_register_clauses(var_info, edges, ii):
    """Forbid a same-PE edge and a writer strictly inside its lifetime."""
    placements = defaultdict(list)
    writers = defaultdict(list)
    for lit, (node, pe, cycle, iteration) in var_info.items():
        placements[node, pe].append((lit, cycle, iteration))
        writers[pe, cycle].append((node, lit))

    pes = sorted({pe for pe, _ in writers})
    seen = set()
    for u, v, distance in edges:
        for pe in pes:
            for src, dst in product(placements[u, pe], placements[v, pe]):
                a, start, _ = src
                b, _, _ = dst
                if u == v and a != b:
                    continue
                delta = compute_dependency_delay((pe, *src[1:]), (pe, *dst[1:]), distance, ii)
                if not 1 < delta <= ii:
                    continue
                for cycle in intermediate_cycles(start, delta, ii):
                    for node, writer in writers[pe, cycle]:
                        if node in (u, v):
                            continue
                        clause = tuple(sorted({-a, -b, -writer}))
                        if clause not in seen:
                            seen.add(clause)
                            yield list(clause)


def extract_ra_cut(mode, mapping, var_info, edges, ii, register_count, allocation, selected,
                   *, core_timeout_seconds=None):
    """Block a full mapping, G05 neighborhood, or certified producer core."""
    if mode not in RA_MODES:
        raise ValueError(f"unknown RA mode: {mode}")
    if (allocation.get("model") != "M_abstract"
            or allocation.get("status") != STATUS_PROVEN_INFEASIBLE
            or allocation.get("proven_infeasible") is not True):
        return None
    if mode == "RA-0":
        return build_blocking_clause(selected)
    if mode == "RA-1":
        return extract_ra_conflict_clause(
            mapping, var_info, edges, ii, allocation, selected_literals=selected,
        )

    pe = allocation["failed_pe"]
    graph = allocation["graphs"][pe]
    ranges = allocation["live_ranges"][pe]
    kernel = allocation["kernel"]
    chosen = {var_info[lit][0]: lit for lit in selected}
    core = set(graph)
    for node in graph:
        trial = core - {node}
        induced = {u: graph[u] & trial for u in graph if u in trial}
        status = color_interference_graph(induced, register_count, core_timeout_seconds)["status"]
        if status == STATUS_PROVEN_INFEASIBLE:
            core = trial
        elif status != STATUS_PROVEN_FEASIBLE:
            return None

    # Endpoints and one writer reproduce each core producer's longest range.
    support = set()
    for u, v, distance in edges:
        if u not in core:
            continue
        _, _, start, source_iter = var_info[chosen[u]]
        _, dest_pe, end, dest_iter = var_info[chosen[v]]
        delta = compute_dependency_delay(
            (pe, start, source_iter), (dest_pe, end, dest_iter), distance, ii,
        )
        if dest_pe != pe or (start, start + delta) != ranges[u]:
            continue
        for cycle in intermediate_cycles(start, delta, ii):
            writer = kernel[cycle].get(pe)
            if writer is not None:
                support.update((chosen[u], chosen[v], chosen[writer]))
                core.remove(u)
                break
    if core:
        raise AssertionError("missing support for certified RA live range")
    return [-lit for lit in selected if lit in support]


def solve_minimum_ii_o10(nodes, edges, connections, register_count, *, mode="RA-2",
                         max_ii, zero_register_constraints=True, ra_timeout_seconds=None):
    """Scan ascending II and stop at the first witness or unresolved decision."""
    if mode not in RA_MODES:
        raise ValueError(f"unknown RA mode: {mode}")
    _check_int(max_ii, 1, "max_ii")
    _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    started = perf_counter()
    connections = _checked_connections(connections)
    lower = compute_mii(nodes, edges, len(connections), recurrence_method="scc")
    attempts = []

    def cut(mapping, var_info, edges, ii, allocation, selected):
        return extract_ra_cut(
            mode, mapping, var_info, edges, ii, register_count, allocation, selected,
            core_timeout_seconds=ra_timeout_seconds,
        )

    for ii in range(lower, max_ii + 1):
        attempt = solve_fixed_ii_lazy_ra_cuts(
            nodes, edges, connections, ii, register_count,
            conflict_cut=cut,
            extra_clauses=(
                iter_zero_register_clauses if register_count == 0 and zero_register_constraints
                else None
            ),
            ra_timeout_seconds=ra_timeout_seconds,
        )
        attempts.append(attempt)
        if attempt["status"] != STATUS_PROVEN_INFEASIBLE:
            break
    last = attempts[-1] if attempts else {"status": STATUS_PROVEN_INFEASIBLE}
    status = last["status"]
    if status == STATUS_PROVEN_INFEASIBLE:
        status = SEARCH_LIMIT_REACHED
    return {
        "status": status,
        "mapping": last.get("mapping"),
        "register_allocation": last.get("register_allocation"),
        "minimum_ii": last["II"] if last["status"] == STATUS_PROVEN_FEASIBLE else None,
        "attempts": attempts,
        "min_ii_time_seconds": perf_counter() - started,
    }
