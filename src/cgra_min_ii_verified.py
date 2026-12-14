"""Exact register-aware II search under the Stage 3 M_abstract contract."""

from collections import deque
from time import perf_counter

from pysolvers import error as SatBackendError
from pysat.solvers import NoSuchSolverError, Solver

from src.cgra_c3_stage6 import C3_ENCODINGS
from src.cgra_fixed_ii_verified import (
    LEGACY_DOMAIN_PLACEMENTS, build_fixed_ii_problem, decode_mapping, sufficient_horizon,
)
from src.minimum_ii_domain import (
    DOMAIN_POLICIES, build_offset_problem, recurrence_bound_relaxation,
    recurrence_bound_scc, recurrence_cycles, select_time_domain,
)
from src.cgra_propagation_stage6 import PROPAGATION_MODES
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_CONSERVATIVE_REJECT,
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    STATUS_UNSUPPORTED,
    register_allocation,
)

SEARCH_LIMIT_REACHED = "SEARCH_LIMIT_REACHED"


# ==================================================
# 1. Input contract and lower bounds
# ==================================================


def _check_int(value, minimum, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def _checked_graph(nodes, edges):
    nodes = tuple(nodes)
    edges = tuple(tuple(edge) for edge in edges)
    successors = {node: [] for node in nodes}
    indegree = dict.fromkeys(nodes, 0)
    if len(successors) != len(nodes):
        raise ValueError("nodes must be unique")
    for source, destination, distance in edges:
        _check_int(distance, 0, "distance")
        if source not in successors or destination not in successors:
            raise ValueError("edge endpoint is not in nodes")
        if distance == 0:
            successors[source].append(destination)
            indegree[destination] += 1

    ready = deque(node for node in nodes if indegree[node] == 0)
    visited = 0
    while ready:
        node = ready.popleft()
        visited += 1
        for destination in successors[node]:
            indegree[destination] -= 1
            if indegree[destination] == 0:
                ready.append(destination)
    if visited != len(nodes):
        raise ValueError("zero-distance dependencies must form a DAG")
    return nodes, edges


def _checked_connections(connections):
    links = {pe: set(neighbors) for pe, neighbors in connections.items()}
    _check_int(len(links), 1, "PE count")
    for pe, neighbors in links.items():
        if isinstance(pe, bool) or not isinstance(pe, int):
            raise ValueError("PE identifiers must be integers")
        if neighbors - links.keys():
            raise ValueError("connection endpoint is not a PE")
    return links


def compute_res_ii(node_count, pe_count):
    """Return ceil(node_count / pe_count) with exact integer arithmetic."""
    _check_int(node_count, 0, "node_count")
    _check_int(pe_count, 1, "pe_count")
    return (node_count + pe_count - 1) // pe_count


def compute_rec_ii(nodes, edges, *, recurrence_method="cycles"):
    """Return the maximum rounded recurrence ratio for unit latencies."""
    nodes, edges = _checked_graph(nodes, edges)
    if recurrence_method == "scc":
        return recurrence_bound_scc(nodes, edges)[0]
    if recurrence_method == "relaxation":
        return recurrence_bound_relaxation(nodes, edges)
    if recurrence_method != "cycles":
        raise ValueError("unknown recurrence_method")
    cycles = recurrence_cycles(nodes, edges, dict.fromkeys(nodes, 1))
    return max(((latency + distance - 1) // distance
                for latency, distance in cycles), default=0)


def compute_rec_ii_certificate(nodes, edges):
    """Return (RecMII, ordered original edges) for a checked unit-latency graph."""
    nodes, edges = _checked_graph(nodes, edges)
    return recurrence_bound_scc(nodes, edges)


def compute_mii(nodes, edges, pe_count, *, recurrence_method="cycles"):
    nodes = tuple(nodes)
    return max(
        1, compute_res_ii(len(nodes), pe_count),
        compute_rec_ii(nodes, edges, recurrence_method=recurrence_method),
    )


# ==================================================
# 2. Project SAT models onto exactly one placement per operation
# ==================================================


def get_selected_literals(model, var_info, nodes):
    selected = [literal for literal in model if literal > 0 and literal in var_info]
    selected_nodes = {var_info[literal][0] for literal in selected}
    if selected_nodes != set(nodes) or len(selected) != len(selected_nodes):
        raise ValueError("SAT model must select exactly one placement per node")
    return selected


def build_blocking_clause(selected_literals):
    return [-literal for literal in selected_literals]


# ==================================================
# 3. Enumerate mappings at one II
# ==================================================


def solve_fixed_ii_with_ra(
    nodes, edges, connections, II, register_count, *,
    solver_name="g3", ra_timeout_seconds=None, domain_policy="v1", c3_encoding="v1",
    propagation="none",
):
    """Decide one II, or stop on an unresolved SAT or allocation result."""
    start = perf_counter()
    _check_int(II, 1, "II")
    _check_int(register_count, 0, "register_count")
    if c3_encoding not in C3_ENCODINGS:
        raise ValueError("unknown c3_encoding")
    if propagation not in PROPAGATION_MODES:
        raise ValueError("unknown propagation")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    result = {
        "status": STATUS_UNKNOWN,
        "II": II,
        "horizon": None,
        "mapping": None,
        "folded_mapping": None,
        "register_allocation": None,
        "mappings_tested": 0,
        "mappings_blocked": 0,
        "sat_time_seconds": 0.0,
        "ra_time_seconds": 0.0,
        "failure_reason": None,
    }

    try:
        legacy_horizon = sufficient_horizon(nodes, edges, II)
        placement_count = len(nodes) * len(connections)
        selected, domains, horizon = select_time_domain(
            nodes, edges, II, placement_count, legacy_horizon, LEGACY_DOMAIN_PLACEMENTS,
            domain_policy,
        )
        result["domain"] = selected
        if selected == "legacy":
            problem = build_fixed_ii_problem(
                nodes, edges, connections, II, c3_encoding=c3_encoding,
                propagation=propagation,
            )
        else:
            # Preserve the V1 direct path for every encoding on this domain.
            if II == 1 and len(nodes) <= len(connections) and placement_count > LEGACY_DOMAIN_PLACEMENTS:
                if _try_one_slot_witness(
                    result, nodes, edges, connections, register_count, domains, horizon,
                    ra_timeout_seconds,
                ):
                    result["total_time_seconds"] = perf_counter() - start
                    return result
            problem = build_offset_problem(
                nodes, edges, connections, II, domains, horizon, c3_encoding=c3_encoding,
                propagation=propagation,
            )
        result["horizon"] = problem["horizon"]
        if "pruning_counts" in problem:
            result["pruning_counts"] = problem["pruning_counts"]
        _search_mappings(result, problem, nodes, edges, connections, register_count,
                         solver_name, ra_timeout_seconds)
    except NoSuchSolverError as error:
        result.update(status=STATUS_UNSUPPORTED, failure_reason=f"SAT_BACKEND: {error}")
    except SatBackendError as error:
        result.update(status=STATUS_UNKNOWN, failure_reason=f"SAT_BACKEND: {error}")
    except (MemoryError, OverflowError, RecursionError) as error:
        result.update(status=STATUS_UNKNOWN, failure_reason=f"RESOURCE_LIMIT: {type(error).__name__}")

    result["total_time_seconds"] = perf_counter() - start
    return result


def _try_one_slot_witness(result, nodes, edges, connections, register_count, domains, horizon,
                          ra_timeout_seconds):
    mapping = {node: (pe, domains[node][0]) for node, pe in zip(nodes, connections)}
    valid, _ = validate_mapping(nodes, edges, connections, 1, mapping)
    if not valid:
        return False
    folded = {node: (pe, 0, horizon - 1 - time) for node, (pe, time) in mapping.items()}
    started = perf_counter()
    allocation = register_allocation(folded, edges, 1, register_count, nodes=nodes,
                                     connections=connections, timeout_seconds=ra_timeout_seconds)
    result["ra_time_seconds"] += perf_counter() - started
    result["mappings_tested"] += 1
    if (allocation.get("model") != "M_abstract"
            or allocation.get("status") != STATUS_PROVEN_FEASIBLE
            or allocation.get("proven_feasible") is not True):
        return False
    result.update(status=STATUS_PROVEN_FEASIBLE, horizon=horizon, mapping=mapping,
                  folded_mapping=folded, register_allocation=allocation)
    return True


def _search_mappings(result, problem, nodes, edges, connections, register_count,
                     solver_name, ra_timeout_seconds):
    II = result["II"]
    var_info = problem["var_info"]
    horizon = problem["horizon"]
    with Solver(name=solver_name, bootstrap_with=problem["clauses"]) as solver:
        while True:
            started = perf_counter()
            sat = solver.solve()
            result["sat_time_seconds"] += perf_counter() - started
            if sat is False:
                result.update(status=STATUS_PROVEN_INFEASIBLE,
                              failure_reason="FIXED_II_EXHAUSTED")
                break
            if sat is not True:
                result["failure_reason"] = "SAT_UNRESOLVED"
                break

            selected = get_selected_literals(solver.get_model(), var_info, nodes)
            mapping = decode_mapping(selected, var_info, II, horizon)
            valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
            if not valid:
                raise AssertionError(f"SAT decoder produced an invalid mapping: {reasons}")

            folded_mapping = {}
            for literal in selected:
                node, pe, cycle, iteration = var_info[literal]
                abs_pe, absolute_time = mapping[node]
                expected = (abs_pe, (absolute_time - horizon) % II,
                            (horizon - 1 - absolute_time) // II)
                if (pe, cycle, iteration) != expected:
                    raise AssertionError("folded mapping disagrees with absolute mapping")
                folded_mapping[node] = (pe, cycle, iteration)

            started = perf_counter()
            allocation = register_allocation(
                folded_mapping, edges, II, register_count, nodes=nodes,
                connections=connections, timeout_seconds=ra_timeout_seconds,
            )
            result["ra_time_seconds"] += perf_counter() - started
            result["mappings_tested"] += 1

            status = allocation.get("status")
            if allocation.get("model") != "M_abstract":
                result["failure_reason"] = "RA_MODEL_UNVERIFIED"
                break
            if status == STATUS_PROVEN_FEASIBLE and allocation.get("proven_feasible") is True:
                result.update(status=status, mapping=mapping, folded_mapping=folded_mapping,
                              register_allocation=allocation)
                break
            if status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True:
                solver.add_clause(build_blocking_clause(selected))
                result["mappings_blocked"] += 1
                continue
            if status in (STATUS_TIMEOUT, STATUS_UNKNOWN, STATUS_UNSUPPORTED,
                          STATUS_CONSERVATIVE_REJECT):
                result["status"] = status
            result["failure_reason"] = allocation.get("failure_reason") or "RA_UNRESOLVED"
            break


# ==================================================
# 4. Search II in increasing order
# ==================================================


def solve_minimum_ii(
    nodes, edges, connections, register_count, *, max_II=None,
    solver_name="g3", ra_timeout_seconds=None, recurrence_method="cycles",
    domain_policy="v1", c3_encoding="v1", propagation="none",
):
    """Return a certified minimum, the first unresolved II, or a bounded limit."""
    start = perf_counter()
    _check_int(register_count, 0, "register_count")
    if domain_policy not in DOMAIN_POLICIES:
        raise ValueError("unknown domain_policy")
    if c3_encoding not in C3_ENCODINGS:
        raise ValueError("unknown c3_encoding")
    if propagation not in PROPAGATION_MODES:
        raise ValueError("unknown propagation")
    if max_II is not None:
        _check_int(max_II, 1, "max_II")
    nodes = tuple(nodes)
    edges = tuple(tuple(edge) for edge in edges)
    connections = _checked_connections(connections)
    lower_bound = compute_mii(nodes, edges, len(connections), recurrence_method=recurrence_method)
    result = {
        "status": SEARCH_LIMIT_REACHED,
        "minimum_ii": None,
        "mapping": None,
        "folded_mapping": None,
        "register_allocation": None,
        "mII": lower_bound,
        "max_II": max_II,
        "examined_ii": [],
        "per_ii_results": {},
        "mappings_tested": 0,
        "mappings_blocked": 0,
        "sat_time_seconds": 0.0,
        "ra_time_seconds": 0.0,
        "failure_reason": "BOUNDED_RANGE_EXHAUSTED",
    }
    II = lower_bound
    while max_II is None or II <= max_II:
        fixed = solve_fixed_ii_with_ra(
            nodes, edges, connections, II, register_count,
            solver_name=solver_name, ra_timeout_seconds=ra_timeout_seconds,
            domain_policy=domain_policy, c3_encoding=c3_encoding, propagation=propagation,
        )
        result["examined_ii"].append(II)
        result["per_ii_results"][II] = fixed
        for key in ("mappings_tested", "mappings_blocked", "sat_time_seconds", "ra_time_seconds"):
            result[key] += fixed[key]

        if fixed["status"] == STATUS_PROVEN_INFEASIBLE:
            II += 1
            continue
        for key in ("status", "mapping", "folded_mapping", "register_allocation", "failure_reason"):
            result[key] = fixed[key]
        if fixed["status"] == STATUS_PROVEN_FEASIBLE:
            result["minimum_ii"] = II
        break

    result["total_time_seconds"] = perf_counter() - start
    return result


if __name__ == "__main__":
    example = solve_minimum_ii(
        ["A", "B", "X", "Y"], [("A", "B", 0), ("X", "Y", 0)],
        {0: set()}, 1, max_II=4,
    )
    print(example["status"], example["minimum_ii"], example["mapping"])
