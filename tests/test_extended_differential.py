"""Extended fixed-domain soundness/completeness differential verification."""

import itertools

from pysat.solvers import Solver

from src.cgra_verified import encode_C1, encode_C2, encode_C3
from tests.reference_oracle import mapping_semantics


def make_domain(specification):
    var_info = {}
    L = {}
    variable = 1
    for node, options in specification.items():
        L[node] = []
        for pe, cycle, iteration in options:
            var_info[variable] = (node, pe, cycle, iteration)
            L[node].append(variable)
            variable += 1
    return var_info, L


def scenarios():
    ordinary_ii1 = make_domain({
        "s": [(0, 0, 1), (1, 0, 1)],
        "d": [(0, 0, 0), (1, 0, 0)],
    })
    back_ii1 = make_domain({
        "s": [(0, 0, 0), (1, 0, 0)],
        "d": [(0, 0, 0), (1, 0, 0)],
    })
    self_loop = make_domain({"x": [(0, 0, 0), (1, 0, 0)]})
    ordinary_wrap = make_domain({
        "s": [(0, 2, 1), (1, 2, 1)],
        "d": [(0, 0, 0), (1, 0, 0)],
        "z": [(0, 1, 0), (1, 1, 0)],
    })
    full_period = make_domain({
        "s": [(0, 1, 1), (1, 1, 1)],
        "d": [(0, 1, 0), (1, 1, 0)],
        "z": [(0, 2, 0), (1, 2, 0)],
    })
    back_nonwrap = make_domain({
        "s": [(0, 0, -1), (1, 0, -1)],
        "d": [(0, 2, 0), (1, 2, 0)],
        "z": [(0, 1, 0), (1, 1, 0)],
    })
    fanin_fanout = make_domain({
        "p1": [(0, 0, 0), (1, 0, 0)],
        "p2": [(1, 0, 0), (2, 0, 0)],
        "m": [(1, 1, 0), (2, 1, 0)],
        "c1": [(0, 2, 0), (1, 2, 0)],
        "c2": [(1, 2, 0), (2, 2, 0)],
    })
    return [
        ("ordinary_ii1", 1, *ordinary_ii1, [("s", "d", 0)], {0: {1}, 1: set()}),
        ("back_ii1", 1, *back_ii1, [("s", "d", 1)], {0: {1}, 1: set()}),
        ("self_loop", 1, *self_loop, [("x", "x", 1)], {0: set(), 1: set()}),
        ("ordinary_wrap", 3, *ordinary_wrap, [("s", "d", 0)], {0: {1}, 1: set()}),
        ("full_period", 3, *full_period, [("s", "d", 0)], {0: {1}, 1: {0}}),
        ("back_nonwrap", 4, *back_nonwrap, [("s", "d", 1)], {0: {1}, 1: {0}}),
        (
            "fanin_fanout",
            4,
            *fanin_fanout,
            [("p1", "m", 0), ("p2", "m", 0), ("m", "c1", 0), ("m", "c2", 0)],
            {0: {1}, 1: {2}, 2: {0}},
        ),
    ]


def fixed_satisfiable(clauses, mapping_variables, selected):
    assumptions = [
        variable if variable in selected else -variable
        for variable in mapping_variables
    ]
    with Solver(name="glucose3", bootstrap_with=clauses) as solver:
        return solver.solve(assumptions=assumptions)


def test_extended_fixed_domain_soundness_and_completeness():
    total = valid = invalid = 0
    for name, II, var_info, L, edges, connections in scenarios():
        nodes = list(L)
        next_var = max(var_info) + 1
        c1, next_var = encode_C1(L, next_var)
        c2 = encode_C2(L, var_info, II, nodes)
        c3, _ = encode_C3(L, var_info, edges, connections, II, next_var)
        clauses = c1 + c2 + c3
        scenario_valid = scenario_invalid = 0
        for choices in itertools.product(*(L[node] for node in nodes)):
            selected = set(choices)
            expected = mapping_semantics(
                selected, L, var_info, edges, connections, II, H=II
            )
            actual = fixed_satisfiable(clauses, var_info, selected)
            assert actual == expected, (name, choices, expected, actual)
            total += 1
            if expected:
                valid += 1
                scenario_valid += 1
            else:
                invalid += 1
                scenario_invalid += 1
        assert scenario_valid > 0, name
        if name != "self_loop":
            assert scenario_invalid > 0, name
    assert total == 66
    assert valid > 0 and invalid > 0
