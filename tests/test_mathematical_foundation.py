import itertools

import pytest

from src.cgra_corrected import build_ASAP_ALAP, build_KMS, build_MS
from src.cgra_verified import (
    build_KMS as verified_build_KMS,
    build_var_info as verified_build_var_info,
    inverse_fold,
    minimum_II_lower_bound,
    recurrence_cycles,
    recurrence_lower_bound_from_graph,
)


@pytest.mark.parametrize("II", range(1, 7))
@pytest.mark.parametrize("H", range(1, 8))
def test_folding_inverse_exhaustive(II, H):
    for t in range(-2, H + 3):
        c = (t - H) % II
        it = (H - 1 - t) // II
        assert inverse_fold(c, it, II, H) == t


def test_folding_when_H_not_divisible_by_II():
    assert build_KMS({"n": list(range(7))}, II=3, H=7)["n"] == [
        (2, 2), (0, 1), (1, 1), (2, 1), (0, 0), (1, 0), (2, 0)
    ]


def test_asap_alap_and_ms_reference_case():
    nodes = ["a", "b", "c"]
    edges = [("a", "b", 0), ("b", "c", 0)]
    latency = {"a": 2, "b": 1, "c": 1}
    asap, alap = build_ASAP_ALAP(nodes, edges, latency, T=6)
    assert asap == {"a": 0, "b": 2, "c": 3}
    assert alap == {"a": 2, "b": 4, "c": 5}
    ms, H = build_MS(nodes, asap, alap)
    assert ms == {"a": [0, 1, 2], "b": [2, 3, 4], "c": [3, 4, 5]}
    assert H == 6


def test_empty_mobility_domain_is_preserved():
    ms, H = build_MS(["n"], {"n": 3}, {"n": 2})
    assert ms == {"n": []}
    assert H == 3
    assert build_KMS(ms, 2, H) == {"n": []}


def test_minimum_II_lower_bound_eq2():
    assert minimum_II_lower_bound(11, 4, [(2, 1), (5, 2)]) == 3
    assert minimum_II_lower_bound(0, 4, []) == 0


def test_reproduction_KMS_is_incomplete_when_II_exceeds_schedule_length():
    ms = {"a": [0], "b": [0]}
    kms = build_KMS(ms, II=2, H=1)
    assert kms == {"a": [(1, 0)], "b": [(1, 0)]}
    exposed_assignments = list(itertools.product(kms["a"], kms["b"]))
    assert all(a[0] == b[0] for a, b in exposed_assignments)
    assert [(0, 0), (1, 0)] not in exposed_assignments


def test_verified_KMS_extends_deadline_slack_when_II_exceeds_H():
    kms = verified_build_KMS({"a": [0], "b": [0]}, II=2, H=1)
    assert {cycle for cycle, _ in kms["a"]} == {0, 1}
    assert {cycle for cycle, _ in kms["b"]} == {0, 1}


def test_verified_literal_domain_exposes_both_cycles_when_II_exceeds_H():
    var_info = verified_build_var_info(
        ["a", "b"], [], {"a": 1, "b": 1}, {0: set()}, II=2, T=1
    )
    for node in ("a", "b"):
        assert {
            cycle for mapped_node, _, cycle, _ in var_info.values()
            if mapped_node == node
        } == {0, 1}


def test_verified_KMS_equals_extended_mobility_interval():
    MS, H, II = {"n": [1, 2]}, 3, 5
    kms = verified_build_KMS(MS, II, H)
    reconstructed = {inverse_fold(c, it, II, H) for c, it in kms["n"]}
    assert reconstructed == {1, 2, 3, 4}
    assert reconstructed == set(range(1, 2 + (II - H) + 1))


def test_verified_KMS_is_unchanged_when_II_does_not_exceed_H():
    MS = {"n": [0, 1, 2, 3]}
    assert verified_build_KMS(MS, II=2, H=4) == build_KMS(MS, II=2, H=4)


def test_recurrence_bound_uses_whole_cycle_not_individual_edge():
    nodes = ["a", "b"]
    edges = [("a", "b", 0), ("b", "a", 1)]
    latency = {"a": 2, "b": 3}
    assert recurrence_cycles(nodes, edges, latency) == [(5, 1)]
    assert recurrence_lower_bound_from_graph(nodes, edges, latency) == 5


def test_self_loop_recurrence_bound_and_zero_distance_rejection():
    assert recurrence_lower_bound_from_graph(
        ["x"], [("x", "x", 2)], {"x": 5}
    ) == 3
    with pytest.raises(ValueError, match="zero-distance recurrence"):
        recurrence_lower_bound_from_graph(
            ["x"], [("x", "x", 0)], {"x": 1}
        )
