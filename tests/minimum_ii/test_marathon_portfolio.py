"""Tier-0 completeness checks for temporal-budget fallback."""

import pytest

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_portfolio_marathon import solve_portfolio_min_ii
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE


@pytest.mark.parametrize("nodes,edges,links,registers", [
    (("a", "b", "c"), (("a", "b", 0), ("b", "c", 0)), {0: set()}, None),
    (("a", "b", "c", "d"), (("a", "b", 0), ("c", "d", 0)),
     {0: {1}, 1: {0}}, 4),
], ids=("A0", "A1_R4"))
@pytest.mark.parametrize("fallback", ["o6_prog", "o6"])
def test_expired_temporal_budget_falls_back_to_complete_minimum_ii(
    nodes, edges, links, registers, fallback,
):
    expected = solve_compact_min_ii(nodes, edges, links, registers, max_ii=6, variant="O6")
    actual = solve_portfolio_min_ii(
        nodes, edges, links, registers, max_ii=6, max_temporal_checks=0,
        fallback=fallback,
    )
    assert actual["status"] == expected["status"] == STATUS_PROVEN_FEASIBLE
    assert actual["minimum_ii"] == expected["minimum_ii"]
    assert actual["portfolio_trace"]["phase"] == "fallback"
    assert validate_mapping(nodes, edges, links, actual["minimum_ii"], actual["mapping"])[0]
    assert isinstance(actual.get("horizon"), int) and actual["horizon"] > 0
    assert set(actual["folded_mapping"]) == set(actual["mapping"])
    if registers is not None:
        allocation = actual.get("register_allocation") or {}
        assert allocation.get("status") == STATUS_PROVEN_FEASIBLE
        assert allocation.get("proven_feasible") is True


def test_mid_search_expiry_falls_back_without_losing_minimum_ii():
    nodes, edges, links = ("a", "b", "c"), (("a", "b", 0),), {0: {0}}
    expected = solve_compact_min_ii(nodes, edges, links, max_ii=3, variant="O6")
    actual = solve_portfolio_min_ii(
        nodes, edges, links, max_ii=3, max_temporal_checks=1,
    )
    assert actual["portfolio_trace"]["exact_status"] == "UNKNOWN"
    assert actual["minimum_ii"] == expected["minimum_ii"]
    assert validate_mapping(nodes, edges, links, actual["minimum_ii"], actual["mapping"])[0]


def test_budget_expiry_mid_temporal_enumeration_is_inconclusive():
    from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii

    result = solve_exact_temporal_min_ii(
        ("a", "b", "c"), (("a", "b", 0),), {0: {0}}, max_ii=3,
        max_temporal_checks=1,
    )
    assert result["status"] == "UNKNOWN"
    assert result["reason"] == "TEMPORAL_BUDGET"
    assert result["temporal_checks"] == 1
