"""WP33 H3 anonymous twin quotient: oracle and independent witness checks."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/overnight/supervisor"))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))
import stage6_validator
import strict_ra_validator

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_h3_quotient import canonical_reconstruct_group, solve_direction_h3_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.register_allocator_verified import register_allocation
from src.cgra_symmetry_breaking import detect_structural_twin_groups
from src.fixed_ii_reference import validate_mapping


LINKS = torus_connections(4, 4)


def _problem(nodes, edges):
    return strict_ra_validator.ProblemSpec(
        list(nodes), {n: "add" for n in nodes}, [], list(edges), set(), set(), [], [], {}, LINKS
    )


def _witness(result, nodes, edges, ii, registers):
    mapping = result["mapping"]
    horizon = result["horizon"]
    allocation = result["register_allocation"]
    allocation = {key: allocation[key] for key in (
        "model", "status", "proven_feasible", "allocation", "graphs", "live_ranges",
        "outregs")}
    def string_keys(value):
        if isinstance(value, dict):
            return {str(key): string_keys(item) for key, item in value.items()}
        if isinstance(value, (tuple, list)):
            return [string_keys(item) for item in value]
        return value
    allocation = string_keys(allocation)
    allocation["assignments"] = [
        {"edge": list(edge), **value}
        for edge, value in result["register_allocation"]["assignments"].items()
    ]
    return {
        "ii": ii,
        "placements": [{"node": n, "pe": pe, "cycle": t % ii, "time": t}
                       for n, (pe, t) in mapping.items()],
        "horizon": horizon,
        "folded_mapping": {str(n): list(result["folded_mapping"][n]) for n in nodes},
        "register_count": registers,
        "allocation": allocation,
    }


def test_canonical_lift_and_exact_cardinality():
    lift = canonical_reconstruct_group((4, 2, 3), [(1, 3), (0, 4), (0, 1)])
    assert lift == {2: (0, 1), 3: (0, 4), 4: (1, 3)}


def test_oracle_differential_a0_a1_twins_and_controls():
    cases = [
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)]),  # twin star
        ([0, 1, 2, 3], [(0, 1, 0), (1, 2, 0), (2, 3, 0)]),  # twin-free chain
        ([0, 1, 2, 3], [(0, 2, 0), (1, 2, 0), (0, 3, 0), (1, 3, 0)]),  # shared consumers
        ([0, 1, 2], [(0, 1, 0), (0, 2, 1)]),  # different-distance non-twin control
        ([0, 1], [(0, 0, 1)]),  # self recurrence
        ([0, 1, 2], [(0, 1, 1), (0, 2, 1)]),  # twin recurrence fanout
    ]
    for nodes, edges in cases:
        for model, registers in [("A0", None)] + [("A1", r) for r in (0, 1, 2, 4, 10)]:
            expected = minimum_ii_oracle(nodes, edges, LINKS, model=model,
                                         registers=registers, max_ii=4,
                                         wall_clock_budget=15)
            actual = solve_direction_h3_min_ii(
                nodes, edges, LINKS, registers, min_ii=1, max_ii=4,
                wall_timeout=15, ra_timeout_seconds=3,
            )
            assert actual["minimum_ii"] == expected, (nodes, edges, model, registers, expected, actual)


def test_lifted_twin_star_passes_independent_validators():
    nodes, edges = [0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)]
    result = solve_direction_h3_min_ii(nodes, edges, LINKS, 4, max_ii=4, wall_timeout=15)
    ii = result["minimum_ii"]
    witness = _witness(result, nodes, edges, ii, 4)
    problem = _problem(nodes, edges)
    strict_ra_validator.validate_abstract_placement(problem, witness, max_ii=4)
    strict_ra_validator.validate_strict_witness(problem, witness, 4, "research-stage4-ra", max_ii=4)
    stage6_validator.check_allocation(problem, witness, result["mapping"], ii, 4)


def test_asymmetric_neighborhood_is_not_quotiented():
    # Equal degree is insufficient: exchanging 0 and 1 changes the edge set.
    nodes, edges = [0, 1, 2, 3], [(0, 2, 0), (1, 3, 0)]
    assert detect_structural_twin_groups(nodes, edges) == []
    links = {0: {1}, 1: {0}}
    valid_lift = {0: (0, 0), 1: (0, 1), 2: (1, 1), 3: (1, 2)}
    swapped_lift = {0: (0, 1), 1: (0, 0), 2: (1, 1), 3: (1, 2)}
    assert validate_mapping(nodes, edges, links, 3, valid_lift)[0]
    assert not validate_mapping(nodes, edges, links, 3, swapped_lift)[0]


def test_same_pe_twins_with_different_lifetimes_remain_allocator_exact():
    # Both source twins feed node 2. Their same-PE lifetimes differ (0 spans
    # across node 1; 1 ends immediately), yet arbitrary canonical relabeling
    # leaves the M_abstract coloring problem isomorphic.
    nodes, edges, ii = [0, 1, 2], [(0, 2, 0), (1, 2, 0)], 3
    assert (0, 1) in detect_structural_twin_groups(nodes, edges)
    mapping = {0: (0, 0), 1: (0, 1), 2: (0, 2)}
    folded = {n: (pe, (t - 3) % ii, (3 - 1 - t) // ii)
              for n, (pe, t) in mapping.items()}
    allocation = register_allocation(folded, edges, ii, 1, nodes=nodes,
                                     connections={0: {1}, 1: {0}})
    assert allocation["proven_feasible"] is True
