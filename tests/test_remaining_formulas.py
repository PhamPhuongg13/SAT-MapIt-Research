from pysat.solvers import Solver

from src.cgra_verified import (
    build_A,
    build_B,
    build_candidate_pairs,
    dependency_class,
    encode_C1,
    encode_C2,
    encode_C3,
    folded_dependency_delay,
    neighborhood_function,
)
from tests.reference_oracle import connectivity_sets


def solve_fixed(var_info, L, edges, connections, II, nodes):
    next_var = max(var_info) + 1
    c1, next_var = encode_C1(L, next_var)
    c2 = encode_C2(L, var_info, II, nodes)
    c3, _ = encode_C3(L, var_info, edges, connections, II, next_var)
    with Solver(name="glucose3", bootstrap_with=c1 + c2 + c3) as solver:
        return solver.solve()


def test_same_pe_classification_does_not_require_topology_self_loop():
    var_info = {1: ("s", 0, 0, 0), 2: ("d", 0, 1, 0)}
    connections = {0: set()}
    assert neighborhood_function(1, 2, var_info, connections) == 1
    assert build_A([(1, 2)], var_info, connections) == [(1, 2)]
    assert build_B([(1, 2)], var_info, connections) == [(1, 2)]


def test_temporal_candidate_A_B_definitions_match_independent_oracle():
    II, H = 3, 3
    var_info = {
        1: ("s", 0, 2, 1),
        2: ("s", 1, 0, 0),
        3: ("d", 0, 0, 0),
        4: ("d", 2, 1, 0),
    }
    L = {"s": [1, 2], "d": [3, 4]}
    edge = ("s", "d", 0)
    connections = {0: {2}, 1: set(), 2: set()}
    candidates, expected_A, expected_B = connectivity_sets(
        edge, L, var_info, connections, II, H
    )
    actual_candidates = build_candidate_pairs(edge, L, var_info)
    assert actual_candidates == candidates
    assert build_A(actual_candidates, var_info, connections) == expected_A
    assert build_B(actual_candidates, var_info, connections) == expected_B


def test_true_delay_and_modulo_residue_are_distinguished():
    II = 4
    var_info = {1: ("s", 0, 2, 1), 2: ("d", 1, 2, 0)}
    assert (var_info[2][2] - var_info[1][2]) % II == 0
    assert folded_dependency_delay(1, 2, var_info, 0, II) == II
    assert dependency_class(II) == "zeta"


def test_gamma_classification_and_self_loop_at_II_one():
    var_info = {1: ("x", 0, 0, 0)}
    assert folded_dependency_delay(1, 1, var_info, 1, II=1) == 1
    assert dependency_class(1) == "gamma"
    assert solve_fixed(
        var_info, {"x": [1]}, [("x", "x", 1)], {0: set()}, 1, ["x"]
    )


def test_distinct_nodes_same_pe_same_cycle_are_rejected_by_C2():
    var_info = {1: ("s", 0, 0, 0), 2: ("d", 0, 0, 0)}
    L = {"s": [1], "d": [2]}
    c1, next_var = encode_C1(L, 3)
    c2 = encode_C2(L, var_info, 1, ["s", "d"])
    with Solver(name="glucose3", bootstrap_with=c1 + c2) as solver:
        assert not solver.solve()


def test_eq14_same_pe_internal_storage_without_C2_conflict():
    # Delay 2, same PE, distinct cycles; an intervening operation is allowed in
    # the register-oblivious model because zeta1 can retain the value internally.
    var_info = {
        1: ("s", 0, 0, 0),
        2: ("d", 0, 2, 0),
        3: ("z", 0, 1, 0),
    }
    assert solve_fixed(
        var_info,
        {"s": [1], "d": [2], "z": [3]},
        [("s", "d", 0)],
        {0: set()},
        3,
        ["s", "d", "z"],
    )
