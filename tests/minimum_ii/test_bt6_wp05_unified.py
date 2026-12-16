"""WP06 unified dispatch, oracle soundness, and independent witness checks."""

import json
import random

import pytest

from docs.overnight.independent_review.remediation.strict_ra_validator import (
    ProblemSpec, validate_abstract_placement,
)
from docs.overnight.supervisor.stage6_validator import check_allocation
from src.cgra_a1_official_runner import _allocation_witness, _parser
from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, minimum_ii_oracle
from src.cgra_bt6_unified import FACTORIAL_MODES, MODES, solve_unified_min_ii
from src.cgra_bt6_direction_c2_bounds import certified_c2_lower_ii_bound
from src.cgra_bt6_direction_b2_propagation import b2_propagate_domains
from src.cgra_physical_stage6 import torus_connections


NODES = (0, 1, 2, 3)
EDGES = ((0, 1, 0), (0, 2, 0), (1, 3, 0), (2, 3, 0))
LINKS = torus_connections(2, 2)


def _check_a1_witness(nodes, edges, links, registers, result):
    ii = result["minimum_ii"]
    problem = ProblemSpec(
        nodes=list(nodes), opcodes=dict.fromkeys(nodes, "add"), branch_nodes=[],
        edges=list(edges), livein_nodes=set(), liveout_nodes=set(), livein_edges=[],
        liveout_edges=[], constants_by_dst={}, neighbors=links,
    )
    witness = json.loads(json.dumps({
        "ii": ii, "register_count": registers, "horizon": result["horizon"],
        "placements": [{"node": n, "pe": pe, "cycle": t % ii, "time": t}
                       for n, (pe, t) in result["mapping"].items()],
        "folded_mapping": {str(n): list(v) for n, v in result["folded_mapping"].items()},
        "allocation": _allocation_witness(result.get("register_allocation")),
    }))
    checked_ii, mapping = validate_abstract_placement(problem, witness, max_ii=ii)
    assert checked_ii == ii
    check_allocation(problem, witness, mapping, ii, registers)


@pytest.mark.parametrize("mode", MODES)
def test_each_registered_unified_mode_returns_independently_validated_a1_witness(mode):
    result = solve_unified_min_ii(NODES, EDGES, LINKS, 4, mode=mode,
                                  max_ii=6, wall_timeout=5)
    assert result["wp06_mode"] == mode
    assert result["status"] == "PROVEN_FEASIBLE"
    _check_a1_witness(NODES, EDGES, LINKS, 4, result)


def test_factorial_modes_are_registered_and_keep_exact_minimum():
    parser = _parser()
    choices = parser._option_string_actions["--variant"].choices
    assert set(FACTORIAL_MODES) <= set(choices)
    expected = minimum_ii_oracle(NODES, EDGES, LINKS, model="A0", max_ii=6)
    for mode in FACTORIAL_MODES:
        result = solve_unified_min_ii(NODES, EDGES, LINKS, None, mode=mode, max_ii=6)
        assert result["minimum_ii"] == expected


def test_a2_b2_and_c2_bounds_do_not_false_prune_bounded_oracle_cases():
    rng = random.Random(6060207)
    checked = 0
    for case in range(16):
        n = 3 + case % 2
        nodes = tuple(range(n))
        edges = [(u, v, 0) for u in nodes for v in nodes
                 if u < v and rng.random() < 0.28]
        if case % 3 == 0:
            edges.append((n - 1, 0, 1))
        if not edges:
            edges = [(0, 1, 0)]
        links = {0: {1}, 1: {0}}
        registers = case % 3
        oracle = minimum_ii_oracle(nodes, edges, links, model="A1", registers=registers,
                                   max_ii=5, search_budget=2_000_000)
        assert oracle != BOUNDED_UNRESOLVED
        bound = certified_c2_lower_ii_bound(nodes, edges, links, registers, max_ii=5)
        if isinstance(oracle, int):
            assert bound <= oracle
            for mode in ("o6_a2", "o6_b2", "o6_c2", "o6_b2_c2"):
                result = solve_unified_min_ii(nodes, edges, links, registers, mode=mode,
                                              max_ii=5, wall_timeout=5)
                assert result["minimum_ii"] == oracle, (case, mode)
        checked += 1
    assert checked == 16
    assert not b2_propagate_domains(NODES, EDGES, LINKS, 3)["empty"]
