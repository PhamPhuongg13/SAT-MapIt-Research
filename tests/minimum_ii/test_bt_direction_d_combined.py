"""Check each composition against an independent bounded search and validators."""

import pytest

from docs.overnight.independent_review.remediation.strict_ra_validator import (
    ProblemSpec, validate_abstract_placement,
)
from docs.overnight.supervisor.stage6_validator import check_allocation
from src.cgra_a1_official_runner import _allocation_witness

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_bt_unified import DIRECTIONS, solve_unified_min_ii


def independent_witness(nodes, edges, links, registers, result):
    ii = result["minimum_ii"]
    problem = ProblemSpec(
        nodes=nodes, opcodes=dict.fromkeys(nodes, "add"), branch_nodes=[],
        edges=edges, livein_nodes=set(), liveout_nodes=set(), livein_edges=[],
        liveout_edges=[], constants_by_dst={}, neighbors=links,
    )
    allocation = _allocation_witness(result["register_allocation"])
    if allocation is not None:
        # Stage 6 compares adjacency lists in numeric node order.
        for graph in allocation["graphs"].values():
            for neighbors in graph.values():
                neighbors.sort()
    witness = {
        "ii": ii,
        "register_count": registers,
        "horizon": result["horizon"],
        "placements": [
            {"node": node, "pe": pe, "cycle": time % ii, "time": time}
            for node, (pe, time) in result["mapping"].items()
        ],
        "folded_mapping": {str(node): list(slot) for node, slot in result["folded_mapping"].items()},
        "allocation": allocation,
    }
    checked_ii, mapping = validate_abstract_placement(problem, witness, max_ii=ii)
    assert checked_ii == ii
    if registers is not None:
        check_allocation(problem, witness, mapping, ii, registers)
    return witness


@pytest.mark.parametrize("directions", DIRECTIONS)
@pytest.mark.parametrize("registers", [None, 0, 1])
@pytest.mark.parametrize("nodes,edges,links", [
    (list(range(6)), [(0, v, 0) for v in range(1, 6)], {0: {1, 2}, 1: set(), 2: set()}),
    ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 1), (0, 3, 0), (2, 1, 0)],
     {0: {1}, 1: set()}),
    ([0, 1], [(0, 1, 0)], {0: set()}),
    ([0, 1], [(0, 1, 0), (1, 0, 1)], {0: {1}, 1: {0}}),
])
def test_combinations_against_oracle(directions, registers, nodes, edges, links):
    expected = minimum_ii_oracle(nodes, edges, links, model="A0" if registers is None else "A1",
                                 registers=registers, max_ii=4)
    result = solve_unified_min_ii(iter(nodes), iter(edges), links, registers,
                                  directions=directions, max_ii=4)
    assert result["minimum_ii"] == expected
    if expected is None:
        assert result["status"] == "SEARCH_LIMIT_REACHED"
    else:
        assert result["status"] == "PROVEN_FEASIBLE"
        independent_witness(nodes, edges, links, registers, result)


def test_composition_preserves_bounds_and_unresolved_status():
    nodes = list(range(6))
    edges = [(0, v, 0) for v in nodes[1:]]
    links = {0: {1, 2}, 1: set(), 2: set()}
    for direction in ("B", "AB", "BC", "ABC"):
        result = solve_unified_min_ii(nodes, edges, links, 0, directions=direction, max_ii=2)
        assert result["status"] == "SEARCH_LIMIT_REACHED"
        assert result["certified_lb"] == 3
        result = solve_unified_min_ii(nodes, edges, links, 0, directions=direction,
                                      min_ii=4, max_ii=4)
        assert result["minimum_ii"] == 4
        assert result["runtime_feature_trace"]["star_constructed"]
        independent_witness(nodes, edges, links, 0, result)

    result = solve_unified_min_ii([0, 1], [(0, 1, 0)], {0: set()}, 1,
                                  directions="ABC", benders_wall_timeout=0)
    assert result["status"] == "UNKNOWN"
    assert result["minimum_ii"] is None


def test_witness_orders_interference_neighbors_numerically():
    from src.register_allocator_verified import register_allocation

    nodes = [2, 3, 11, 10, 12]
    edges = [(2, 11, 0), (3, 12, 0), (10, 11, 1)]
    links = {0: set()}
    ii, horizon = 5, 5
    mapping = dict(zip(nodes, ((0, time) for time in range(ii))))
    folded = {node: (pe, time, 0) for node, (pe, time) in mapping.items()}
    allocation = register_allocation(folded, edges, ii, 3, nodes=nodes, connections=links)
    witness = independent_witness(nodes, edges, links, 3, dict(
        minimum_ii=ii, horizon=horizon, mapping=mapping, folded_mapping=folded,
        register_allocation=allocation,
    ))
    assert witness["allocation"]["graphs"]["0"]["3"] == [2, 10]
