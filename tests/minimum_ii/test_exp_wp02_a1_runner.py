"""Real A1 CLI integrations verified by the independent Stage6 validator."""

import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
PYTHON = Path("/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python")


@pytest.mark.parametrize("variant", ("o6", "exact_temporal_o6", "adaptive", "skip_aware"))
def test_official_a1_runner_exports_independently_validated_witness(tmp_path, variant):
    source = tmp_path / "dfg.json"
    source.write_text(json.dumps({
        "nodes": [0, 1], "edges": [[0, 1, 0]],
        "architecture": {
            "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
            "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1,
            "edge_latency_cycles": 1, "same_pe_storage": "abstract_unbounded",
            "read_before_write": True,
        },
    }))
    output = tmp_path / variant
    completed = subprocess.run([
        str(PYTHON), "-m", "src.cgra_a1_official_runner", "--input-json", str(source),
        "--variant", variant, "--model", "A1", "--register-count", "4",
        "--max-ii", "4", "--wall-timeout", "30", "--ra-timeout", "5",
        "--temporal-budget-assignments", "4", "--temporal-budget-seconds", "2.0",
        "--seed", "42", "--output-dir", str(output),
    ], cwd=ROOT, capture_output=True, text=True, timeout=40)

    assert completed.returncode == 0, completed.stderr + completed.stdout
    witness = json.loads((output / "witness.json").read_text())
    record = json.loads((output / "trial_record.json").read_text())
    assert witness["absolute_time_mapping"]
    assert witness["original_horizon"] == witness["horizon"]
    assert witness["folded_mapping"]
    assert witness["register_allocation"]["proven_feasible"] is True
    assert record["validator_exit_code"] == 0
    assert json.loads(record["validator_stdout"])["status"] == "VALID_M_ABSTRACT_RA_WITNESS"
    assert record["independent_validation"] is True
    if variant == "skip_aware":
        assert record["solver_config"]["portfolio_trace"]["temporal_prepass_skipped"] is True
    assert record["input_sha256"] and record["witness_sha256"]
    assert record["execution_sha"] and record["validator_sha"]
    for field in ("worker_rss_mib", "worker_peak_rss_mib", "process_tree_peak_mib",
                  "cgroup_memory_peak_mib", "python_tracemalloc_peak_mib"):
        assert record[field] is None or record[field] >= 0
