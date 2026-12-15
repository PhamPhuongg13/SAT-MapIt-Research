from itertools import product

import pytest
from pysat.solvers import Solver

from src.cgra_encoding_stage6 import iter_factorized_c3_clauses
from src.cgra_range_support_o3 import O3_VARIANTS, iter_range_support_c3_clauses


@pytest.mark.parametrize("variant", O3_VARIANTS)
@pytest.mark.parametrize("mode", ["support", "adaptive"])
def test_primary_projection(variant, mode):
    placements = {"a": [2, 11, 19], "b": [7, 25, 39, 43], "writer": [61]}
    info = {
        2: ("a", 0, 0, -1), 11: ("a", 0, 1, -1), 19: ("a", 2, 2, -1),
        7: ("b", 1, 1, -1), 25: ("b", 1, 2, -1),
        39: ("b", 1, 0, -2), 43: ("b", 0, 2, -1),
        61: ("writer", 0, 1, -1),
        101: ("inactive", 0, 0, -1),
    }
    args = placements, info, [("a", "b", 0)], {0: [0, 1], 1: [0], 2: []}, 3
    baseline = list(iter_factorized_c3_clauses(*args, 102, mode=mode))
    stats = {}
    candidate = list(iter_range_support_c3_clauses(*args, mode=mode, variant=variant, stats=stats))
    primary = [lit for lits in placements.values() for lit in lits]
    auxiliary = {abs(lit) for clause in candidate for lit in clause} - set(primary)
    assert auxiliary == set(range(102, stats["next_var"]))
    outcomes = set()
    with Solver(bootstrap_with=baseline) as direct, Solver(bootstrap_with=candidate) as encoded:
        for signs in product((-1, 1), repeat=len(primary)):
            assignment = [sign * lit for sign, lit in zip(signs, primary)]
            expected = direct.solve(assumptions=assignment)
            outcomes.add(expected)
            assert encoded.solve(assumptions=assignment) == expected
    assert outcomes == {True, False}


@pytest.mark.parametrize("variant", O3_VARIANTS)
def test_support_predicates_are_forced_in_both_polarities(variant):
    placements = {"a": [2, 11], "b": [23, 37, 59, 83]}
    info = {lit: ("a", 0, 0, -1) for lit in placements["a"]}
    info.update({lit: ("b", 0, time % 4, -1 - time // 4)
                 for time, lit in enumerate(placements["b"], 1)})
    stats = {}
    clauses = list(iter_range_support_c3_clauses(
        placements, info, [("a", "b", 0)], {0: ()}, 4, 201,
        mode="support", variant=variant, stats=stats,
    ))
    assert stats["support_aux_vars"] == (3 if variant == "O3-C" else 1)
    assert stats["shared_predicate_reuse"] == 1
    aux = range(201, stats["next_var"])
    children = {a: next(cl[1:] for cl in clauses if cl[0] == -a) for a in aux}
    with Solver(bootstrap_with=clauses) as solver:
        for signs in product((-1, 1), repeat=4):
            assignment = [sign * lit for sign, lit in zip(signs, placements["b"])]
            values = {abs(lit): lit > 0 for lit in assignment}
            disabled_sources = [-2, -11, *assignment]
            assert solver.solve(assumptions=disabled_sources)
            for predicate in aux:
                expected = any(values[child] for child in children[predicate])
                values[predicate] = expected
                assert not solver.solve(assumptions=[
                    *disabled_sources, -predicate if expected else predicate,
                ])
            assert solver.solve(assumptions=[2, -11, *assignment]) == any(sign > 0 for sign in signs)
