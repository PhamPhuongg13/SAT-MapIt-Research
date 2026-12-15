"""Tier-0 projection checks for temporal decomposition against integrated O6."""

from itertools import product

import pytest

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_exact_search_marathon import (
    _context,
    _master_assignments,
    _temporal_bounds,
    solve_exact_temporal_min_ii,
)
from src.fixed_ii_reference import validate_mapping


@pytest.mark.parametrize("edges", [
    (("a", "b", 0),),
    (("a", "b", 0), ("b", "c", 0)),
    (("a", "b", 0), ("b", "c", 0), ("a", "c", 0)),
    (("a", "a", 1), ("a", "b", 0)),
    (("a", "b", 0), ("a", "b", 1)),
])
def test_temporal_master_cut_search_matches_o6(edges):
    nodes = tuple(dict.fromkeys(node for edge in edges for node in edge[:2]))
    links = {0: {1}, 1: {0}}
    baseline = solve_compact_min_ii(nodes, edges, links, max_ii=4, variant="O6")
    actual = solve_exact_temporal_min_ii(nodes, edges, links, max_ii=4)
    assert (actual["status"], actual["minimum_ii"]) == (
        baseline["status"], baseline["minimum_ii"]
    )
    if actual["mapping"] is not None:
        assert validate_mapping(nodes, edges, links, actual["minimum_ii"], actual["mapping"])[0]


def test_shortest_path_reduction_only_changes_master_edges():
    ctx = _context(
        ("a", "b", "c"),
        (("a", "b", 0), ("b", "c", 0), ("a", "c", 0)),
        {0: {1}, 1: {0}},
    )
    assert ("c", "a", -1) not in _temporal_bounds(ctx, 2)
    assert ("a", "c", 2) in _temporal_bounds(ctx, 2)
    assert ("a", "c", 0) in ctx.edges


def test_no_good_excludes_only_the_selected_time_vector():
    ctx = _context(("a", "b"), (("a", "b", 0),), {0: {0}})
    master, literals = _master_assignments(ctx, {"a": range(2), "b": range(2)}, 1)
    try:
        observed = set()
        while master.solve():
            model = set(master.get_model())
            vector = tuple(next(t for t, lit in literals[node].items() if lit in model)
                           for node in ctx.nodes)
            assert vector not in observed
            observed.add(vector)
            selected = [literals[node][time] for node, time in zip(ctx.nodes, vector)]
            master.add_clause([-lit for lit in selected])
        assert observed == {(0, 1)}
    finally:
        master.delete()


@pytest.mark.parametrize("II", [1, 2, 3])
def test_weighted_path_reduction_preserves_temporal_projection(II):
    ctx = _context(
        ("a", "b", "c"),
        (("a", "b", 0), ("b", "c", 0), ("a", "c", 0), ("a", "b", 0)),
        {0: {0}},
    )
    original = [
        arc
        for source, destination, distance in dict.fromkeys(ctx.edges)
        for arc in ((source, destination, (1 - distance) * II),
                    (destination, source, distance * II - 1))
    ]
    reduced = _temporal_bounds(ctx, II)
    for a, b, c in product(range(-1, 3), repeat=3):
        times = dict(zip(ctx.nodes, (a, b, c)))
        assert all(times[v] - times[u] <= w for u, v, w in original) == all(
            times[v] - times[u] <= w for u, v, w in reduced
        )
