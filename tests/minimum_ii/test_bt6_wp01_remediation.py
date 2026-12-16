"""Focused checks for WP06 runner registration and benchmark reproducibility."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from src import cgra_a1_official_runner as runner
from .test_exp_wp02_a1_runner import (
    test_official_a1_runner_exports_independently_validated_witness as check_cli_witness,
)
from .test_recovery_wp12_15_diff_v3 import _modules

ROOT = Path(__file__).resolve().parents[2]


def test_dynamically_loaded_validators_are_registered():
    for module in _modules():
        assert sys.modules[module.__name__] is module


def test_temporal_only_checks_fixed_placement_without_o6_fallback():
    args = ([0, 1], [(0, 1, 0)], {0: set(), 1: {0}}, "A0", None, 1, 5, 4, 2, 42)
    temporal_only = runner._solve("exact_temporal_only", *args)
    assert temporal_only["status"] == "UNKNOWN"
    assert temporal_only["minimum_ii"] is None
    assert temporal_only["unresolved_ii"] == 1
    assert temporal_only["reason"] == "FIXED_PLACEMENT_EXHAUSTED"
    temporal_o6 = runner._solve("exact_temporal_o6", *args)
    assert temporal_o6["status"] == "PROVEN_FEASIBLE"
    assert temporal_o6["minimum_ii"] == 1
    assert temporal_o6["mapping"][0][0] == 1
    assert temporal_o6["mapping"][1][0] == 0


def test_temporal_only_exports_an_independently_validated_a1_witness(tmp_path):
    check_cli_witness(tmp_path, "exact_temporal_only")


def test_o6_b_dispatches_through_unified_b_direction(monkeypatch):
    import src.cgra_bt_unified as unified
    seen = {}

    def solve(*args, **kwargs):
        seen.update(kwargs)
        return {"status": "UNKNOWN"}

    monkeypatch.setattr(unified, "solve_unified_min_ii", solve)
    assert runner._solve("o6_b", [0], [], {0: set()}, "A0", None, 3, 1, 2, 1, 42) == {"status": "UNKNOWN"}
    assert seen["directions"] == "B"


def test_canonical_topology_hash_ignores_mapping_order():
    first = runner.canonical_topology_hash(2, 2, {0: {1, 2}, 1: {0}, 2: {0}, 3: set()})
    second = runner.canonical_topology_hash(2, 2, {3: set(), 2: {0}, 1: {0}, 0: {2, 1}})
    assert first == second
    assert len(first) == 64


def test_benchmark_cli_smoke_writes_independent_ledger(tmp_path):
    output = tmp_path / "smoke"
    result = subprocess.run([
        sys.executable, "scripts/run_bt_wp06_benchmark.py", "--smoke",
        "--variant", "o6_b", "--max-ii", "4", "--timeout", "20",
        "--output-prefix", str(output),
    ], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    rows = [json.loads(line) for line in output.with_suffix(".jsonl").read_text().splitlines()]
    assert len(rows) == 1
    assert rows[0]["independent_validation"] is True
    assert rows[0]["solver_reported_minimum_ii"] == rows[0]["independently_certified_minimum_ii"]
    assert rows[0]["canonical_topology_hash"]
