import pytest

from src.cgra_corrected import build_A, build_B, calculate_distance, neighborhood_function


def test_neighborhood_same_neighbor_non_neighbor_and_direction():
    var_info = {
        1: ("s", 0, 0, 0), 2: ("same", 0, 1, 0),
        3: ("neighbor", 1, 1, 0), 4: ("far", 2, 1, 0),
    }
    connections = {0: {0, 1}, 1: {1}, 2: {2}}
    assert neighborhood_function(1, 2, var_info, connections) == 1
    assert neighborhood_function(1, 3, var_info, connections) == 2
    assert neighborhood_function(3, 1, var_info, connections) == 0
    assert neighborhood_function(1, 4, var_info, connections) == 0
    pairs = [(1, 2), (1, 3), (1, 4)]
    assert build_A(pairs, var_info, connections) == [(1, 2), (1, 3)]
    assert build_B(pairs, var_info, connections) == [(1, 2)]


@pytest.mark.parametrize(
    "II,cs,cd,expected", [(5, 3, 1, 3), (5, 1, 2, 1), (5, 2, 2, 0), (1, 0, 0, 0)]
)
def test_eq10_is_modulo_distance_not_always_real_delay(II, cs, cd, expected):
    var_info = {1: ("s", 0, cs, 0), 2: ("d", 1, cd, 0)}
    assert calculate_distance(1, 2, var_info, II) == expected


def test_zero_modulo_distance_can_represent_one_full_period():
    II = 4
    var_info = {1: ("s", 0, 2, 1), 2: ("d", 1, 2, 0)}
    assert calculate_distance(1, 2, var_info, II) == 0
    assert (1 - 0) * II + 2 - 2 == II
