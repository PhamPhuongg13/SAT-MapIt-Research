"""Existence-complete fixed-II mapper under the verified Stage-2 model.

The mapper intentionally uses a conservative finite domain.  It does not
search for a minimum II and does not perform register allocation or routing.
"""

from collections import deque

from pysat.solvers import Solver

from src.cgra_verified import inverse_fold
from src.minimum_ii_domain import build_offset_problem, select_time_domain
from src.fixed_ii_reference import validate_mapping


LEGACY_DOMAIN_PLACEMENTS = 20_000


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


def build_fixed_ii_problem(nodes, edges, connections, II, *, domain_policy="legacy",
                           c3_encoding="v1", propagation="none"):
    """Build a finite-domain CNF. The A0 default is the original complete domain."""
    nodes = tuple(nodes)
    edges = tuple(edges)
    legacy_horizon = sufficient_horizon(nodes, edges, II)
    selected, domains, horizon = select_time_domain(
        nodes, edges, II, len(nodes) * len(connections), legacy_horizon,
        LEGACY_DOMAIN_PLACEMENTS, domain_policy,
    )
    if domains is None:
        domains = {node: (0, horizon) for node in nodes}
    problem = build_offset_problem(
        nodes, edges, connections, II, domains, horizon, c3_encoding=c3_encoding,
        propagation=propagation,
    )
    problem["domain"] = selected
    return problem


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


def solve_fixed_ii(nodes, edges, connections, II, solver_name="g3", *,
                   domain_policy="legacy", c3_encoding="v1", propagation="none"):
    """Solve exactly one fixed II and independently validate any witness."""
    nodes = tuple(nodes)
    edges = tuple(edges)
    problem = build_fixed_ii_problem(
        nodes, edges, connections, II, domain_policy=domain_policy, c3_encoding=c3_encoding,
        propagation=propagation,
    )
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
