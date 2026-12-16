"""Final preflight regressions for the independent bounded oracle."""

import pytest

from src.cgra_bounded_oracle import (
    BOUNDED_UNRESOLVED,
    _time_domains,
    fixed_ii_witness,
    minimum_ii_oracle,
    placement_witness,
    register_feasible,
)


@pytest.mark.parametrize("container", (tuple, list))
def test_minimum_ii_accepts_reusable_node_and_edge_containers(container):
    assert minimum_ii_oracle(container((0, 1, 2)), container(()), {0: set()}) == 3


def test_minimum_ii_materializes_iterators_before_first_ii_check():
    assert minimum_ii_oracle(iter((0, 1, 2)), iter(()), {0: set()}) == 3


def test_nonroot_domain_includes_normalized_root_phase_plus_offset():
    domains = _time_domains((0, 1), ((0, 1, 0),), 2, lambda: None)
    # The root can be at phase 1 and the destination two cycles later.
    assert 3 in domains[1]


def test_disconnected_components_compete_for_shared_pe_and_registers():
    nodes = (0, 1, 2, 3)
    edges = ((0, 1, 0), (2, 3, 0))
    links = {0: {0}}
    # Both components need a two-cycle value lifetime on the same PE. Their
    # live intervals overlap even though no dependence path joins the components.
    mapping = {0: (0, 0), 1: (0, 2), 2: (0, 1), 3: (0, 3)}
    assert register_feasible(edges, 4, mapping, 1) is False
    assert register_feasible(edges, 4, mapping, 2) is True
    assert placement_witness(nodes, edges, links, 4) is not None


def test_disconnected_components_share_pe_occupancy_capacity():
    # With one PE, five independent nodes cannot fit into four modulo slots.
    assert placement_witness(tuple(range(5)), (), {0: {0}}, 4) is None


def test_preprocessing_and_wall_clock_exhaustion_are_unresolved():
    nodes, edges, links = (0, 1), ((0, 1, 0),), {0: {0}}
    assert fixed_ii_witness(nodes, edges, links, 2, search_budget=1) == BOUNDED_UNRESOLVED
    assert fixed_ii_witness(nodes, edges, links, 2, wall_clock_budget=1e-300) == BOUNDED_UNRESOLVED
    assert minimum_ii_oracle(nodes, edges, links, max_ii=2,
                             wall_clock_budget=1e-300) == BOUNDED_UNRESOLVED

