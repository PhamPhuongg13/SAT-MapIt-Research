"""Structural portfolio decisions, budget fallback and independent witnesses."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from src.cgra_portfolio_marathon import (
    extract_structural_features, select_structural_portfolio, solve_portfolio_min_ii,
)


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "docs/overnight/supervisor/stage6_validator.py"
ORACLE_ROOT = ROOT / "docs/overnight/independent_review/remediation"
ARCHITECTURE = {
    "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
    "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1,
    "edge_latency_cycles": 1, "same_pe_storage": "abstract_unbounded",
    "read_before_write": True,
}


def test_structural_features_and_decisions_ignore_node_labels():
    links = {0: {1}, 1: {0}}
    first = extract_structural_features(("a", "b", "c"), (("a", "b", 0),), links)
    relabeled = extract_structural_features((10, 20, 30), ((10, 20, 0),), links)
    assert first == relabeled
    assert first["node_count"] == 3
    assert first["edge_density"] == pytest.approx(1 / 6)
    assert first["recurrence_density"] == 0
    assert first["max_fanout"] == 1
    assert select_structural_portfolio(first) == "o6_prog"
    assert select_structural_portfolio({**first, "recurrence_density": 0.5}) == "o19_o6prog"
    assert select_structural_portfolio({**first, "node_count": 24}) == "o6"


def test_dispatch_uses_structural_selection(monkeypatch):
    monkeypatch.setattr("src.cgra_portfolio_marathon.solve_exact_temporal_min_ii",
                        lambda *a, **k: {"status": "UNKNOWN", "mapping": None})
    called = []

    def progressive(*args, **kwargs):
        called.append("o6_prog")
        return {"status": "PROVEN_FEASIBLE", "minimum_ii": 1}

    monkeypatch.setattr("src.cgra_portfolio_marathon.solve_o6_progressive_min_ii", progressive)
    result = solve_portfolio_min_ii(("a", "b"), (), {0: set()}, max_ii=2)
    assert called == ["o6_prog"]
    assert result["portfolio_trace"]["selected"] == "o6_prog"


def test_explicit_o19_and_o6_dispatch(monkeypatch):
    monkeypatch.setattr("src.cgra_portfolio_marathon.solve_exact_temporal_min_ii",
                        lambda *a, **k: {"status": "UNKNOWN", "mapping": None})
    monkeypatch.setattr("src.cgra_progressive_cegar_o9.solve_progressive_min_ii",
                        lambda *a, **k: {"status": "PROVEN_FEASIBLE", "minimum_ii": 2})
    result = solve_portfolio_min_ii(("a",), (), {0: set()}, max_ii=3, fallback="o19_o6prog")
    assert result["portfolio_trace"]["phase"] == "o19"
    monkeypatch.setattr("src.cgra_compact_o456.solve_compact_min_ii",
                        lambda *a, **k: {"status": "PROVEN_FEASIBLE", "minimum_ii": 3})
    result = solve_portfolio_min_ii(("a",), (), {0: set()}, max_ii=3, fallback="o6")
    assert result["portfolio_trace"]["fallback"] == "o6"


def test_fallback_wall_timeout_is_not_silently_ignored():
    with pytest.raises(ValueError, match="temporal_timeout_seconds"):
        solve_portfolio_min_ii(("a",), (), {0: set()}, fallback="o6", timeout_seconds=1)


@pytest.mark.parametrize("max_temporal_checks", [0, 1])
def test_strict_temporal_budget_falls_back_and_preserves_witness(max_temporal_checks):
    nodes, edges, links = ("a", "b", "c"), (("a", "b", 0),), {0: {0}}
    result = solve_portfolio_min_ii(
        nodes, edges, links, max_ii=3, max_temporal_checks=max_temporal_checks,
        fallback="o6_prog",
    )
    assert result["portfolio_trace"]["phase"] == "fallback"
    assert result["portfolio_trace"]["temporal_checks"] <= max_temporal_checks
    assert result["mapping"] is not None
    assert result["horizon"] > 0
    assert set(result["mapping"]) == set(result["folded_mapping"]) == set(nodes)
    assert result["portfolio_trace"]["exact_status"] == "UNKNOWN"


def _validate_result(tmp_path, nodes, edges, links, result, model, registers=None):
    prefix = "tiny"
    roles = ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges",
             "liveout_edges", "constants")
    (tmp_path / "architecture.json").write_text(json.dumps(ARCHITECTURE))
    (tmp_path / f"{prefix}_nodes").write_text("".join(f"{node} add\n" for node in nodes))
    edge_text = "".join(f"{u} {v} {distance} 1\n" for u, v, distance in edges)
    (tmp_path / f"{prefix}_edges").write_text(edge_text)
    for role in roles[2:]:
        (tmp_path / f"{prefix}_{role}").write_text("")
    if model == "a1":
        sys.path.insert(0, str(ROOT / "docs/overnight/supervisor"))
        from stage6_v2_adapter import _format_a1_witness
        witness = _format_a1_witness(
            result["minimum_ii"], registers, result["horizon"], result["mapping"],
            result["folded_mapping"], result["register_allocation"],
        )
    else:
        witness = {
            "ii": result["minimum_ii"],
            "placements": [
                {"node": node, "pe": pe, "cycle": time % result["minimum_ii"], "time": time}
                for node, (pe, time) in result["mapping"].items()
            ],
            "horizon": result["horizon"],
            "folded_mapping": result["folded_mapping"],
        }
    witness_file = tmp_path / "witness.json"
    witness_file.write_text(json.dumps(witness))
    command = [sys.executable, str(VALIDATOR), "--architecture", str(tmp_path / "architecture.json"),
               "--oracle-root", str(ORACLE_ROOT), "--model", model, "--max-ii", "6",
               "--witness", str(witness_file)]
    for role in roles:
        command.extend(("--" + role.replace("_", "-"), str(tmp_path / f"{prefix}_{role}")))
    if model == "a1":
        command.extend(("--registers", str(registers)))
    return subprocess.run(command, capture_output=True, text=True)


@pytest.mark.parametrize("register_count,model", [(None, "a0"), (4, "a1")])
def test_a0_a1_portfolio_witnesses_pass_stage6_validator(tmp_path, register_count, model):
    nodes, edges, links = (0, 1, 2), ((0, 1, 0), (1, 2, 0)), {0: {0}}
    result = solve_portfolio_min_ii(
        nodes, edges, links, register_count, max_ii=4, max_temporal_checks=0,
        fallback="o6_prog",
    )
    checked = _validate_result(tmp_path, nodes, edges, links, result, model, register_count)
    assert checked.returncode == 0, checked.stderr
    expected = "VALID_PRE_RA_WITNESS" if model == "a0" else "VALID_M_ABSTRACT_RA_WITNESS"
    assert json.loads(checked.stdout)["status"] == expected
