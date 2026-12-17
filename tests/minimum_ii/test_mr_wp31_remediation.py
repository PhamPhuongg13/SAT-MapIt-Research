"""WP31 mandatory correctness remediation regression tests (HIGH-01 & HIGH-02)."""

import argparse
import json
from pathlib import Path

from src.cgra_a1_official_runner import _worker, classify_trial_status
from src.cgra_physical_stage6 import torus_connections


def _write_case(tmp_path: Path, name: str, nodes, edges, rows, cols, links):
    path = tmp_path / f"{name}.json"
    path.write_text(json.dumps({
        "nodes": nodes,
        "edges": [list(e) for e in edges],
        "architecture": {
            "name": name,
            "rows": rows,
            "cols": cols,
            "connections": {str(k): sorted(v) for k, v in links.items()},
        },
    }))
    return path


def test_a1_runner_supports_non_negative_register_counts_on_4x4_and_custom(tmp_path):
    # 2-node edge across two PEs needs 0 internal registers, so R=0,1,2,4,10 all succeed cleanly.
    nodes = [0, 1]
    edges = [(0, 1, 0)]
    torus4 = torus_connections(4, 4)
    custom2 = {0: {1}, 1: {0}}

    for topo_name, rows, cols, links in (
        ("torus4", 4, 4, torus4),
        ("custom2", 1, 2, custom2),
    ):
        input_path = _write_case(tmp_path, topo_name, nodes, edges, rows, cols, links)
        for reg_count in (0, 1, 2, 4, 10):
            out_dir = tmp_path / f"{topo_name}_R{reg_count}"
            args = argparse.Namespace(
                input_json=input_path,
                output_dir=out_dir,
                model="A1",
                register_count=reg_count,
                variant="o6",
                max_ii=4,
                ra_timeout=2.0,
                seed=41,
                temporal_budget_assignments=4,
                temporal_budget_seconds=2.0,
                wall_timeout=10.0,
            )
            rc = _worker(args)
            assert rc == 0, (topo_name, reg_count)
            res = json.loads((out_dir / "_worker_result.json").read_text())
            assert res["independent_validation"] is True
            assert res["solver_config"]["register_count"] == reg_count
            witness = json.loads((out_dir / "witness.json").read_text())
            assert witness["register_count"] == reg_count


def test_a1_runner_rejects_negative_register_count(tmp_path):
    import pytest

    input_path = _write_case(tmp_path, "neg", [0, 1], [(0, 1, 0)], 1, 2, {0: {1}, 1: {0}})
    args = argparse.Namespace(
        input_json=input_path,
        output_dir=tmp_path / "neg_out",
        model="A1",
        register_count=-1,
        variant="o6",
        max_ii=4,
        ra_timeout=2.0,
        seed=41,
        temporal_budget_assignments=4,
        temporal_budget_seconds=2.0,
        wall_timeout=10.0,
    )
    with pytest.raises(ValueError, match="non-negative"):
        _worker(args)


def test_classify_trial_status_distinguishes_timeout_search_limit_and_runner_error():
    assert classify_trial_status({"timeout_reason": "WALL_TIMEOUT", "search_status": None}, 2) == "WALL_TIMEOUT"
    assert classify_trial_status({"timeout_reason": None, "search_status": "SEARCH_LIMIT"}, 2) == "SEARCH_LIMIT"
    assert classify_trial_status({"timeout_reason": None, "search_status": "PROVEN_FEASIBLE"}, 0) == "PROVEN_FEASIBLE"
    assert classify_trial_status({}, 2) == "RUNNER_ERROR_EXIT_2"
    assert classify_trial_status(None, 0) == "UNKNOWN"
