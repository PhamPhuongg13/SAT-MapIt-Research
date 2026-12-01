import pytest

from src.cgra_fixed_ii_verified import (
    build_fixed_ii_problem,
    decode_mapping,
    solve_fixed_ii,
)
from src.fixed_ii_reference import validate_mapping


def test_full_pipeline_sat_decodes_only_mapping_literals():
    nodes = ["A", "B", "C", "D", "E"]
    edges = [("A", node, 0) for node in nodes[1:]]
    connections = {0: {1, 2}, 1: {0}, 2: {0}}
    result = solve_fixed_ii(nodes, edges, connections, II=2)
    assert result["sat"]
    assert set(result["mapping"]) == set(nodes)
    assert validate_mapping(nodes, edges, connections, 2, result["mapping"])[0]
    assert result["horizon"] == 18


def test_full_pipeline_true_unsat_resource_capacity():
    # Three independent nodes need three distinct modulo slots but only two exist.
    result = solve_fixed_ii(["a", "b", "c"], [], {0: set()}, II=2)
    assert not result["sat"]


def test_full_pipeline_self_loop_recurrence():
    result = solve_fixed_ii(["x"], [("x", "x", 1)], {0: set()}, II=1)
    assert result["sat"]
    assert result["mapping"] == {"x": (0, 0)}


def test_full_pipeline_directed_connectivity():
    forward = solve_fixed_ii(["s", "d"], [("s", "d", 0)], {0: {1}, 1: set()}, 2)
    assert forward["sat"]
    source_pe = forward["mapping"]["s"][0]
    destination_pe = forward["mapping"]["d"][0]
    assert source_pe == destination_pe or destination_pe in {0: {1}, 1: set()}[source_pe]

    invalid = {"s": (0, 0), "d": (1, 1)}
    assert not validate_mapping(
        ["s", "d"], [("s", "d", 0)], {0: set(), 1: {0}}, 2, invalid
    )[0]


def test_decode_rejects_duplicate_node_and_ignores_auxiliary_variables():
    var_info = {1: ("n", 0, 0, 0), 2: ("n", 1, 0, 0)}
    assert decode_mapping([1, 99], var_info, 1, 1) == {"n": (0, 0)}
    with pytest.raises(ValueError, match="more than one"):
        decode_mapping([1, 2], var_info, 1, 1)


def test_empty_graph_is_sat_with_empty_mapping():
    result = solve_fixed_ii([], [], {0: set()}, 2)
    assert result["sat"] and result["mapping"] == {}
    assert build_fixed_ii_problem([], [], {0: set()}, 2)["horizon"] == 0


def test_reference_rejects_unknown_edge_endpoint_and_negative_distance():
    assert not validate_mapping(
        ["a"], [("a", "missing", 0)], {0: set()}, 1, {"a": (0, 0)}
    )[0]
    with pytest.raises(ValueError, match="non-negative"):
        validate_mapping(
            ["a"], [("a", "a", -1)], {0: set()}, 1, {"a": (0, 0)}
        )
