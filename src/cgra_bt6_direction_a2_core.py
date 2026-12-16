"""Exact minimum-II search with inclusion-minimal temporal Benders cuts."""

from contextlib import ExitStack, contextmanager
from math import isfinite
import pickle
import subprocess
import sys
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


def _minimal_core(spatial, deadline, cap=None):
    # A missing assumption core denotes an unconditional UNSAT formula in Glucose.
    core = spatial.get_core()
    if core is None:
        if _solve(spatial, deadline):
            raise _Unresolved("MISSING_ASSUMPTION_CORE")
        return []
    for index, lit in enumerate(core[:]):
        if cap is not None and index >= cap:
            break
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


def _o6_at_ii(nodes, edges, links, register_count, ii, seconds):
    # O6 has no native wall-time argument; isolate it so the remaining budget is hard.
    code = ("import pickle,sys; from src.cgra_compact_o456 import solve_compact_min_ii; "
            "a=pickle.loads(sys.stdin.buffer.read()); "
            "r=solve_compact_min_ii(*a[:4],variant='O6',min_ii=a[4],max_ii=a[4]); "
            "sys.stdout.buffer.write(pickle.dumps(r))")
    payload = pickle.dumps((nodes, edges, links, register_count, ii))
    try:
        proc = subprocess.run([sys.executable, "-c", code], input=payload,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=seconds, check=True)
        return pickle.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return {"status": STATUS_UNKNOWN, "minimum_ii": None, "mapping": None,
                "unresolved_ii": ii, "reason": "O6_FALLBACK_TIMEOUT"}


def solve_a2_min_ii(nodes, edges, links, register_count=None, min_ii=1,
                   max_ii=30, wall_timeout=10.0, ra_timeout=5.0, *,
                   core_mode="raw", core_minimization_cap=8,
                   decomposition_timeout=None, max_decomposition_iterations=None):
    """Return the least feasible II in range, or an unresolved/exhausted status."""
    if core_mode not in ("raw", "budgeted", "mus"):
        raise ValueError("core_mode must be raw, budgeted, or mus")
    if type(core_minimization_cap) is not int or core_minimization_cap < 0:
        raise ValueError("core_minimization_cap must be a non-negative integer")
    if decomposition_timeout is not None and (not isfinite(decomposition_timeout) or decomposition_timeout < 0):
        raise ValueError("decomposition_timeout must be finite and non-negative")
    if (max_decomposition_iterations is not None and
            (type(max_decomposition_iterations) is not int or max_decomposition_iterations < 0)):
        raise ValueError("max_decomposition_iterations must be a non-negative integer")
    return _search(nodes, edges, links, register_count, min_ii, max_ii,
                   wall_timeout, ra_timeout, core_mode=core_mode,
                   core_minimization_cap=core_minimization_cap,
                   decomposition_timeout=decomposition_timeout,
                   max_decomposition_iterations=max_decomposition_iterations)


def _search(nodes, edges, links, register_count, min_ii, max_ii,
            wall_timeout, ra_timeout, *, core_mode="raw", core_minimization_cap=8,
            decomposition_timeout=None, max_decomposition_iterations=None):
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
    decomposition_deadline = (deadline if decomposition_timeout is None else
                               min(deadline, perf_counter() + decomposition_timeout))
    profile = dict.fromkeys(("master", "spatial", "core", "ra"), 0.0)
    stats = {"phase_seconds": profile, "temporal_checks": 0, "ra_checks": 0,
             "ra_cuts": 0, "nogood_sizes": {}, "raw_core_sizes": {}}
    stats.update(core_mode=core_mode, core_minimization_cap=core_minimization_cap,
                 decomposition_iterations=0, o6_fallback_calls=0,
                 fanout_capacity_prunes=0)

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
            # A source consumes one local PE slot; its distinct sinks fit in
            # at most II-1 local slots plus degree*II routed slots.
            max_degree = max((len(v - {u}) for u, v in context.connections.items()), default=0)
            max_fanout = max((len({v for a, v, _ in context.edges if a == u and v != u})
                              for u in context.nodes), default=0)
            with ExitStack() as solvers:
                with phase("master"):
                    master, time_lits = _master_assignments(context, domains, ii)
                    if max_fanout > ii * (max_degree + 1) - 1:
                        master.add_clause([])
                        stats["fanout_capacity_prunes"] += 1
                    solvers.enter_context(master)
                with phase("spatial"):
                    spatial = solvers.enter_context(Solver(name="g3"))
                    info, offset = _load_spatial(
                        spatial, context, domains, horizon, ii, time_lits, deadline,
                    )
                while True:
                    if perf_counter() >= decomposition_deadline or (
                            max_decomposition_iterations is not None and
                            stats["decomposition_iterations"] >= max_decomposition_iterations):
                        raise _Unresolved("DECOMPOSITION_BUDGET")
                    with phase("master"):
                        if not _solve(master, deadline):
                            break
                        model = set(master.get_model())
                        assumptions = [offset + lit for times in time_lits.values()
                                       for lit in times.values() if lit in model]
                        stats["temporal_checks"] += 1
                        stats["decomposition_iterations"] += 1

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
                        if raw_core is None:
                            # UNSAT without assumptions proves this II infeasible.
                            core = []
                        elif core_mode == "raw":
                            core = raw_core
                        elif core_mode == "mus":
                            core = _minimal_core(spatial, deadline)
                        else:
                            core = _minimal_core(spatial, min(deadline, decomposition_deadline),
                                                 core_minimization_cap)
                        for key, size in (("raw_core_sizes", raw_size), ("nogood_sizes", len(core))):
                            histogram = stats[key]
                            histogram[size] = histogram.get(size, 0) + 1
                        master.add_clause([offset - lit for lit in core])
    except _Unresolved as error:
        remaining = deadline - perf_counter()
        if remaining > 0 and ii <= max_ii:
            stats["o6_fallback_calls"] += 1
            result = _o6_at_ii(nodes, edges, links, register_count, ii, remaining)
            stats["o6_fallback_status"] = result.get("status")
            if result.get("status") == STATUS_PROVEN_FEASIBLE:
                result.update(stats)
                result["fallback_ii"] = ii
                return result
            # An exact same-II UNSAT result closes this II. Continue exact O6
            # from the next II so the minimum remains proved.
            if result.get("status") == SEARCH_LIMIT_REACHED and ii < max_ii:
                remaining = deadline - perf_counter()
                if remaining > 0:
                    # Keep each subsequent candidate bounded by the time left.
                    tail = dict(status=SEARCH_LIMIT_REACHED, minimum_ii=None, mapping=None)
                    for next_ii in range(ii + 1, max_ii + 1):
                        tail = _o6_at_ii(nodes, edges, links, register_count,
                                          next_ii, deadline - perf_counter())
                        if tail.get("status") != SEARCH_LIMIT_REACHED:
                            break
                        if perf_counter() >= deadline:
                            break
                    tail.update(stats)
                    tail["fallback_ii"] = ii
                    return tail
            if result.get("status") == SEARCH_LIMIT_REACHED:
                result.update(stats)
                result["fallback_ii"] = ii
                return result
            result.update(stats)
            result.setdefault("unresolved_ii", ii)
            result.setdefault("reason", str(error))
            return result
        return dict(status=STATUS_UNKNOWN, minimum_ii=None, mapping=None,
                    unresolved_ii=ii, reason=str(error), **stats)
    return dict(status=SEARCH_LIMIT_REACHED, minimum_ii=None, mapping=None, **stats)
