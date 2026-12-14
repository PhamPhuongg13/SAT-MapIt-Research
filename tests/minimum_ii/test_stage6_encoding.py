"""Regression checks for Stage 6 opt-in domain/encoding combinations."""

from itertools import product

import pytest

from src.cgra_fixed_ii_verified import build_fixed_ii_problem, solve_fixed_ii
from src.cgra_min_ii_verified import solve_fixed_ii_with_ra, solve_minimum_ii
from src.fixed_ii_reference import exhaustive_witness, validate_mapping


DOMAINS = ("legacy", "offset", "adaptive")
ENCODINGS = ("v1", "forbidden", "support", "bidirectional", "adaptive")


@pytest.mark.parametrize(
    "nodes,edges,links,ii,oracle_horizon",
    [
        ((), (), {0: set()}, 1, 0),
        ((0, 1), ((0, 1, 0),), {0: {1}, 1: set()}, 1, 3),
        ((0, 1, 2), ((0, 1, 1),), {0: {1}, 1: set()}, 2, 4),
        ((0, 1), ((0, 1, 0), (1, 0, 1)), {0: {1}, 1: set()}, 1, 4),
        ((0, 1), ((0, 1, 0), (1, 0, 1)), {0: {1}, 1: set()}, 2, 4),
        ((0,), ((0, 0, 2),), {0: set()}, 2, 2),
        ((0, 1), ((0, 1, 7),), {0: {1}, 1: {0}}, 2, 18),
    ],
)
def test_opt_in_a0_matches_absolute_oracle(nodes, edges, links, ii, oracle_horizon):
    expected = exhaustive_witness(nodes, edges, links, ii, oracle_horizon)
    for policy, encoding in product(DOMAINS, ENCODINGS):
        result = solve_fixed_ii(nodes, edges, links, ii, domain_policy=policy, c3_encoding=encoding)
        assert result["sat"] == (expected is not None), (policy, encoding)
        if result["sat"]:
            assert validate_mapping(nodes, edges, links, ii, result["mapping"])[0]


def test_adaptive_chooses_smaller_edge_formula():
    nodes = (0, 1)
    edge = ((0, 1, 0),)
    links = {0: {1}, 1: set()}
    counts = {}
    for mode in ("forbidden", "support", "adaptive"):
        problem = build_fixed_ii_problem(nodes, edge, links, 2, c3_encoding=mode)
        counts[mode] = (len(problem["clauses"]), sum(map(len, problem["clauses"])))
        assert problem["next_var"] >= len(problem["var_info"]) + 1
    assert counts["adaptive"] == min(counts["forbidden"], counts["support"])


@pytest.mark.parametrize("registers", (0, 1, 4))
def test_minimum_ii_flags_and_allocation(registers):
    nodes = (0, 1)
    edges = ((0, 1, 0), (1, 0, 1))
    links = {0: {1}, 1: {0}}
    expected = solve_minimum_ii(nodes, edges, links, registers, max_II=4)
    observed = solve_minimum_ii(
        nodes, edges, links, registers, max_II=4, domain_policy="offset", c3_encoding="adaptive",
    )
    assert (observed["status"], observed["minimum_ii"]) == (
        expected["status"], expected["minimum_ii"],
    )
    assert all(result["domain"] == "offset" for result in observed["per_ii_results"].values())
    if observed["mapping"] is not None:
        assert validate_mapping(nodes, edges, links, observed["minimum_ii"], observed["mapping"])[0]
        allocation = observed["register_allocation"]
        assert allocation["model"] == "M_abstract"
        assert allocation["proven_feasible"]
        assert all(0 <= color < registers
                   for colors in allocation["allocation"].values() for color in colors.values())


def test_full_a1_matches_default_on_fixed_ii():
    nodes = (0, 1)
    edges = ((0, 1, 0), (1, 0, 1))
    links = {0: {1}, 1: {0}}
    for ii, policy, encoding in product((1, 2), DOMAINS, ENCODINGS):
        expected = solve_fixed_ii_with_ra(nodes, edges, links, ii, 1)
        observed = solve_fixed_ii_with_ra(
            nodes, edges, links, ii, 1, domain_policy=policy, c3_encoding=encoding,
        )
        assert observed["status"] == expected["status"]


def test_invalid_flags_are_rejected_even_when_ii_cap_is_empty():
    graph = ((0,), ((0, 0, 1),), {0: set()})
    with pytest.raises(ValueError, match="domain_policy"):
        solve_minimum_ii(*graph, 1, max_II=1, domain_policy="unknown")
    with pytest.raises(ValueError, match="c3_encoding"):
        solve_minimum_ii(*graph, 1, max_II=1, c3_encoding="unknown")
