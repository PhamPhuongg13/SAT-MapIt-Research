"""Recovery checks for adaptive feature extraction and portfolio provenance."""

import json
from pathlib import Path
import subprocess
import sys

from src.cgra_domain_stage6 import tight_offset_time_domains
from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii
from src.cgra_portfolio_marathon import extract_structural_features, solve_portfolio_min_ii
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE

ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "docs/overnight/supervisor/stage6_validator.py"
ORACLE_ROOT = ROOT / "docs/overnight/independent_review/remediation"
ARCHITECTURE = {
    "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
    "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1,
    "edge_latency_cycles": 1, "same_pe_storage": "abstract_unbounded",
    "read_before_write": True,
}


def _validate_pre_ra_witness(tmp_path, nodes, edges, result):
    prefix = "wp03"
    (tmp_path / "architecture.json").write_text(json.dumps(ARCHITECTURE))
    (tmp_path / f"{prefix}_nodes").write_text("".join(f"{node} add\n" for node in nodes))
    (tmp_path / f"{prefix}_edges").write_text("".join(f"{u} {v} {d} 1\n" for u, v, d in edges))
    for role in ("liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants"):
        (tmp_path / f"{prefix}_{role}").write_text("")
    witness = {
        "ii": result["minimum_ii"],
        "placements": [
            {"node": node, "pe": pe, "cycle": time % result["minimum_ii"], "time": time}
            for node, (pe, time) in result["mapping"].items()
        ],
        "horizon": result["horizon"],
        "folded_mapping": result["folded_mapping"],
    }
    witness_path = tmp_path / "witness.json"
    witness_path.write_text(json.dumps(witness))
    command = [
        sys.executable, str(VALIDATOR), "--architecture", str(tmp_path / "architecture.json"),
        "--oracle-root", str(ORACLE_ROOT), "--model", "a0", "--max-ii", "6",
        "--witness", str(witness_path),
    ]
    for role in ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants"):
        command.extend(("--" + role.replace("_", "-"), str(tmp_path / f"{prefix}_{role}")))
    return subprocess.run(command, capture_output=True, text=True)


def test_adaptive_features_survive_infeasible_start_ii_and_find_ii2_witness(tmp_path):
    nodes = (0, 1, 2)
    edges = ((0, 1, 0), (1, 2, 0), (0, 2, 0))
    links = {pe: {0, 1, 2} for pe in range(3)}

    assert tight_offset_time_domains(nodes, edges, 1)[0] is None
    features = extract_structural_features(nodes, edges, links)
    assert features["start_ii"] == 1
    result = solve_portfolio_min_ii(nodes, edges, links, 1, max_ii=4)
    assert result["status"] == STATUS_PROVEN_FEASIBLE
    assert result["minimum_ii"] == 2
    trace = result["portfolio_trace"]
    assert trace["requested_algorithm"] == "adaptive"
    assert trace["selected_algorithm"] == "o6_prog"
    assert trace["winning_algorithm"] == "exact_temporal_o6_spatial"
    assert trace["solver_status"] == STATUS_PROVEN_FEASIBLE
    assert trace["unresolved_ii"] is None

    checked = _validate_pre_ra_witness(tmp_path, nodes, edges, result)
    assert checked.returncode == 0, checked.stderr
    assert json.loads(checked.stdout)["status"] == "VALID_PRE_RA_WITNESS"


def test_portfolio_trace_distinguishes_o9_and_fallback_paths(monkeypatch):
    from src import cgra_portfolio_marathon as portfolio

    monkeypatch.setattr(portfolio, "solve_exact_temporal_min_ii", lambda *a, **k: {
        "status": "UNKNOWN", "minimum_ii": None, "unresolved_ii": 2,
    })
    monkeypatch.setattr("src.cgra_progressive_cegar_o9.solve_progressive_min_ii", lambda *a, **k: {
        "status": "UNKNOWN", "minimum_ii": None, "unresolved_ii": 2,
    })
    monkeypatch.setattr(portfolio, "solve_o6_progressive_min_ii", lambda *a, **k: {
        "status": "PROVEN_FEASIBLE", "minimum_ii": 3,
    })
    result = portfolio.solve_portfolio_min_ii((0, 1, 2), ((0, 1, 1),), {0: {0}},
                                               fallback="o19_o6prog", max_ii=3)
    trace = result["portfolio_trace"]
    assert trace["requested_algorithm"] == "o19_o6prog"
    assert trace["selected_algorithm"] == "o19_o6prog"
    assert trace["winning_algorithm"] == "o6_progressive"
    assert trace["fallback_path"] == "exact_temporal->o9_progressive_cegar->o6_progressive"
    assert trace["solver_status"] == "PROVEN_FEASIBLE"
    assert trace["unresolved_ii"] == 2


def test_feature_extraction_handles_empty_large_recurrence_and_heterogeneous_topology():
    empty = extract_structural_features((), (), {0: set()})
    assert empty["node_count"] == empty["estimated_placements"] == 0
    empty_result = solve_portfolio_min_ii((), (), {0: set()}, max_ii=2)
    assert empty_result["status"] == STATUS_PROVEN_FEASIBLE
    assert empty_result["minimum_ii"] == 1

    large = extract_structural_features((0,), ((0, 0, 2**63),), {0: {0, 1}})
    assert large["node_count"] == 1
    assert large["start_ii"] >= 1

    heterogeneous = extract_structural_features(
        ("a", "b", "c"), (("a", "b", 0),), {0: {0}, 1: {1, 2}, 2: set()},
    )
    assert heterogeneous["estimated_placements"] >= 0


def test_fully_infeasible_search_range_never_reports_a_false_minimum():
    result = solve_exact_temporal_min_ii(
        (0, 1), ((0, 1, 0),), {0: set()}, max_ii=1,
    )
    assert result["minimum_ii"] is None
    assert result["status"] != STATUS_PROVEN_FEASIBLE
    assert result.get("status") == "SEARCH_LIMIT_REACHED"
