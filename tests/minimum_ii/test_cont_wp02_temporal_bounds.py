"""Projection-equivalence regressions for difference-bound reduction."""

from itertools import product

from src.cgra_exact_search_marathon import _context, _temporal_bounds


def _source_bounds(context, ii):
    return tuple(
        arc
        for source, destination, distance in dict.fromkeys(context.edges)
        for arc in ((source, destination, (1 - distance) * ii),
                    (destination, source, distance * ii - 1))
    )


def _holds(bounds, assignment):
    return all(assignment[v] - assignment[u] <= weight for u, v, weight in bounds)


def test_mutually_redundant_three_node_bounds_are_not_removed_together():
    nodes = ("a", "b", "c")
    edges = tuple((u, v, 1) for u, v in product(nodes, repeat=2) if u != v)
    context = _context(nodes, edges, {0: {0}})
    original, reduced = _source_bounds(context, 2), _temporal_bounds(context, 2)
    counterexample = {"a": 0, "b": 1, "c": 0}

    assert not _holds(original, counterexample)
    assert not _holds(reduced, counterexample)
    assert all(_holds(original, dict(zip(nodes, values))) ==
               _holds(reduced, dict(zip(nodes, values)))
               for values in product(range(-1, 3), repeat=3))


def test_extended_d_e_f_g_chain_preserves_temporal_projection():
    nodes = ("d", "e", "f", "g")
    context = _context(nodes, (("d", "e", 0), ("e", "f", 0),
                               ("f", "g", 0), ("d", "g", 0)), {0: {0}})
    original, reduced = _source_bounds(context, 2), _temporal_bounds(context, 2)
    assert all(_holds(original, dict(zip(nodes, values))) ==
               _holds(reduced, dict(zip(nodes, values)))
               for values in product(range(-1, 4), repeat=4))


def test_differential_projection_equivalence_for_small_bound_systems():
    nodes = (0, 1, 2)
    # Zero-distance edges follow this topological order; distance-one edges may
    # point either way and can create feasible negative-cycle cases.
    possible_edges = tuple((u, v, distance) for u, v in ((0, 1), (0, 2), (1, 2))
                           for distance in (0, 1)) + ((1, 0, 1), (2, 0, 1), (2, 1, 1))
    assignments = tuple(product(range(-2, 3), repeat=3))
    for mask in range(1 << len(possible_edges)):
        edges = tuple(edge for index, edge in enumerate(possible_edges) if mask & (1 << index))
        # Repeated input edges exercise duplicate arc handling as well.
        if edges:
            edges += (edges[0],)
        context = _context(nodes, edges, {0: {0}})
        original, reduced = _source_bounds(context, 2), _temporal_bounds(context, 2)
        assert all(_holds(original, dict(zip(nodes, values))) ==
                   _holds(reduced, dict(zip(nodes, values)))
                   for values in assignments), edges


def test_zero_and_negative_weight_cycles_remain_equivalent():
    systems = (
        ((0,), ((0, 0, 1),)),  # zero-weight self cycle
        ((0, 1), ((0, 1, 0), (1, 0, 1))),  # negative cycle
    )
    for nodes, edges in systems:
        context = _context(nodes, edges, {0: {0}})
        original, reduced = _source_bounds(context, 2), _temporal_bounds(context, 2)
        for values in product(range(-2, 3), repeat=len(nodes)):
            assignment = dict(zip(nodes, values))
            assert _holds(original, assignment) == _holds(reduced, assignment)
