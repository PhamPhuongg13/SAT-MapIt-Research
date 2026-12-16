"""Direction E differential and router checks."""

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_e import solve_direction_e_min_ii


def test_direction_e_matches_oracle_on_hub_and_multi_hub_cases():
    cases = [
        ([0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: {1}, 1: {0}}),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (2, 3, 0)], {0: {1}, 1: {0}}),
        ([0, 1], [(0, 0, 1), (0, 1, 0)], {0: {1}, 1: {0}}),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 1), (1, 3, 0), (2, 3, 0)], {0: {1}, 1: {0}}),
        ([0, 1, 2], [(0, 1, 0), (1, 2, 0), (2, 0, 1)], {0: {1}, 1: {0}}),
        ([0, 1, 2, 3], [(0, 1, 1), (0, 2, 0), (0, 3, 0), (3, 1, 0)], {0: {1}, 1: {0}}),
        ([0, 1, 2], [(0, 1, 0), (1, 0, 1), (1, 2, 0), (2, 1, 1)], {0: {1}, 1: {0}}),
    ]
    for nodes, edges, links in cases:
        expected = minimum_ii_oracle(nodes, edges, links, model="A0", max_ii=4)
        actual = solve_direction_e_min_ii(nodes, edges, links, max_ii=4)
        assert actual["minimum_ii"] == expected
        expected_route = ("direct_o6" if len(edges) >= len(nodes) else "b2_then_o6")
        assert actual["runtime_feature_trace"]["direction_e"]["route"] == expected_route
        assert actual["runtime_feature_trace"]["direction_e"]["b3p_skipped"]
