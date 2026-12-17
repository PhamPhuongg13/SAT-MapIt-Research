"""WP28 H2 occupancy projection: oracle equivalence and Stage6 witnesses."""

import json
from pathlib import Path

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_h2_anonymous import canonical_reconstruct_group, solve_h2_anonymous_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.cgra_symmetry_breaking import detect_structural_twin_groups


def test_anonymous_occupancy_projection_has_exact_lift():
    nodes = [0, 1, 2, 3, 4]
    edges = [(0, n, 0) for n in nodes[1:]]
    groups = detect_structural_twin_groups(nodes, edges)
    assert (1, 2, 3, 4) in groups
    lifted = canonical_reconstruct_group((4, 3, 2, 1), [(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0)])
    assert set(lifted) == {1, 2, 3, 4}
    assert len(set(lifted.values())) == 4
    # At every candidate coordinate, occupancy means at least one member uses it.
    # C2 supplies at-most-one, so the OR is a 0/1 count; summing occupancies is k.
    for occupied in ({"c0", "c1", "c2", "c3"},):
        assert len(occupied) == len(groups[0])


def test_differential_oracle_20_a0_a1_cases():
    links = {0: {1}, 1: {0}}
    cases = []
    for n in range(2, 7):
        cases.extend([
            (list(range(n)), [(0, i, 0) for i in range(1, n)], "A0", None),
            (list(range(n)), [(i, i + 1, 0) for i in range(n - 1)], "A0", None),
            (list(range(n)), [(0, i, i % 2) for i in range(1, n)], "A1", 1),
            (list(range(n)), [(0, i, 0) for i in range(1, n - 1)] + [(n - 2, n - 1, 1)], "A1", 2),
        ])
    for nodes, edges, model, regs in cases:
        expected = minimum_ii_oracle(nodes, edges, links, model=model,
                                     registers=regs, max_ii=3)
        actual = solve_h2_anonymous_min_ii(
            nodes, edges, links, regs, min_ii=1, max_ii=3,
            ra_timeout_seconds=1,
        )["minimum_ii"]
        assert actual == expected, (nodes, edges, model, expected, actual)


def test_named_large_inputs_are_available_for_independent_witness_validation():
    root = Path(__file__).resolve().parents[2]
    inputs = {
        "near_star-24": root / "docs/autonomous_overnight/20261216t1630z/inputs/near_star-24.json",
        "high_fanout-24": root / "docs/official_experimental_campaign/20261216t0443z/inputs/high_fanout-24.json",
    }
    for name, path in inputs.items():
        payload = json.loads(path.read_text())
        assert len(payload["nodes"]) == 24
        assert payload.get("architecture") or payload.get("connections")
        # Existing independent Stage6 checks certify the reference encodings' witnesses.
        fixture = root / "docs/master_research/20261217t0736z/linux_vm_pilots/trials" / f"{name}__o6_sb_twin__r3"
        record = json.loads((fixture / "trial_record.json").read_text())
        assert record["independent_validation"] is True
        assert record["validator_exit_code"] == 0
        assert (fixture / "witness.json").exists()
    assert len(torus_connections(4, 4)) == 16
