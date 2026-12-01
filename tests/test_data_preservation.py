import pytest

from src.cgra_corrected import build_V as corrected_build_V
from src.cgra_original import build_V as original_build_V
from src.cgra_verified import build_V as verified_build_V
from tests.reference_oracle import intermediate_cycles_by_simulation, output_preserved


def make_var_info(II, cs, cd):
    info = {1: ("s", 0, cs, 0), 2: ("d", 1, cd, 0)}
    for cycle in range(II):
        info[3 + cycle] = (f"z{cycle}", 0, cycle, 0)
    info[3 + II] = ("other-pe", 2, (cs + 1) % II, 0)
    return info


@pytest.mark.parametrize("II", range(1, 7))
def test_corrected_V_matches_real_time_simulation_for_all_cycle_pairs(II):
    for cs in range(II):
        for cd in range(II):
            delay = (cd - cs) % II or II
            info = make_var_info(II, cs, cd)
            expected_cycles = set(intermediate_cycles_by_simulation(cs, delay, II))
            actual_cycles = {info[v][2] for v in corrected_build_V(1, 2, info, II)}
            assert actual_cycles == expected_cycles
            verified_cycles = {info[v][2] for v in verified_build_V(1, 2, info, II)}
            assert verified_cycles == expected_cycles


def test_eq17_minimal_wraparound_counterexample():
    info = make_var_info(3, 2, 1)
    assert {info[v][2] for v in original_build_V(1, 2, info, 3)} == set()
    assert {info[v][2] for v in corrected_build_V(1, 2, info, 3)} == {0}


def test_equal_source_destination_cycle_protects_full_period():
    info = make_var_info(4, 2, 2)
    assert {info[v][2] for v in corrected_build_V(1, 2, info, 4)} == {0, 1, 3}


def test_output_preservation_oracle_detects_and_ignores_overwrites():
    info = make_var_info(5, 3, 1)
    cycle_to_var = {info[v][2]: v for v in info if info[v][1] == 0 and v >= 3}
    assert not output_preserved(0, 3, 3, 5, {cycle_to_var[4]}, info)
    assert not output_preserved(0, 3, 3, 5, {cycle_to_var[0]}, info)
    assert output_preserved(0, 3, 3, 5, {cycle_to_var[2]}, info)
