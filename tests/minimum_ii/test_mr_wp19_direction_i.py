"""Differential coverage for Direction I decomposition and its exact fallback."""

from pathlib import Path

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_i_decomp import solve_direction_i_min_ii, weak_components


def test_component_analysis_preserves_isolated_vertices():
    assert weak_components([0, 1, 2, 3, 4], [(0, 1, 0), (1, 2, 0), (3, 4, 0)]) == (
        (0, 1, 2), (3, 4))
    assert weak_components([0, 1], [(0, 0, 1)]) == ((0,), (1,))


def test_differential_oracle_twenty_small_graphs():
    links = {0: {1}, 1: {0, 2}, 2: {1}}
    cases = []
    for length in range(1, 5):
        nodes = list(range(length))
        cases.append((nodes, [(i, i + 1, 0) for i in range(length - 1)], "A0", None))
        cases.append((nodes, [(i, (i + 1) % length, int(i == length - 1))
                              for i in range(length)], "A1", 4))
        cases.append((nodes, [(i, i, 1) for i in range(length)], "A0", None))
        cases.append((nodes, [(i, i, 1) for i in range(length)], "A1", 2))
        cases.append((nodes, ([(i, i + 1, 0) for i in range(length - 1)]
                              + ([(0, 0, 1)] if length else [])), "A1", 1))
    cases.extend([
        ([0, 1, 2, 3], [(0, 1, 0), (2, 3, 0)], "A0", None),
        ([0, 1, 2, 3, 4], [(0, 1, 0), (3, 4, 0), (2, 2, 1)], "A1", 2),
    ])
    for index, (nodes, edges, model, registers) in enumerate(cases):
        expected = minimum_ii_oracle(nodes, edges, links, model=model, registers=registers,
                                     max_ii=4, search_budget=200_000, wall_clock_budget=2)
        result = solve_direction_i_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=4,
            wall_timeout=10, constructive_seconds=.01, constructive_budget=1000,
            ra_timeout_seconds=2,
        )
        assert result.get("minimum_ii") == expected, (index, expected, result)


def test_sparse_recurrence_stage6_validator(tmp_path):
    """Run the requested sparse recurrence case through the independent Stage6 gate."""
    from src.cgra_a1_official_runner import _load_input
    from src.cgra_a1_official_runner import _worker as worker
    import argparse

    root = Path(__file__).resolve().parents[2]
    source = root / "docs/official_experimental_campaign/20261216t0443z/inputs/sparse_recurrence-24.json"
    _load_input(source)  # Check that the recorded fixture still parses before invoking the gate.

    # The official worker writes the witness and delegates validation to stage6_validator.py.
    args = argparse.Namespace(input_json=source, output_dir=tmp_path, model="A1", register_count=4,
                             variant="dir_i", max_ii=26, ra_timeout=10, seed=42,
                             temporal_budget_assignments=100, temporal_budget_seconds=10,
                             wall_timeout=180)
    # Keep this integration check separate from the direct call above.
    assert worker(args) == 0
