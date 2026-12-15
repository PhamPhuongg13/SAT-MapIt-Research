"""Differential checks against an absolute-time mapping and physical RA oracle."""

import pytest

from src.cgra_diff_oracle_o28_o29 import (
    challenge_set, deterministic_cases, fixed_ii_oracle, minimum_ii_oracle,
)
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.cgra_ra_core_o10 import solve_minimum_ii_o10
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE


@pytest.mark.parametrize("case", deterministic_cases()[:5], ids=lambda case: case[0])
def test_absolute_oracle_boundary_and_topology_cases(case):
    _, nodes, edges, links, registers, max_ii = case
    answers = [fixed_ii_oracle(nodes, edges, links, ii, registers)
               for ii in range(1, max_ii + 1)]
    expected = next((ii for ii, witness in enumerate(answers, 1) if witness), None)
    assert minimum_ii_oracle(nodes, edges, links, registers, max_ii) == expected


@pytest.mark.parametrize("case", [deterministic_cases()[0], deterministic_cases()[3], deterministic_cases()[4]],
                         ids=lambda case: case[0])
def test_o0_o6_o9_o10_match_exhaustive_oracle(case):
    name, nodes, edges, links, registers, max_ii = case
    expected = minimum_ii_oracle(nodes, edges, links, registers, max_ii)
    args = (nodes, edges, links, registers)
    results = [
        solve_v3_adaptive_min_ii(*args, max_ii=max_ii, policy_override="always_eager"),
        solve_compact_min_ii(*args, max_ii=max_ii, variant="O6"),
        solve_progressive_min_ii(*args, max_ii=max_ii),
        solve_minimum_ii_o10(*args, max_ii=max_ii, mode="RA-2"),
    ]
    assert all(result["status"] == STATUS_PROVEN_FEASIBLE for result in results), name
    assert [result["minimum_ii"] for result in results] == [expected] * len(results), name


def test_deterministic_fuzzer_replays_and_covers_required_shapes():
    first = deterministic_cases(seed=28029, count=12)
    assert first == deterministic_cases(seed=28029, count=12)
    labels = {row[0] for row in first}
    assert {"sparse_disconnected", "directed_one_way", "parallel_self_positive",
            "boundary_ii", "high_distance"} <= labels
    assert len(first) == 17


def test_challenge_generator_has_requested_scale_and_families():
    cases = challenge_set()
    assert {case["expected_pressure"] for case in cases} >= {
        "hard_unsat", "large_encoding", "high_fanout", "ra_stress", "hall_bottleneck"
    }
    assert all(32 <= len(case["nodes"]) <= 48 for case in cases)
    assert {tuple(case["grid"]) for case in cases} == {(4, 4), (6, 6), (8, 8)}
    assert all(case["max_ii"] >= 16 and
               len(case["connections"]) * case["max_ii"] >= len(case["nodes"])
               for case in cases)
    hard_unsat = cases[0]
    assert hard_unsat["expected_outcome"] == "UNSAT"
    assert (len(hard_unsat["nodes"]) - 1, len(hard_unsat["nodes"]) - 1, 0) in hard_unsat["edges"]
    resized = challenge_set(sizes={"high_fanout": 34})
    assert len(resized[2]["nodes"]) == 34
