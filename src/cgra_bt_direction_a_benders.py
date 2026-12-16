"""Exact minimum-II search with inclusion-minimal temporal Benders cuts."""

from contextlib import ExitStack, contextmanager
from math import isfinite
from threading import Timer
from time import perf_counter

from pysat.solvers import Solver

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_domain_stage6 import build_sparse_placements, tight_offset_time_domains
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_exact_search_marathon import _context, _master_assignments
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED, compute_res_ii, get_selected_literals
from src.cgra_search_stage6 import extract_ra_conflict_clause
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_UNKNOWN,
    register_allocation,
)


class _Unresolved(Exception):
    pass


def _remaining(deadline):
    remaining = deadline - perf_counter()
    if remaining <= 0:
        raise _Unresolved("WALL_TIMEOUT")
    return remaining


def _solve(solver, deadline, assumptions=()):
    timer = Timer(_remaining(deadline), solver.interrupt)
    timer.start()
    try:
        sat = solver.solve_limited(assumptions=list(assumptions), expect_interrupt=True)
    finally:
        timer.cancel()
        timer.join()
        solver.clear_interrupt()
    _remaining(deadline)
    if sat is None:
        raise _Unresolved("SAT_UNKNOWN")
    return sat


def _minimal_core(spatial, deadline):
    # A missing assumption core denotes an unconditional UNSAT formula in Glucose.
    core = spatial.get_core()
    if core is None:
        if _solve(spatial, deadline):
            raise _Unresolved("MISSING_ASSUMPTION_CORE")
        return []
    for lit in core[:]:
        trial = [other for other in core if other != lit]
        if not _solve(spatial, deadline, trial):
            core = trial
    return core


def _load_spatial(spatial, context, domains, horizon, ii, time_lits, deadline):
    sparse = build_sparse_placements(context.nodes, domains, context.connections, ii, horizon)
    placements, info = sparse["placements"], sparse["var_info"]
    offset = max(info, default=0)
    supports = {lit: [] for times in time_lits.values() for lit in times.values()}
    for placement, (node, _, phase, iteration) in info.items():
        time = horizon + phase - (iteration + 1) * ii
        supports[time_lits[node][time]].append(placement)
    # C1 makes a positive selector sufficient to fix the node's absolute time.
    for lit, placements_at_time in supports.items():
        _remaining(deadline)
        spatial.add_clause([-(offset + lit), *placements_at_time])

    c1, c2 = {}, {}
    for clause in _iter_c1_stream(placements, offset + max(supports) + 1, "hybrid", 6, c1):
        _remaining(deadline)
        spatial.add_clause(clause)
    for clause in _iter_c2_stream(placements, info, c1["next_var"], "hybrid", 6, c2):
        _remaining(deadline)
        spatial.add_clause(clause)
    for clause in iter_compact_c3_clauses(
        placements, info, context.edges, context.connections, ii,
        c2["next_var"], mode="adaptive", variant="O6",
    ):
        _remaining(deadline)
        spatial.add_clause(clause)
    return info, offset


def solve_benders_min_ii(nodes, edges, links, register_count=None, min_ii=1,
                        max_ii=30, wall_timeout=10.0, ra_timeout=5.0):
    """Return the least feasible II in range, or an unresolved/exhausted status."""
    return _search(nodes, edges, links, register_count, min_ii, max_ii,
                   wall_timeout, ra_timeout)


def _search(nodes, edges, links, register_count, min_ii, max_ii,
            wall_timeout, ra_timeout, *, cut_mode="mus"):
    # The private cut mode keeps benchmark controls on the same encoding.
    for name, value in (("min_ii", min_ii), ("max_ii", max_ii),
                        ("register_count", register_count)):
        if name == "register_count" and value is None:
            continue
        if type(value) is not int or value < (0 if name == "register_count" else 1):
            raise ValueError(f"invalid {name}")
    for name, value in (("wall_timeout", wall_timeout), ("ra_timeout", ra_timeout)):
        if type(value) not in (int, float) or not isfinite(value) or value < 0:
            raise ValueError(f"invalid {name}")

    deadline = perf_counter() + wall_timeout
    profile = dict.fromkeys(("master", "spatial", "core", "ra"), 0.0)
    stats = {"phase_seconds": profile, "temporal_checks": 0, "ra_checks": 0,
             "ra_cuts": 0, "nogood_sizes": {}, "raw_core_sizes": {}}

    @contextmanager
    def phase(name):
        started = perf_counter()
        try:
            _remaining(deadline)
            yield
            _remaining(deadline)
        finally:
            profile[name] += perf_counter() - started

    def feasible(mapping, horizon, folded, allocation):
        return dict(status=STATUS_PROVEN_FEASIBLE, minimum_ii=ii, mapping=mapping,
                    horizon=horizon, folded_mapping=folded, register_allocation=allocation,
                    **stats)

    ii = min_ii
    try:
        with phase("master"):
            context = _context(nodes, edges, links)
            ii = max(min_ii, context.recurrence_lb,
                     compute_res_ii(len(context.nodes), len(context.connections)))
        for ii in range(ii, max_ii + 1):
            if not context.nodes:
                allocation = None
                if register_count is not None:
                    with phase("ra"):
                        allocation = register_allocation({}, (), ii, register_count)
                return feasible({}, 1, {}, allocation)
            with phase("master"):
                domains, horizon, _ = tight_offset_time_domains(context.nodes, context.edges, ii)
            if domains is None:
                continue
            with ExitStack() as solvers:
                with phase("master"):
                    master, time_lits = _master_assignments(context, domains, ii)
                    solvers.enter_context(master)
                with phase("spatial"):
                    spatial = solvers.enter_context(Solver(name="g3"))
                    info, offset = _load_spatial(
                        spatial, context, domains, horizon, ii, time_lits, deadline,
                    )
                while True:
                    with phase("master"):
                        if not _solve(master, deadline):
                            break
                        model = set(master.get_model())
                        assumptions = [offset + lit for times in time_lits.values()
                                       for lit in times.values() if lit in model]
                        stats["temporal_checks"] += 1

                    while True:
                        with phase("spatial"):
                            if not _solve(spatial, deadline, assumptions):
                                break
                            chosen = get_selected_literals(spatial.get_model(), info, context.nodes)
                            mapping = decode_mapping(chosen, info, ii, horizon)
                            if not validate_mapping(context.nodes, context.edges,
                                                    context.connections, ii, mapping)[0]:
                                raise AssertionError("O6 returned an invalid mapping")
                            folded = {info[lit][0]: info[lit][1:] for lit in chosen}
                        if register_count is None:
                            return feasible(mapping, horizon, folded, None)
                        with phase("ra"):
                            stats["ra_checks"] += 1
                            allocation = register_allocation(
                                folded, context.edges, ii, register_count, nodes=context.nodes,
                                connections=context.connections,
                                timeout_seconds=min(ra_timeout, _remaining(deadline)),
                            )
                            if allocation.get("proven_feasible") is True:
                                return feasible(mapping, horizon, folded, allocation)
                            cut = extract_ra_conflict_clause(
                                mapping, info, context.edges, ii, allocation,
                                selected_literals=chosen,
                            )
                            if cut is None:
                                raise _Unresolved("RA_" + allocation["status"])
                            spatial.add_clause(cut)
                            stats["ra_cuts"] += 1

                    with phase("core"):
                        raw_core = spatial.get_core()
                        raw_size = len(raw_core or ())
                        core = assumptions if cut_mode == "full" else _minimal_core(spatial, deadline)
                        for key, size in (("raw_core_sizes", raw_size), ("nogood_sizes", len(core))):
                            histogram = stats[key]
                            histogram[size] = histogram.get(size, 0) + 1
                        master.add_clause([offset - lit for lit in core])
    except _Unresolved as error:
        return dict(status=STATUS_UNKNOWN, minimum_ii=None, mapping=None,
                    unresolved_ii=ii, reason=str(error), **stats)
    return dict(status=SEARCH_LIMIT_REACHED, minimum_ii=None, mapping=None, **stats)
