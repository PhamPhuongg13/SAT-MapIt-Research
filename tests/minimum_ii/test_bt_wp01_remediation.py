"""Regression checks for dynamic validator loading and the temporal ablation."""

import sys

from src.cgra_a1_official_runner import _solve
from .test_exp_wp02_a1_runner import (
    test_official_a1_runner_exports_independently_validated_witness as check_cli_witness,
)
from .test_recovery_wp12_15_diff_v3 import _modules


def test_dynamically_loaded_validators_are_registered():
    for module in _modules():
        assert sys.modules[module.__name__] is module


def test_temporal_only_checks_fixed_placement_without_o6_fallback():
    # Sorted PE order fixes 0 -> 0 and 1 -> 1. The only cross-PE link is reversed.
    # O6 can swap the placements, but temporal-only cannot change the PEs.
    args = ([0, 1], [(0, 1, 0)], {0: set(), 1: {0}}, "A0", None, 1, 5, 4, 2, 42)

    temporal_only = _solve("exact_temporal_only", *args)
    assert temporal_only["status"] == "UNKNOWN"
    assert temporal_only["minimum_ii"] is None
    assert temporal_only["unresolved_ii"] == 1
    assert temporal_only["reason"] == "FIXED_PLACEMENT_EXHAUSTED"

    temporal_o6 = _solve("exact_temporal_o6", *args)
    assert temporal_o6["status"] == "PROVEN_FEASIBLE"
    assert temporal_o6["minimum_ii"] == 1
    assert temporal_o6["mapping"][0][0] == 1
    assert temporal_o6["mapping"][1][0] == 0


def test_temporal_only_exports_an_independently_validated_a1_witness(tmp_path):
    check_cli_witness(tmp_path, "exact_temporal_only")
