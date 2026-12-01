from pysat.solvers import Solver

from src import cgra_original, cgra_verified
from src.cgra_fixed_ii_verified import component_tree_bounds, sufficient_horizon
from src.fixed_ii_reference import exhaustive_witness, validate_mapping


NODES = ["A", "B", "C", "D", "E"]
EDGES = [("A", node, 0) for node in NODES[1:]]
CONNECTIONS = {0: {1, 2}, 1: {0}, 2: {0}}
WITNESS = {"A": (0, 0), "B": (1, 1), "C": (2, 1), "D": (1, 2), "E": (2, 2)}


def solve_reproduction(module, deadline):
    latency = {node: 1 for node in NODES}
    var_info = module.build_var_info(NODES, EDGES, latency, CONNECTIONS, 2, deadline)
    L = module.build_L(var_info, NODES)
    next_var = max(var_info, default=0) + 1
    c1, next_var = module.encode_C1(L, next_var)
    c2 = module.encode_C2(L, var_info, 2, NODES)
    c3, _ = module.encode_C3(L, var_info, EDGES, CONNECTIONS, 2, next_var)
    with Solver(name="g3", bootstrap_with=c1 + c2 + c3) as solver:
        return solver.solve()


def test_mandatory_counterexample_is_valid_and_minimal_horizons_differ():
    assert validate_mapping(NODES, EDGES, CONNECTIONS, 2, WITNESS) == (True, [])
    assert exhaustive_witness(NODES, EDGES, CONNECTIONS, 2, horizon=2) is None
    assert exhaustive_witness(NODES, EDGES, CONNECTIONS, 2, horizon=3) is not None


def test_critical_path_kms_is_false_unsat_in_both_reproductions():
    assert not solve_reproduction(cgra_original, deadline=2)
    assert not solve_reproduction(cgra_verified, deadline=2)


def test_conservative_horizon_contains_a_normalized_representative():
    assert component_tree_bounds(NODES, EDGES, 2) == [(tuple(NODES), 8)]
    assert sufficient_horizon(NODES, EDGES, 2) == 18
    assert max(time for _, time in WITNESS.values()) < sufficient_horizon(NODES, EDGES, 2)


def test_componentwise_multiple_of_ii_translation_preserves_semantics():
    nodes = ["a", "b", "x", "y"]
    edges = [("a", "b", 0), ("x", "y", 0)]
    connections = {0: {1}, 1: {0}}
    mapping = {"a": (0, 0), "b": (1, 1), "x": (1, 0), "y": (0, 1)}
    shifted = {"a": (0, 4), "b": (1, 5), "x": (1, -2), "y": (0, -1)}
    assert validate_mapping(nodes, edges, connections, 2, mapping)[0]
    assert validate_mapping(nodes, edges, connections, 2, shifted)[0]
