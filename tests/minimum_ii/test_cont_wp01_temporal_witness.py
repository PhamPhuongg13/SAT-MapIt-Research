"""Regression for complete temporal A1 witnesses."""

import json
from pathlib import Path
import subprocess
import sys

from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE


ROOT = Path(__file__).resolve().parents[2]
SUPERVISOR = ROOT / "docs/overnight/supervisor"
ORACLE = ROOT / "docs/overnight/independent_review/remediation"


def test_exact_temporal_a1_witness_keeps_allocator_horizon_and_passes_independent_validator(tmp_path):
    nodes = (0, 1, 2)
    edges = ((0, 1, 0),)
    links = {0: {0}}
    result = solve_exact_temporal_min_ii(nodes, edges, links, 4, max_ii=4)

    assert result["status"] == STATUS_PROVEN_FEASIBLE
    assert result.get("portfolio_trace", {}).get("phase") != "fallback"
    assert isinstance(result.get("horizon"), int) and result["horizon"] > 0
    assert result["folded_mapping"] == {
        node: (pe, (time - result["horizon"]) % result["minimum_ii"],
               (result["horizon"] - 1 - time) // result["minimum_ii"])
        for node, (pe, time) in result["mapping"].items()
    }
    allocation = result["register_allocation"]
    assert allocation["status"] == STATUS_PROVEN_FEASIBLE
    assert allocation["proven_feasible"] is True
    assert allocation["live_ranges"]
    legacy_horizon = max(time for _, time in result["mapping"].values()) + 1
    assert legacy_horizon != result["horizon"]

    case = tmp_path / "sha11"
    case.mkdir()
    for role, content in {
        "nodes": "0 add\n1 add\n2 add\n",
        "edges": "0 1 0 1\n",
        "liveinnodes": "", "liveoutnodes": "", "livein_edges": "",
        "liveout_edges": "", "constants": "",
    }.items():
        (case / f"sha11_{role}").write_text(content)
    architecture = tmp_path / "architecture.json"
    architecture.write_text(json.dumps({
        "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
        "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1,
        "edge_latency_cycles": 1, "same_pe_storage": "abstract_unbounded",
        "read_before_write": True,
    }))

    sys.path.insert(0, str(SUPERVISOR))
    from stage6_v2_adapter import _format_a1_witness

    witness = _format_a1_witness(
        result["minimum_ii"], 4, result["horizon"], result["mapping"],
        result["folded_mapping"], allocation,
    )
    witness_path = tmp_path / "witness.json"

    # Reproduce the old worker adaptation: without the returned horizon it
    # guesses max(absolute_time)+1, invalidating the allocator lifetime evidence.
    legacy_folded = {
        node: (pe, (time - legacy_horizon) % result["minimum_ii"],
               (legacy_horizon - 1 - time) // result["minimum_ii"])
        for node, (pe, time) in result["mapping"].items()
    }
    legacy = _format_a1_witness(result["minimum_ii"], 4, legacy_horizon,
                                result["mapping"], legacy_folded, allocation)
    witness_path.write_text(json.dumps(legacy))
    command = [sys.executable, str(SUPERVISOR / "stage6_validator.py"),
               "--architecture", str(architecture), "--oracle-root", str(ORACLE),
               "--model", "a1", "--max-ii", "4", "--registers", "4",
               "--witness", str(witness_path)]
    for role in ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges",
                 "liveout_edges", "constants"):
        command.extend(("--" + role.replace("_", "-"), str(case / f"sha11_{role}")))
    rejected = subprocess.run(command, capture_output=True, text=True)
    assert rejected.returncode != 0
    assert "lifetime or interference evidence disagrees" in rejected.stderr

    witness_path.write_text(json.dumps(witness))
    checked = subprocess.run(command, capture_output=True, text=True, check=True)
    assert json.loads(checked.stdout)["status"] == "VALID_M_ABSTRACT_RA_WITNESS"


def test_a0_exact_temporal_sat_result_keeps_temporal_metadata():
    result = solve_exact_temporal_min_ii((0, 1), (), {0: {0}}, max_ii=2)
    assert result["status"] == STATUS_PROVEN_FEASIBLE
    assert result["horizon"] > 0
    assert set(result["folded_mapping"]) == set(result["mapping"])
    assert result["register_allocation"] is None
