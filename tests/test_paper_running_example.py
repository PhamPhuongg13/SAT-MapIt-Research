from pysat.solvers import Solver

from src.cgra_verified import (
    build_ASAP_ALAP,
    build_KMS,
    build_L,
    build_MS,
    build_var_info,
    encode_C1,
    encode_C2,
    encode_C3,
    inverse_fold,
)
from src.fixed_ii_reference import validate_mapping


NODES = list(range(1, 12))
EDGES = [
    (1, 10, 0), (10, 11, 0), (10, 1, 1),
    (3, 7, 0), (3, 5, 0), (5, 6, 0), (4, 6, 0),
    (7, 8, 0), (6, 8, 0), (8, 9, 0), (2, 9, 0),
    (7, 3, 1), (6, 4, 1), (9, 2, 1),
]
ASAP = {1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 2, 7: 1, 8: 3, 9: 4, 10: 1, 11: 2}
ALAP = {1: 2, 2: 3, 3: 0, 4: 1, 5: 1, 6: 2, 7: 2, 8: 3, 9: 4, 10: 3, 11: 4}

# Literal list printed at the end of Section 4.2.
PAPER_FOLDED = {
    11: (1, 0, 0), 6: (2, 0, 0), 7: (3, 0, 0),
    2: (0, 1, 0), 1: (1, 1, 1), 8: (2, 1, 0), 3: (3, 1, 1),
    9: (0, 2, 0), 10: (1, 2, 1), 4: (2, 2, 1), 5: (3, 2, 1),
}

PAPER_KMS = {
    1: {(0, 0), (1, 1), (2, 1)},
    2: {(0, 0), (1, 0), (1, 1), (2, 1)},
    3: {(1, 1)},
    4: {(1, 1), (2, 1)},
    5: {(2, 1)},
    6: {(0, 0)},
    7: {(0, 0), (2, 1)},
    8: {(1, 0)},
    9: {(2, 0)},
    10: {(0, 0), (1, 0), (2, 1)},
    11: {(0, 0), (1, 0), (2, 0)},
}


def test_table_1_and_table_2_reverse_folding():
    ms = {node: list(range(ASAP[node], ALAP[node] + 1)) for node in NODES}
    table2 = {
        node: {((time - 5) % 3, (4 - time) // 3) for time in times}
        for node, times in ms.items()
    }
    assert table2[3] == {(1, 1)}
    assert table2[11] == {(0, 0), (1, 0), (2, 0)}
    for node, points in table2.items():
        assert {inverse_fold(c, it, 3, 5) for c, it in points} == set(ms[node])


def test_paper_assignment_decodes_matches_figure_and_is_valid():
    mapping = {
        node: (pe, inverse_fold(cycle, iteration, 3, 5))
        for node, (pe, cycle, iteration) in PAPER_FOLDED.items()
    }
    assert mapping == {
        1: (1, 0), 2: (0, 3), 3: (3, 0), 4: (2, 1), 5: (3, 1),
        6: (2, 2), 7: (3, 2), 8: (2, 3), 9: (0, 4),
        10: (1, 1), 11: (1, 2),
    }
    connections = {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}}
    assert validate_mapping(NODES, EDGES, connections, 3, mapping) == (True, [])


def test_paper_assignment_is_accepted_by_verified_constraints():
    var_info = {
        variable: (node, pe, cycle, iteration)
        for variable, (node, (pe, cycle, iteration)) in enumerate(PAPER_FOLDED.items(), 1)
    }
    L = {node: [variable] for variable, (node, _, _, _) in var_info.items()}
    connections = {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}}
    clauses, next_var = encode_C1(L, len(var_info) + 1)
    clauses += encode_C2(L, var_info, 3, NODES)
    c3, _ = encode_C3(L, var_info, EDGES, connections, 3, next_var)
    with Solver(name="g3", bootstrap_with=clauses + c3) as solver:
        assert solver.solve()


def test_implementation_pipeline_reproduces_full_tables_and_accepts_paper_assignment():
    latency = {node: 1 for node in NODES}
    connections = {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}}
    asap, alap = build_ASAP_ALAP(NODES, EDGES, latency, T=5)
    assert asap == ASAP
    assert alap == ALAP
    ms, horizon = build_MS(NODES, asap, alap)
    assert horizon == 5
    assert ms == {node: list(range(ASAP[node], ALAP[node] + 1)) for node in NODES}
    assert {node: set(points) for node, points in build_KMS(ms, 3, horizon).items()} == PAPER_KMS

    var_info = build_var_info(NODES, EDGES, latency, connections, II=3, T=5)
    L = build_L(var_info, NODES)
    selected = set()
    for node, (pe, cycle, iteration) in PAPER_FOLDED.items():
        matches = [
            variable for variable in L[node]
            if var_info[variable] == (node, pe, cycle, iteration)
        ]
        assert len(matches) == 1
        selected.add(matches[0])

    next_var = max(var_info) + 1
    clauses, next_var = encode_C1(L, next_var)
    clauses += encode_C2(L, var_info, 3, NODES)
    c3, _ = encode_C3(L, var_info, EDGES, connections, 3, next_var)
    assumptions = [
        variable if variable in selected else -variable for variable in var_info
    ]
    with Solver(name="g3", bootstrap_with=clauses + c3) as solver:
        assert solver.solve(assumptions=assumptions)

    mapping = {
        node: (pe, inverse_fold(cycle, iteration, 3, horizon))
        for node, (pe, cycle, iteration) in PAPER_FOLDED.items()
    }
    assert validate_mapping(NODES, EDGES, connections, 3, mapping) == (True, [])
