"""Independent WP48 adversarial checks for the WP47 G-Lite v2 proof claims."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/overnight/supervisor"))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))
import stage6_validator
import strict_ra_validator

from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, fixed_ii_witness, minimum_ii_oracle
from src.cgra_direction_g_selective import (
    certified_fanout_lower_bound_v2,
    solve_direction_g_lite_v2_min_ii,
)

CASES = (
    # Degree-zero topology and a noncontiguous node universe.
    ((10, 25, 42, 99), ((10, 25, 0), (42, 99, 1)),
     {0: set(), 1: set(), 2: set()}),
    # Disconnected components on a directed, non-torus topology.
    ((10, 25, 42, 99), ((10, 25, 0), (42, 99, 2)),
     {0: {1}, 1: {2}, 2: set()}),
    # High fanout with parallel dependencies at distinct distances and recurrence.
    ((10, 25, 42, 99), ((10, 25, 0), (10, 42, 1), (10, 42, 2), (10, 99, 0)),
     {0: {1, 2}, 1: {2}, 2: set()}),
    # Dense zero-distance DAG plus d=1 and d=2 recurrences.
    ((10, 25, 42), ((10, 25, 0), (10, 42, 0), (25, 42, 0),
                    (25, 10, 1), (42, 10, 2), (42, 25, 1)),
     {0: {1, 2}, 1: {0, 2}, 2: {0}}),
)
REGISTERS = (0, 1, 2, 4)


def _problem(nodes, edges, links):
    return strict_ra_validator.ProblemSpec(
        list(nodes), {n: "add" for n in nodes}, [], list(edges), set(), set(), [], [], {}, links
    )


def _witness(result, nodes, ii, registers):
    allocation = result["register_allocation"]
    allocation = {
        key: allocation[key]
        for key in ("model", "status", "proven_feasible", "allocation", "graphs", "live_ranges", "outregs")
    }

    def stringify(value):
        if isinstance(value, dict):
            return {str(k): stringify(v) for k, v in value.items()}
        if isinstance(value, (tuple, list)):
            return [stringify(v) for v in value]
        return value

    allocation = stringify(allocation)
    allocation["assignments"] = [
        {"edge": list(edge), **assignment}
        for edge, assignment in result["register_allocation"]["assignments"].items()
    ]
    return {
        "ii": ii,
        "placements": [
            {"node": n, "pe": pe, "cycle": time % ii, "time": time}
            for n, (pe, time) in result["mapping"].items()
        ],
        "horizon": result["horizon"],
        "folded_mapping": {str(n): list(result["folded_mapping"][n]) for n in nodes},
        "register_count": registers,
        "allocation": allocation,
    }


def test_v2_bound_never_refutes_bounded_oracle_witnesses_across_adversarial_cases():
    checks = 0
    for nodes, edges, links in CASES:
        for ii in range(1, 4):
            bound = certified_fanout_lower_bound_v2(nodes, edges, links, ii, ii)
            witness = fixed_ii_witness(
                nodes, edges, links, ii, model="A0", search_budget=2_000_000,
                wall_clock_budget=15,
            )
            assert witness != BOUNDED_UNRESOLVED, (nodes, edges, links, ii)
            assert witness is None or bound == ii, (nodes, edges, links, ii, bound, witness)
            checks += 1
    assert checks == len(CASES) * 3


def test_oracle_minimum_ii_matches_lite_v2_for_all_register_budgets():
    for nodes, edges, links in CASES:
        for registers in REGISTERS:
            expected = minimum_ii_oracle(
                nodes, edges, links, model="A1", registers=registers, max_ii=3,
                search_budget=2_000_000, wall_clock_budget=15,
            )
            assert expected != BOUNDED_UNRESOLVED, (nodes, edges, links, registers)
            result = solve_direction_g_lite_v2_min_ii(
                nodes, edges, links, registers, max_ii=3, enable_stab_sb=False,
                ra_timeout_seconds=10,
            )
            assert result.get("minimum_ii") == expected, (nodes, edges, links, registers, expected, result)


def test_node_relabeling_preserves_oracle_and_bound_results():
    nodes, edges, links = CASES[2]
    renaming = dict(zip(nodes, (99, 10, 42, 25)))
    renamed_nodes = tuple(renaming[n] for n in nodes)
    renamed_edges = tuple((renaming[u], renaming[v], d) for u, v, d in edges)
    for registers in REGISTERS:
        base = minimum_ii_oracle(nodes, edges, links, model="A1", registers=registers,
                                 max_ii=3, search_budget=2_000_000, wall_clock_budget=15)
        renamed = minimum_ii_oracle(renamed_nodes, renamed_edges, links, model="A1", registers=registers,
                                    max_ii=3, search_budget=2_000_000, wall_clock_budget=15)
        assert base != BOUNDED_UNRESOLVED and renamed != BOUNDED_UNRESOLVED
        assert renamed == base
    for ii in range(1, 4):
        assert certified_fanout_lower_bound_v2(nodes, edges, links, ii, ii) == \
            certified_fanout_lower_bound_v2(renamed_nodes, renamed_edges, links, ii, ii)


def test_constructed_witness_passes_independent_ra_validators():
    nodes = CASES[2][0]
    edges = ((10, 25, 0), (10, 42, 0), (10, 99, 0))
    links = CASES[2][2]
    registers = 4
    result = solve_direction_g_lite_v2_min_ii(
        nodes, edges, links, registers, max_ii=3, enable_stab_sb=False,
        ra_timeout_seconds=10,
    )
    assert result.get("minimum_ii") is not None
    witness = _witness(result, nodes, result["minimum_ii"], registers)
    problem = _problem(nodes, edges, links)
    strict_ra_validator.validate_abstract_placement(problem, witness, max_ii=3)
    strict_ra_validator.validate_strict_witness(problem, witness, registers, "research-stage4-ra", max_ii=3)
    stage6_validator.check_allocation(problem, witness, result["mapping"], result["minimum_ii"], registers)


def test_selective_stab_and_solver_optimum_are_relabeling_invariant():
    nodes, edges, links = CASES[1]
    renamed_nodes = (99, 42, 25, 10)
    renaming = dict(zip(nodes, renamed_nodes))
    renamed_edges = tuple((renaming[u], renaming[v], d) for u, v, d in edges)
    base = solve_direction_g_lite_v2_min_ii(
        nodes, edges, links, 2, max_ii=3, enable_stab_sb=True, ra_timeout_seconds=10,
    )
    renamed = solve_direction_g_lite_v2_min_ii(
        renamed_nodes, renamed_edges, links, 2, max_ii=3, enable_stab_sb=True,
        ra_timeout_seconds=10,
    )
    expected = minimum_ii_oracle(
        nodes, edges, links, model="A1", registers=2, max_ii=3,
        search_budget=2_000_000, wall_clock_budget=15,
    )
    assert expected != BOUNDED_UNRESOLVED
    assert base.get("minimum_ii") == renamed.get("minimum_ii") == expected
    assert base["runtime_feature_trace"]["direction_g_v2"]["stab_enabled"] is True
