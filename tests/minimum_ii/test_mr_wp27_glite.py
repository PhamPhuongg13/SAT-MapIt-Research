"""WP27 G-Lite bound, differential, and Stage6 regressions."""

import json
import subprocess
import sys
from pathlib import Path

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_g_selective import (
    certified_fanout_lower_bound, dir_g_bound_sbtwin, dir_g_lite,
)

ROOT = Path(__file__).resolve().parents[2]
T2 = {0: {1}, 1: {0}}


def _cases():
    cases = []
    for n in range(2, 6):
        nodes = list(range(n))
        cases.extend((nodes, edges) for edges in (
            [(i, i + 1, 0) for i in range(n - 1)],
            [(0, i, 0) for i in range(1, n)],
            [(0, i, i % 2) for i in range(1, n)],
        ))
    for mask in range(13):
        code, edges = mask, []
        for u, v in ((0, 1), (1, 2), (0, 2)):
            digit, code = code % 3, code // 3
            if digit:
                edges.append((u, v, digit - 1))
        cases.append(([0, 1, 2], edges))
    return cases


def test_differential_oracle_25_cases():
    assert len(_cases()) >= 25
    for nodes, edges in _cases():
        expected = minimum_ii_oracle(nodes, edges, T2, model="A0", max_ii=5)
        for solver in (dir_g_lite, dir_g_bound_sbtwin):
            result = solver(nodes, edges, T2, min_ii=1, max_ii=5, ra_timeout_seconds=2)
            assert result["minimum_ii"] == expected, (solver.__name__, nodes, edges, expected, result)
            assert certified_fanout_lower_bound(nodes, edges, T2, 1, 5) <= expected


def test_same_pe_ii1_and_nonstar_fanout_are_certified():
    one_pe = {0: set()}
    nodes, edges = ["p", "c"], [("p", "c", 0)]
    assert certified_fanout_lower_bound(nodes, edges, one_pe, 1, 3) == 2
    nodes = list(range(5))
    edges = [(0, 1, 0), (0, 2, 0), (1, 3, 0), (2, 4, 0)]
    lb = certified_fanout_lower_bound(nodes, edges, T2, 1, 5)
    assert 1 <= lb <= minimum_ii_oracle(nodes, edges, T2, model="A0", max_ii=5)


def test_stage6_validator_checks_new_variants(tmp_path):
    source = ROOT / "docs/autonomous_overnight/20261216t1630z/inputs/near_star-24.json"
    for variant in ("dir_g_bound_sbtwin", "dir_g_lite"):
        out = tmp_path / variant
        proc = subprocess.run([
            sys.executable, "-m", "src.cgra_a1_official_runner", "--input-json", str(source),
            "--variant", variant, "--model", "A1", "--max-ii", "12",
            "--wall-timeout", "90", "--ra-timeout", "5", "--output-dir", str(out),
        ], cwd=ROOT, capture_output=True, text=True, timeout=100)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        record = json.loads((out / "trial_record.json").read_text())
        assert record["independent_validation"] is True, record
