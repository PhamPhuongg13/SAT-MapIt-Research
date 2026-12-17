"""WP35 exact DFG automorphism symmetry breaking checks."""

from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, minimum_ii_oracle
from src.cgra_direction_aut_sb import (
    discover_dfg_automorphisms,
    solve_direction_aut_sb_min_ii,
    verify_dfg_automorphism,
)


LINKS = {0: {1}, 1: {0}}


def _compare(nodes, edges, links=LINKS, *, model="A0", registers=None, max_ii=4):
    expected = minimum_ii_oracle(nodes, edges, links, model=model,
                                 registers=registers, max_ii=max_ii)
    if expected == BOUNDED_UNRESOLVED:
        return
    actual = solve_direction_aut_sb_min_ii(
        nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
        ra_timeout_seconds=2.0,
    )
    assert actual["minimum_ii"] == expected


def test_exact_automorphisms_include_non_twin_branches_and_chains():
    nodes = tuple(range(6))
    chains = ((0, 1, 2, 5), (0, 3, 4, 5))
    edges = tuple((a, b, 0) for chain in chains for a, b in zip(chain, chain[1:]))
    autos = discover_dfg_automorphisms(nodes, edges)
    assert autos and any(a[1] == 3 and a[2] == 4 and a[3] == 1 for a in autos)
    assert verify_dfg_automorphism(nodes, edges, autos[0])
    _compare(nodes, edges)


def test_isomorphic_subgraphs_and_near_twin_is_not_accepted():
    nodes = tuple(range(8))
    edges = ((0, 1, 0), (1, 2, 0), (2, 3, 0),
             (0, 4, 0), (4, 5, 0), (5, 3, 0), (3, 6, 0), (3, 7, 0))
    autos = discover_dfg_automorphisms(nodes, edges)
    assert autos and any(a[1] == 4 and a[2] == 5 and a[4] == 1 for a in autos)
    near = edges + ((1, 6, 1),)
    assert not discover_dfg_automorphisms(nodes, near)
    colors = {node: ("left" if node < 4 else "right") for node in nodes}
    assert not verify_dfg_automorphism(nodes, edges, autos[0], colors)
    _compare(nodes, near)


def test_anchor_compatible_automorphism_and_register_oracle():
    # Two equal length branches; center is fixed by every useful branch swap.
    nodes = tuple(range(6))
    edges = ((0, 1, 0), (1, 2, 0), (0, 3, 0), (3, 4, 0), (2, 5, 0), (4, 5, 0))
    for registers in (0, 1, 2, 4, 10):
        _compare(nodes, edges, model="A1", registers=registers, max_ii=4)


def test_a0_a1_differential_on_symmetric_chains():
    nodes = tuple(range(6))
    edges = ((0, 1, 0), (1, 2, 0), (0, 3, 0), (3, 4, 0), (2, 5, 0), (4, 5, 0))
    _compare(nodes, edges, model="A0")
    _compare(nodes, edges, model="A1", registers=2)


def test_discovery_cap_fails_open_on_nonsymmetric_graph():
    nodes = tuple(range(16))
    edges = tuple((i, i + 1, 0) for i in range(15)) + ((0, 14, 0), (2, 9, 0), (8, 15, 1))
    symmetric = ((0, 1, 0), (1, 2, 0), (0, 3, 0), (3, 4, 0), (2, 5, 0), (4, 5, 0))
    assert discover_dfg_automorphisms(tuple(range(6)), symmetric, max_visits=1) is None
    assert not discover_dfg_automorphisms(nodes, edges)
    result = solve_direction_aut_sb_min_ii(
        nodes, edges, {0: {1}, 1: {0}}, None, max_ii=3,
        max_aut_nodes=4, ra_timeout_seconds=1,
    )
    assert result["runtime_feature_trace"]["direction_aut_sb"] == "fallback_o6_sb_twin"
