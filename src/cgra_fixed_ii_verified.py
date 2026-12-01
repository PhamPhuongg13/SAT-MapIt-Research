"""Existence-complete fixed-II mapper under the verified Stage-2 model.

The mapper intentionally uses a conservative finite domain.  It does not
search for a minimum II and does not perform register allocation or routing.
"""

from collections import deque

from pysat.solvers import Solver

from src.cgra_verified import build_L, encode_C1, encode_C2, encode_C3, inverse_fold
from src.fixed_ii_reference import validate_mapping


def edge_relative_bound(distance, II):
    """Bound |t_d-t_s| implied by 1 <= t_d+d*II-t_s <= II."""
    if II <= 0 or distance < 0:
        raise ValueError("II must be positive and distance non-negative")
    lower = 1 - distance * II
    upper = (1 - distance) * II
    return max(abs(lower), abs(upper))


def component_tree_bounds(nodes, edges, II):
    """Return a conservative path bound for every weak component.

    A spanning-tree edge is enough to bound every node relative to a root.
    Summing all tree-edge bounds is conservative and avoids any tightness
    claim.  Self-loops constrain feasibility but do not connect new nodes.
    """
    nodes = list(nodes)
    adjacency = {node: [] for node in nodes}
    for source, destination, distance in edges:
        if source not in adjacency or destination not in adjacency:
            raise ValueError("edge endpoint is not in nodes")
        if source != destination:
            bound = edge_relative_bound(distance, II)
            adjacency[source].append((destination, bound))
            adjacency[destination].append((source, bound))

    result = []
    seen = set()
    for root in nodes:
        if root in seen:
            continue
        seen.add(root)
        queue = deque([root])
        component = []
        tree_bound = 0
        while queue:
            node = queue.popleft()
            component.append(node)
            for neighbor, bound in adjacency[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
                    tree_bound += bound
        result.append((tuple(component), tree_bound))
    return result


def sufficient_horizon(nodes, edges, II):
    """Finite existence-complete horizon for the stated fixed-II model.

    Componentwise translations by multiples of II preserve every modulo slot
    and every edge delay.  A component with tree bound B can therefore be
    translated so its root lies in [B, B+II-1], placing all nodes inside
    [0, 2B+II-1].
    """
    nodes = list(nodes)
    if not nodes:
        return 0
    bounds = component_tree_bounds(nodes, edges, II)
    return max(2 * bound + II for _, bound in bounds)


def build_complete_time_domain(nodes, edges, II):
    """Return every integer time in the proven sufficient horizon."""
    horizon = sufficient_horizon(nodes, edges, II)
    return {node: list(range(horizon)) for node in nodes}, horizon


def build_fixed_ii_problem(nodes, edges, connections, II):
    """Build the complete-domain CNF and its mapping-literal metadata."""
    nodes = list(nodes)
    time_domain, horizon = build_complete_time_domain(nodes, edges, II)
    var_info = {}
    next_var = 1
    for node in nodes:
        for pe in connections:
            for time in time_domain[node]:
                cycle = (time - horizon) % II
                iteration = (horizon - 1 - time) // II
                var_info[next_var] = (node, pe, cycle, iteration)
                next_var += 1

    L = build_L(var_info, nodes)
    clauses, next_var = encode_C1(L, next_var)
    clauses += encode_C2(L, var_info, II, nodes)
    edge_clauses, next_var = encode_C3(
        L, var_info, edges, connections, II, next_var
    )
    clauses += edge_clauses
    return {
        "clauses": clauses,
        "L": L,
        "var_info": var_info,
        "horizon": horizon,
        "next_var": next_var,
    }


def decode_mapping(model, var_info, II, horizon):
    """Project a SAT model onto mapping variables and recover absolute time."""
    selected = set(model).intersection(var_info)
    mapping = {}
    for variable in selected:
        node, pe, cycle, iteration = var_info[variable]
        if node in mapping:
            raise ValueError("model selects more than one literal for a node")
        mapping[node] = (pe, inverse_fold(cycle, iteration, II, horizon))
    return mapping


def solve_fixed_ii(nodes, edges, connections, II, solver_name="g3"):
    """Solve exactly one fixed II and independently validate any witness."""
    problem = build_fixed_ii_problem(nodes, edges, connections, II)
    with Solver(name=solver_name, bootstrap_with=problem["clauses"]) as solver:
        if not solver.solve():
            return {"sat": False, "mapping": None, **problem}
        mapping = decode_mapping(
            solver.get_model(), problem["var_info"], II, problem["horizon"]
        )
    valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not valid:
        raise AssertionError(f"SAT decoder produced an invalid mapping: {reasons}")
    return {"sat": True, "mapping": mapping, "validation": reasons, **problem}
