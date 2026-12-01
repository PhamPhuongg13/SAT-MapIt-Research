import pytest

from src.cgra_verified import build_ASAP_ALAP, build_MS


@pytest.mark.parametrize(
    "nodes,edges,expected",
    [
        ([], [], {}),
        (["a"], [], {"a": 0}),
        (["a", "b", "c"], [("a", "b", 0), ("b", "c", 0)], {"a": 0, "b": 1, "c": 2}),
        (["a", "b", "c"], [("a", "b", 0), ("a", "c", 0)], {"a": 0, "b": 1, "c": 1}),
        (["a", "b", "c"], [("a", "c", 0), ("b", "c", 0)], {"a": 0, "b": 0, "c": 1}),
        (["a", "b", "c", "d"], [("a", "b", 0), ("a", "c", 0), ("b", "d", 0), ("c", "d", 0)], {"a": 0, "b": 1, "c": 1, "d": 2}),
        (["a", "b", "x"], [("a", "b", 0)], {"a": 0, "b": 1, "x": 0}),
    ],
)
def test_asap_is_earliest_for_zero_distance_dags(nodes, edges, expected):
    latency = {node: 1 for node in nodes}
    asap, _ = build_ASAP_ALAP(nodes, edges, latency, T=max(len(nodes), 1))
    assert asap == expected
    assert all(asap[v] >= asap[u] + 1 for u, v, distance in edges if distance == 0)


def test_loop_carried_edges_do_not_constrain_single_iteration_asap():
    nodes = ["a", "b"]
    asap, alap = build_ASAP_ALAP(
        nodes, [("a", "b", 0), ("b", "a", 1)], {"a": 1, "b": 1}, T=2
    )
    assert asap == {"a": 0, "b": 1}
    assert alap == {"a": 0, "b": 1}


def test_zero_distance_cycle_is_rejected_including_self_loop():
    with pytest.raises(ValueError, match="Cycle detected"):
        build_ASAP_ALAP(["a", "b"], [("a", "b", 0), ("b", "a", 0)], {"a": 1, "b": 1}, 2)
    with pytest.raises(ValueError, match="Cycle detected"):
        build_ASAP_ALAP(["a"], [("a", "a", 0)], {"a": 1}, 1)


def test_alap_and_ms_are_complete_for_the_given_deadline_only():
    nodes = ["a", "b", "c"]
    edges = [("a", "c", 0), ("b", "c", 0)]
    asap, alap = build_ASAP_ALAP(nodes, edges, {n: 1 for n in nodes}, T=4)
    assert alap == {"a": 2, "b": 2, "c": 3}
    ms, horizon = build_MS(nodes, asap, alap)
    assert horizon == 4
    assert ms == {"a": [0, 1, 2], "b": [0, 1, 2], "c": [1, 2, 3]}


def test_infeasible_deadline_produces_empty_mobility():
    nodes = ["a", "b", "c"]
    edges = [("a", "b", 0), ("b", "c", 0)]
    asap, alap = build_ASAP_ALAP(nodes, edges, {n: 1 for n in nodes}, T=2)
    ms, _ = build_MS(nodes, asap, alap)
    assert any(not times for times in ms.values())
