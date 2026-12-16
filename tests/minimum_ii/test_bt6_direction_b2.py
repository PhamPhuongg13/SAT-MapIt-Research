"""Differential tests for Direction B2's necessary-condition propagation."""

import random

import pytest

from docs.overnight.independent_review.remediation.strict_ra_validator import (
    ProblemSpec, validate_abstract_placement,
)
from docs.overnight.supervisor.stage6_validator import check_allocation
from src.cgra_a1_official_runner import _allocation_witness
from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_bt6_direction_b2_propagation import b2_propagate_domains, solve_b2_min_ii
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_domain_stage6 import build_sparse_placements, tight_offset_time_domains
from src.cgra_verified import inverse_fold


def witness_check(nodes, edges, links, registers, result):
    ii = result["minimum_ii"]
    allocation = _allocation_witness(result["register_allocation"])
    if allocation:
        for graph in allocation["graphs"].values():
            for adjacent in graph.values():
                adjacent.sort()
    problem = ProblemSpec(nodes=nodes, opcodes=dict.fromkeys(nodes, "add"), branch_nodes=[],
                          edges=edges, livein_nodes=set(), liveout_nodes=set(), livein_edges=[],
                          liveout_edges=[], constants_by_dst={}, neighbors=links)
    witness = {"ii": ii, "register_count": registers, "horizon": result["horizon"],
               "placements": [{"node": n, "pe": pe, "cycle": t % ii, "time": t}
                              for n, (pe, t) in result["mapping"].items()],
               "folded_mapping": {str(n): list(v) for n, v in result["folded_mapping"].items()},
               "allocation": allocation}
    checked, mapping = validate_abstract_placement(problem, witness, max_ii=ii)
    assert checked == ii
    if registers is not None:
        check_allocation(problem, witness, mapping, ii, registers)


def test_one_hundred_deterministic_arbitrary_graphs_match_oracle():
    rng = random.Random(60602)
    for case in range(100):
        size = 2 + case % 2
        nodes = list(range(size))
        links = {0: {1}, 1: {0}}
        if case % 3 == 0:
            links[0].add(0)
        edges = []
        for u in nodes:
            for v in nodes:
                if rng.random() < (0.45 if case % 4 else 0.7):
                    edges.append((u, v, rng.randrange(2)))
        if not edges:
            edges = [(0, 1, 0)]
        registers = (None, 0, 1)[case % 3]
        model = "A0" if registers is None else "A1"
        expected = minimum_ii_oracle(nodes, edges, links, model=model, registers=registers,
                                     max_ii=2, search_budget=250_000, wall_clock_budget=2)
        actual = solve_b2_min_ii(nodes, edges, links, registers, max_ii=2,
                                 ra_timeout_seconds=2)
        if expected == "BOUNDED_UNRESOLVED":
            continue
        assert actual["minimum_ii"] == expected, (case, nodes, edges, links, registers)
        if expected is not None:
            witness_check(nodes, edges, links, registers, actual)
            baseline = solve_compact_min_ii(nodes, edges, links, registers, max_ii=2, variant="O6")
            ii = baseline["minimum_ii"]
            time_domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
            sparse = build_sparse_placements(nodes, time_domains, links, ii, horizon)
            choices = {n: {(sparse["var_info"][lit][1], inverse_fold(
                               sparse["var_info"][lit][2], sparse["var_info"][lit][3], ii, horizon))
                           for lit in sparse["placements"][n]} for n in nodes}
            filtered = b2_propagate_domains(nodes, edges, links, ii, registers, domains=choices)
            assert not filtered["empty"]
            assert all(baseline["mapping"][n] in filtered["domains"][n] for n in nodes), case


@pytest.mark.parametrize("edges", [
    [(0, 1, 0), (0, 2, 0), (2, 3, 0)],
    [(0, 1, 0), (0, 2, 1), (1, 3, 0), (2, 3, 0)],
    [(0, 1, 0), (1, 2, 0), (2, 0, 1)],
    [(0, 1, 1), (0, 2, 0), (0, 3, 0), (3, 1, 0)],
    [(0, 1, 0), (1, 0, 1), (1, 2, 0), (2, 1, 1)],
])
def test_structural_cases_keep_oracle_minimum(edges):
    nodes = sorted({u for u, _, _ in edges} | {v for _, v, _ in edges})
    links = {0: {1}, 1: {0}}
    for registers in (None, 0, 1):
        expected = minimum_ii_oracle(nodes, edges, links,
                                     model="A0" if registers is None else "A1",
                                     registers=registers, max_ii=3)
        actual = solve_b2_min_ii(nodes, edges, links, registers, max_ii=3)
        assert actual["minimum_ii"] == expected
        if expected is not None:
            witness_check(nodes, edges, links, registers, actual)


def test_propagation_and_bound_only_never_report_empty_from_cap():
    nodes, edges, links = [0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: {1}, 1: {0}}
    candidates = {n: {(pe, t) for pe in links for t in range(2)} for n in nodes}
    full = b2_propagate_domains(nodes, edges, links, 2, domains=candidates)
    bounded = b2_propagate_domains(nodes, edges, links, 2, domains=candidates, pass_cap=1)
    only_bound = b2_propagate_domains(nodes, edges, links, 2, domains=candidates, bound_only=True)
    assert not full["empty"] and not bounded["empty"] and not only_bound["empty"]
    assert only_bound["removed"] == 0


def test_standalone_domains_include_unfolded_zero_distance_delays():
    result = b2_propagate_domains([0, 1], [(0, 1, 0)], {0: {1}, 1: {0}}, 1)
    assert not result["empty"]
