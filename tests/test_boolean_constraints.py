import itertools

from pysat.solvers import Solver

from src.cgra_corrected import encode_C1, encode_C2, encode_conjunction, exactly_one


def satisfiable_with_mapping(clauses, assignment):
    assumptions = [v if value else -v for v, value in assignment.items()]
    with Solver(name="glucose3", bootstrap_with=clauses) as solver:
        return solver.solve(assumptions=assumptions)


def test_exactly_one_projection_for_empty_single_and_multiple_domains():
    for domain in ([], [1], [1, 2, 3, 4]):
        clauses, _ = exactly_one(domain, max(domain, default=0) + 1)
        for bits in itertools.product((False, True), repeat=len(domain)):
            assignment = dict(zip(domain, bits))
            assert satisfiable_with_mapping(clauses, assignment) == (sum(bits) == 1)


def test_C1_auxiliary_ranges_do_not_collide():
    L = {"a": [1, 2, 3], "b": [4, 5, 6]}
    clauses, next_var = encode_C1(L, 7)
    assert next_var == 11
    assert max(abs(lit) for clause in clauses for lit in clause) == 10


def test_C2_matches_resource_slots_including_different_iterations():
    var_info = {
        1: ("a", 0, 0, 0), 2: ("a", 1, 0, 0),
        3: ("b", 0, 0, 3), 4: ("b", 0, 1, 0),
    }
    clauses = encode_C2({"a": [1, 2], "b": [3, 4]}, var_info, 2, ["a", "b"])
    assert [-1, -3] in clauses
    assert [-2, -3] not in clauses
    assert [-1, -4] not in clauses


def test_tseitin_conjunction_projection_truth_table():
    aux, clauses, next_var = encode_conjunction([1, -2, 3], 4)
    assert (aux, next_var) == (4, 5)
    for a, b, c in itertools.product((False, True), repeat=3):
        expected = a and not b and c
        assignment = {1: a, 2: b, 3: c, 4: expected}
        assert satisfiable_with_mapping(clauses, assignment)
        assignment[4] = not expected
        assert not satisfiable_with_mapping(clauses, assignment)


def test_paper_eq4_pair_filter_has_false_acceptance():
    v1 = ("n", 0, 0, 0)
    v2 = ("n", 0, 1, 1)
    paper_compares_pair = all(a != b for a, b in zip(v1[1:], v2[1:]))
    assert not paper_compares_pair


def test_paper_eq5_missing_slot_filter_has_false_rejection():
    n = ("n", 0, 0, 0)
    m = ("m", 1, 1, 0)
    paper_forbids = n < m or m < n
    intended_conflict = n[1:3] == m[1:3]
    assert paper_forbids and not intended_conflict
