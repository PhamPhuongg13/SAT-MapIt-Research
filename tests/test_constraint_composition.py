import itertools

from pysat.solvers import Solver

from src.cgra_verified import encode_C1, encode_C2, encode_C3
from tests.reference_oracle import mapping_semantics


def fixed_mapping_satisfiable(clauses, mapping_vars, selected):
    assumptions = [v if v in selected else -v for v in mapping_vars]
    with Solver(name="glucose3", bootstrap_with=clauses) as solver:
        return solver.solve(assumptions=assumptions)


def test_full_formula_matches_independent_oracle_on_small_domain():
    II, H = 2, 2
    nodes = ["s", "d", "z"]
    var_info = {}
    next_var = 1
    for node in nodes:
        for pe in range(2):
            for cycle in range(II):
                var_info[next_var] = (node, pe, cycle, 0)
                next_var += 1
    L = {node: [v for v, item in var_info.items() if item[0] == node] for node in nodes}
    edges = [("s", "d", 0)]
    connections = {0: {0, 1}, 1: {0, 1}}
    c1, aux = encode_C1(L, next_var)
    c2 = encode_C2(L, var_info, II, nodes)
    c3, _ = encode_C3(L, var_info, edges, connections, II, aux)
    clauses = c1 + c2 + c3
    checked = 0
    for choices in itertools.product(*(L[node] for node in nodes)):
        selected = set(choices)
        expected = mapping_semantics(selected, L, var_info, edges, connections, II, H)
        actual = fixed_mapping_satisfiable(clauses, var_info, selected)
        assert actual == expected, (choices, expected, actual)
        checked += 1
    assert checked == 64
