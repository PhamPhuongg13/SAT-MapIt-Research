"""Recovery coverage for absolute-time completeness and independent M_abstract RA."""

import pytest

from src.cgra_bounded_oracle import (
    BOUNDED_UNRESOLVED,
    fixed_ii_witness,
    minimum_ii_oracle,
    placement_witness,
    register_feasible,
)
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import register_allocation


def test_absolute_time_counterexample_and_translation_invariance():
    nodes, edges = (0, 1), ((0, 1, 2),)
    links = {0: {1}, 1: {0}}
    expected = {0: (0, 1), 1: (1, 0)}
    assert validate_mapping(nodes, edges, links, 1, expected)[0]
    for model, registers in (("A0", None), ("A1", 0)):
        witness = fixed_ii_witness(nodes, edges, links, 1, model=model, registers=registers)
        assert witness is not None and witness != BOUNDED_UNRESOLVED
        assert validate_mapping(nodes, edges, links, 1, witness)[0]
        translated = {n: (pe, time + 7) for n, (pe, time) in witness.items()}
        assert validate_mapping(nodes, edges, links, 1, translated)[0]
        if model == "A1":
            assert register_feasible(edges, 1, witness, registers)
            assert register_feasible(edges, 1, translated, registers)


def test_disconnected_component_shifts_preserve_joint_feasibility():
    nodes = (0, 1, 2, 3)
    edges = ((0, 1, 2), (2, 3, 1))
    links = {0: {1}, 1: {0}}
    mapping = {0: (0, 4), 1: (1, 1), 2: (0, -1), 3: (1, -2)}
    assert validate_mapping(nodes, edges, links, 2, mapping)[0]
    shifted = {**mapping, 0: (0, 10), 1: (1, 7), 2: (0, 5), 3: (1, 4)}
    assert validate_mapping(nodes, edges, links, 2, shifted)[0]
    for registers in (0, 1, 2, 4):
        assert register_feasible(edges, 2, mapping, registers) == register_feasible(
            edges, 2, shifted, registers
        )


def test_disconnected_live_ranges_share_interference_graph():
    # The two edge components are disjoint, but their live ranges share PE 0
    # and overlap; independent II shifts must preserve the same coloring result.
    nodes = (0, 1, 2, 3)
    edges = ((0, 1, 0), (2, 3, 0))
    mapping = {0: (0, 0), 1: (0, 2), 2: (0, 1), 3: (0, 3)}
    assert register_feasible(edges, 4, mapping, 1) is False
    assert register_feasible(edges, 4, mapping, 2) is True
    shifted = {**mapping, 2: (0, 5), 3: (0, 7)}
    assert register_feasible(edges, 4, shifted, 1) is False
    assert register_feasible(edges, 4, shifted, 2) is True


def test_search_budget_reports_unresolved_not_unsat():
    nodes, edges, links = (0, 1, 2), (), {0: set()}
    assert placement_witness(nodes, edges, links, 3, search_budget=1) == BOUNDED_UNRESOLVED
    assert fixed_ii_witness(nodes, edges, links, 3, search_budget=1) == BOUNDED_UNRESOLVED
    assert minimum_ii_oracle(nodes, edges, links, max_ii=3, search_budget=1) == BOUNDED_UNRESOLVED


@pytest.mark.parametrize("registers", (0, 1, 2, 4))
def test_self_recurrence_and_direct_forwarding(registers):
    links = {0: set()}
    for edge in (((0, 0, 1),), ((0, 0, 0),)):
        witness = fixed_ii_witness((0,), edge, links, 1, model="A1", registers=registers)
        if edge[0][2] == 1:
            assert witness == {0: (0, 0)}
            assert register_feasible(edge, 1, witness, registers)
        else:
            assert witness is None


def test_fanout_merged_lifetime_and_read_before_write_boundaries():
    links = {0: set()}
    # Two consumers share one producer lifetime; the farthest live consumer
    # determines the merged endpoint. At II=3 an occupied middle cycle forces IR.
    nodes = (0, 1, 2)
    edges = ((0, 1, 0), (0, 2, 0))
    mapping = {0: (0, 0), 1: (0, 1), 2: (0, 2)}
    assert validate_mapping(nodes, edges, links, 3, mapping)[0]
    assert not register_feasible(edges, 3, mapping, 0)
    assert register_feasible(edges, 3, mapping, 1)
    assert fixed_ii_witness(nodes, edges, links, 3, model="A1", registers=1) is not None


def test_multiple_live_ranges_cyclic_interference_and_wraparound():
    links = {0: set()}
    # The two live producers overlap periodically across the II boundary.
    nodes = (0, 1, 2, 3)
    edges = ((0, 2, 1), (1, 3, 0))
    mapping = {0: (0, 3), 1: (0, 0), 2: (0, 1), 3: (0, 2)}
    outcome = register_allocation(mapping, edges, 4, 1, nodes=nodes, connections=links,
                                  iteration_convention="absolute")
    assert register_feasible(edges, 4, mapping, 1) == outcome["proven_feasible"]


def test_placement_can_be_feasible_when_ra_is_not():
    nodes = (0, 1, 2)
    edges = ((0, 1, 0), (0, 2, 0))
    links = {0: set()}
    assert placement_witness(nodes, edges, links, 3) is not None
    assert fixed_ii_witness(nodes, edges, links, 3, model="A1", registers=0) is None
    assert fixed_ii_witness(nodes, edges, links, 3, model="A1", registers=1) is not None


def test_ra_matches_reference_for_disconnected_and_r_zero_cases():
    cases = [
        (((0,), (), {0: set()}, 1, {0: (0, 0)}), (0, 1, 2, 4)),
        (((0, 1), ((0, 1, 1),), {0: set()}, 2, {0: (0, 0), 1: (0, -1)}), (0, 1, 2, 4)),
        (((0, 1, 2), ((0, 1, 0), (2, 2, 1)), {0: set()}, 3,
          {0: (0, 0), 1: (0, 1), 2: (0, 2)}), (0, 1, 2, 4)),
    ]
    for (nodes, edges, links, ii, mapping), counts in cases:
        for registers in counts:
            expected = register_allocation(mapping, edges, ii, registers, nodes=nodes,
                                           connections=links, iteration_convention="absolute")
            assert register_feasible(edges, ii, mapping, registers) == expected["proven_feasible"]
