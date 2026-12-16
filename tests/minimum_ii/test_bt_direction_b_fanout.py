"""Differential and independent certificate checks for Direction B."""

from itertools import product

import pytest

from docs.overnight.independent_review.remediation.strict_ra_validator import (
    ProblemSpec, validate_abstract_placement,
)
from docs.overnight.supervisor.stage6_validator import check_allocation
from src.cgra_a1_official_runner import _allocation_witness
from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_bt_direction_b_fanout import solve_fanout_aware_min_ii


def independent_witness(nodes, edges, links, registers, result):
    ii = result["minimum_ii"]
    problem = ProblemSpec(
        nodes=nodes, opcodes=dict.fromkeys(nodes, "add"), branch_nodes=[],
        edges=edges, livein_nodes=set(), liveout_nodes=set(), livein_edges=[],
        liveout_edges=[], constants_by_dst={}, neighbors=links,
    )
    witness = {
        "ii": ii,
        "register_count": registers,
        "horizon": result["horizon"],
        "placements": [
            {"node": n, "pe": pe, "cycle": time % ii, "time": time}
            for n, (pe, time) in result["mapping"].items()
        ],
        "folded_mapping": {str(n): list(slot) for n, slot in result["folded_mapping"].items()},
        "allocation": _allocation_witness(result["register_allocation"]),
    }
    checked_ii, mapping = validate_abstract_placement(problem, witness, max_ii=ii)
    assert checked_ii == ii
    if registers is not None:
        check_allocation(problem, witness, mapping, ii, registers)
    return witness


@pytest.mark.parametrize("leaf_count, mask", tuple(product(range(2, 6), range(8))))
def test_directed_stars_against_oracle(leaf_count, mask):
    links = {0: set(), 1: set(), 2: set()}
    for bit, (u, v) in enumerate(((0, 1), (0, 2), (2, 1))):
        if mask & (1 << bit):
            links[u].add(v)
    nodes = list(range(leaf_count + 1))
    edges = [(0, leaf, 0) for leaf in nodes[1:]]
    for registers in (None, 0, 1):
        compare(nodes, edges, links, registers)


def compare(nodes, edges, links, registers):
    expected = minimum_ii_oracle(
        nodes, edges, links, model="A0" if registers is None else "A1",
        registers=registers, max_ii=3,
    )
    result = solve_fanout_aware_min_ii(nodes, edges, links, registers, max_ii=3)
    assert result["minimum_ii"] == expected
    if expected is None:
        assert result["status"] == "SEARCH_LIMIT_REACHED"
    else:
        assert result["status"] == "PROVEN_FEASIBLE"
        independent_witness(nodes, edges, links, registers, result)
    return result


@pytest.mark.parametrize("edges", [
    [(0, 1, 0), (0, 2, 0), (0, 3, 0), (2, 1, 0)],
    [(0, 1, 1), (0, 2, 0), (0, 3, 0), (0, 3, 1)],
    [(0, 1, 0), (0, 2, 0), (0, 3, 0), (1, 1, 1)],
    [(0, 1, 0), (0, 2, 0), (0, 3, 0), (4, 2, 0)],
    [(0, 1, 0), (0, 2, 1), (0, 3, 0)],
])
def test_asymmetric_dependencies_keep_o6(edges):
    nodes = sorted({node for u, v, _ in edges for node in (u, v)})
    links = {0: {1, 2}, 1: set(), 2: {1}}
    for registers in (None, 0, 1):
        result = compare(nodes, edges, links, registers)
        assert not result["runtime_feature_trace"]["star_constructed"]


def test_first_overwrite_excludes_closed_neighborhood_capacity():
    nodes = list(range(6))
    edges = [(0, leaf, 0) for leaf in nodes[1:]]
    links = {0: {1, 2}, 1: set(), 2: set()}
    for registers in (None, 0, 1):
        result = compare(nodes, edges, links, registers)
        assert result["minimum_ii"] == 3
        assert result["runtime_feature_trace"]["star_constructed"]


def test_single_pe_star_checks_real_register_pressure():
    nodes, edges, links = [0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: set()}
    assert compare(nodes, edges, links, 0)["minimum_ii"] is None
    result = compare(nodes, edges, links, 1)
    assert result["minimum_ii"] == 3
    assert result["register_allocation"]["allocation"] == {0: {0: 0}}
