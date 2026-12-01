import pytest
from pysat.solvers import Solver

from src import cgra_corrected, cgra_original, cgra_verified
from tests.reference_oracle import temporal_valid


def info(cs, its, cd, itd):
    return {1: ("s", 0, cs, its), 2: ("d", 1, cd, itd)}


@pytest.mark.parametrize("II", range(1, 7))
@pytest.mark.parametrize("distance", range(0, 4))
def test_verified_temporal_relation_matches_real_time_oracle(II, distance):
    H = 11
    for cs in range(II):
        for cd in range(II):
            for its in range(-3, 5):
                for itd in range(-3, 5):
                    var_info = info(cs, its, cd, itd)
                    expected = temporal_valid((0, cs, its), (1, cd, itd), distance, II, H)
                    assert cgra_verified.is_timing_valid(1, 2, var_info, distance) == expected


def test_eq6_original_false_acceptance_and_correction():
    var_info = info(cs=2, its=0, cd=0, itd=1)
    assert cgra_original.is_timing_valid(1, 2, var_info, 0)
    assert not cgra_corrected.is_timing_valid(1, 2, var_info, 0)
    assert not cgra_verified.is_timing_valid(1, 2, var_info, 0)


def test_paper_eq6_false_acceptance_uses_forward_indexing():
    II = 3
    cs, its, cd, itd = 2, 1, 0, 0
    paper_accepts = cd <= cs and its != itd
    forward_delay = (itd - its) * II + cd - cs
    assert paper_accepts
    assert forward_delay == -5


def test_eq18_reproduction_false_acceptance_after_convention_change():
    var_info = info(cs=0, its=1, cd=1, itd=0)
    assert cgra_corrected.is_timing_valid(1, 2, var_info, 1)
    assert not cgra_verified.is_timing_valid(1, 2, var_info, 1)


def test_eq18_reproduction_false_rejection_after_convention_change():
    var_info = info(cs=0, its=0, cd=1, itd=1)
    assert not cgra_corrected.is_timing_valid(1, 2, var_info, 1)
    assert cgra_verified.is_timing_valid(1, 2, var_info, 1)


def test_printed_eq18_rejects_running_example_backedge_under_paper_table2_labels():
    # Paper Table 2 / satisfying assignment: 7 -> 3, d=1.
    II = 3
    cs, its, cd, itd = 0, 0, 1, 1
    printed_eq18_accepts = (cd <= cs and its == itd) or (cd > cs and its > itd)
    reverse_delay = (its - itd + 1) * II + cd - cs
    assert reverse_delay == 1
    assert not printed_eq18_accepts
    assert cgra_verified.is_timing_valid(1, 2, info(cs, its, cd, itd), 1)


def test_eq18_formulas_are_convention_specific():
    # For c_d > c_s and d=1, forward requires it_s=it_d+1;
    # reverse requires it_s=it_d-1.
    II, cs, cd = 3, 0, 1
    forward_its, forward_itd = 1, 0
    reverse_its, reverse_itd = 0, 1
    assert (forward_itd - forward_its + 1) * II + cd - cs == 1
    assert (reverse_its - reverse_itd + 1) * II + cd - cs == 1


def test_same_cycle_and_II_one_boundaries():
    assert cgra_verified.is_timing_valid(1, 2, info(0, 1, 0, 0), 0)
    assert cgra_verified.is_timing_valid(1, 2, info(0, 0, 0, 0), 1)


def test_verified_C3_uses_corrected_eq18_relation():
    var_info = info(cs=0, its=1, cd=1, itd=0)
    L = {"s": [1], "d": [2]}
    clauses, _ = cgra_verified.encode_C3(
        L, var_info, [("s", "d", 1)], {0: {0, 1}, 1: {0, 1}}, II=3, next_var=3
    )
    with Solver(name="glucose3", bootstrap_with=clauses) as solver:
        assert not solver.solve(assumptions=[1, 2])
