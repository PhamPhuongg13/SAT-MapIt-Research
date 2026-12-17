"""Direction F (SB-Twin + SB-Stab) differential oracle, adversarial, and validator tests."""

import json
import subprocess
import sys
from pathlib import Path

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_symmetry_breaking import (
    compute_stabilizer_neighbor_orbits,
    detect_structural_twin_groups,
    iter_compact_c3_with_twin_sb,
    solve_o6_sb_min_ii,
)

ROOT = Path(__file__).resolve().parents[2]


def make_torus_connections(rows, cols):
    conn = {}
    for r in range(rows):
        for c in range(cols):
            p = r * cols + c
            conn[p] = {
                ((r - 1) % rows) * cols + c,
                ((r + 1) % rows) * cols + c,
                r * cols + ((c - 1) % cols),
                r * cols + ((c + 1) % cols),
            }
    return conn


def _mesh_2x2():
    return {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}}


def _directed_asym_3():
    return {0: {1}, 1: {2}, 2: {0}}


def _torus_2x2():
    return make_torus_connections(2, 2)


def _torus_3x3():
    return make_torus_connections(3, 3)


def test_differential_oracle_32_cases_a0_and_a1():
    t2 = _torus_2x2()
    m2 = _mesh_2x2()
    da = _directed_asym_3()
    k2 = {0: {1}, 1: {0}}

    cases = [
        # (nodes, edges, links, model, registers, max_ii)
        ([0, 1, 2], [(0, 1, 0), (0, 2, 0)], k2, "A0", None, 4),
        ([0, 1, 2], [(0, 1, 0), (0, 2, 0)], k2, "A1", 1, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)], t2, "A0", None, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)], t2, "A1", 2, 4),
        ([0, 1, 2, 3, 4], [(0, 1, 0), (0, 2, 0), (0, 3, 0), (0, 4, 0)], t2, "A1", 2, 5),
        ([0, 1, 2, 3, 4], [(0, 1, 0), (0, 2, 0), (0, 3, 0), (3, 4, 0)], t2, "A1", 2, 4),
        ([0, 1, 2, 3, 4], [(0, 1, 0), (0, 2, 0), (3, 1, 0), (3, 2, 0), (4, 0, 1)], m2, "A1", 2, 4),
        ([0, 1], [(0, 1, 2)], k2, "A0", None, 3),  # HIGH-03 counterexample
        ([0, 1], [(0, 0, 1), (0, 1, 0)], k2, "A0", None, 3),
        ([0, 1, 2], [(0, 0, 1), (1, 1, 1), (2, 0, 0), (2, 1, 0)], k2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 1), (1, 3, 0), (2, 3, 0)], k2, "A1", 2, 4),
        ([0, 1, 2], [(0, 1, 0), (1, 2, 0), (2, 0, 1)], k2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 1), (0, 2, 0), (0, 3, 0), (3, 1, 0)], k2, "A1", 2, 4),
        ([0, 1, 2], [(0, 1, 0), (1, 0, 1), (1, 2, 0), (2, 1, 1)], k2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)], da, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (1, 2, 0), (2, 3, 0), (3, 0, 2)], da, "A1", 2, 4),
        ([0, 1, 2, 3, 4], [(0, 1, 0), (0, 2, 0), (1, 3, 0), (2, 3, 0), (3, 4, 0)], m2, "A1", 2, 4),
        ([0, 1, 2, 3, 4], [(0, 1, 0), (0, 2, 0), (0, 3, 0), (1, 4, 0), (2, 4, 0)], t2, "A1", 1, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (1, 3, 1), (2, 3, 1)], t2, "A1", 2, 4),
        ([0, 1, 2, 3, 4, 5], [(0, 1, 0), (0, 2, 0), (0, 3, 0), (4, 5, 0)], t2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 1), (0, 2, 1), (0, 3, 1)], k2, "A0", None, 4),
        ([0, 1, 2, 3], [(0, 1, 1), (0, 2, 1), (0, 3, 1)], k2, "A1", 1, 4),
        ([0, 1, 2], [(0, 1, 0), (0, 2, 0), (1, 1, 1), (2, 2, 1)], m2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0), (1, 1, 2), (2, 2, 2), (3, 3, 2)], t2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (1, 2, 0), (2, 0, 1), (3, 0, 0)], t2, "A1", 2, 4),
        ([0, 1, 2, 3, 4], [(0, 2, 0), (0, 3, 0), (1, 2, 0), (1, 3, 0), (2, 4, 0), (3, 4, 0)], t2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (2, 3, 0)], k2, "A1", 1, 4),  # disconnected twin chains
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)], _torus_3x3(), "A1", 2, 3),
        ([0, 1, 2, 3, 4], [(0, 1, 0), (0, 2, 0), (0, 3, 0), (0, 4, 1)], t2, "A1", 2, 4),
        ([0, 1, 2, 3], [(0, 1, 0), (1, 2, 0), (2, 3, 0)], k2, "A0", None, 3),
        ([0, 1], [(0, 1, 0)], k2, "A1", 1, 2),  # II=1 case
        ([0, 1, 2], [(0, 1, 0), (0, 2, 0), (1, 0, 1), (2, 0, 1)], m2, "A1", 2, 4),
    ]
    assert len(cases) == 32

    configs = [
        ("o6_sb_twin", dict(enable_twin_sb=True, enable_stab_sb=False, enable_b2=False)),
        ("o6_sb_stab", dict(enable_twin_sb=False, enable_stab_sb=True, enable_b2=False)),
        ("o6_sb", dict(enable_twin_sb=True, enable_stab_sb=True, enable_b2=False)),
        ("o6_b2_sb", dict(enable_twin_sb=True, enable_stab_sb=True, enable_b2=True)),
    ]

    for idx, (nodes, edges, links, model, regs, max_ii) in enumerate(cases):
        expected = minimum_ii_oracle(nodes, edges, links, model=model, registers=regs, max_ii=max_ii)
        for label, kw in configs:
            actual = solve_o6_sb_min_ii(
                nodes, edges, links, regs, min_ii=1, max_ii=max_ii,
                ra_timeout_seconds=2.0, **kw,
            )
            assert actual["minimum_ii"] == expected, (
                f"Case {idx} ({label}) mismatch: expected {expected}, got {actual['minimum_ii']}"
            )


def test_adversarial_compatibility_and_directed_stabilizer():
    # Directed asymmetric 3-PE cycle: Stab(0) = {identity}, so all candidate PEs remain.
    da = _directed_asym_3()
    reps = compute_stabilizer_neighbor_orbits(da, 0, {1, 2})
    assert reps == [1, 2]

    # 4x4 torus: Stab(0) reduces 4 orthogonal neighbors {1, 3, 4, 12} to 1 representative!
    t4 = make_torus_connections(4, 4)
    reps_t4 = compute_stabilizer_neighbor_orbits(t4, 0, t4[0])
    assert len(reps_t4) == 1

    # Highest-degree node is a twin: {0, 1} are twins, both connect to {2, 3, 4}.
    nodes = [0, 1, 2, 3, 4]
    edges = [(0, 2, 0), (0, 3, 0), (0, 4, 0), (1, 2, 0), (1, 3, 0), (1, 4, 0)]
    twins = detect_structural_twin_groups(nodes, edges)
    assert (0, 1) in twins and (2, 3, 4) in twins
    res = solve_o6_sb_min_ii(nodes, edges, t4, 4, min_ii=1, max_ii=4, ra_timeout_seconds=2.0)
    assert res["minimum_ii"] is not None

    # Twin pigeonhole: 3 twins with only 2 placement coordinates -> emits UNSAT [].
    placements = {0: [1, 2], 1: [3, 4], 2: [5, 6]}
    var_info = {
        1: (0, 0, 0, 0), 2: (0, 1, 0, 0),
        3: (1, 0, 0, 0), 4: (1, 1, 0, 0),
        5: (2, 0, 0, 0), 6: (2, 1, 0, 0),
    }
    stats = {}
    clauses = list(iter_compact_c3_with_twin_sb(
        placements, var_info, [], {0: {1}, 1: {0}}, 1, 7,
        twin_groups=[(0, 1, 2)], stats=stats,
    ))
    assert [] in clauses


def test_o6_sb_official_runner_strict_validator(tmp_path):
    for name, path, expected_ii in [
        ("near_star-24", ROOT / "docs/autonomous_overnight/20261216t1630z/inputs/near_star-24.json", 5),
        ("high_fanout-24", ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs/high_fanout-24.json", 6),
        ("sha11", ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs/sha11.json", 8),
    ]:
        out_dir = tmp_path / name
        proc = subprocess.run([
            sys.executable, "-m", "src.cgra_a1_official_runner",
            "--input-json", str(path), "--variant", "o6_sb", "--model", "A1",
            "--register-count", "4", "--max-ii", "12", "--wall-timeout", "10",
            "--ra-timeout", "2", "--output-dir", str(out_dir),
        ], cwd=ROOT, capture_output=True, text=True, timeout=30)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        rec = json.loads((out_dir / "trial_record.json").read_text())
        assert rec["search_status"] == "PROVEN_FEASIBLE"
        assert rec["minimum_ii"] == expected_ii
        assert rec["independent_validation"] is True
