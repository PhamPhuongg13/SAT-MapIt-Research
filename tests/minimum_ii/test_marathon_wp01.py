"""Mutation checks for the independent Stage 6 witness validator."""

import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "docs/overnight/supervisor/stage6_validator.py"
ORACLE_ROOT = ROOT / "docs/overnight/independent_review/remediation"
ARCHITECTURE = {
    "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
    "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1,
    "edge_latency_cycles": 1, "same_pe_storage": "abstract_unbounded",
    "read_before_write": True,
}


def _fixture(tmp_path):
    prefix = "tiny"
    roles = ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges",
             "liveout_edges", "constants")
    (tmp_path / "architecture.json").write_text(json.dumps(ARCHITECTURE))
    (tmp_path / f"{prefix}_nodes").write_text("0 add\n")
    for role in roles[1:]:
        (tmp_path / f"{prefix}_{role}").write_text("")
    witness = {
        "ii": 1, "placements": [{"node": 0, "pe": 0, "cycle": 0, "time": 0}],
        "register_count": 4, "horizon": 1, "folded_mapping": {"0": [0, 0, 0]},
        "allocation": {
            "model": "M_abstract", "status": "PROVEN_FEASIBLE", "proven_feasible": True,
            "register_count": 4, "allocation": {}, "graphs": {}, "live_ranges": {},
            "outregs": {"0": -1}, "assignments": [],
        },
    }
    witness_path = tmp_path / "witness.json"
    witness_path.write_text(json.dumps(witness))
    return prefix, roles, witness


def _validate(tmp_path, roles, witness, model):
    witness_path = tmp_path / "witness.json"
    witness_path.write_text(json.dumps(witness))
    command = [sys.executable, str(VALIDATOR), "--architecture", str(tmp_path / "architecture.json"),
               "--oracle-root", str(ORACLE_ROOT), "--model", model, "--max-ii", "4",
               "--witness", str(witness_path)]
    for role in roles:
        command.extend(("--" + role.replace("_", "-"), str(tmp_path / f"tiny_{role}")))
    if model == "a1":
        command.extend(("--registers", "4"))
    return subprocess.run(command, capture_output=True, text=True)


def test_stage6_validator_rejects_corrupted_a0_placement(tmp_path):
    _, roles, witness = _fixture(tmp_path)
    assert _validate(tmp_path, roles, witness, "a0").returncode == 0
    witness["placements"][0]["pe"] = 16
    rejected = _validate(tmp_path, roles, witness, "a0")
    assert rejected.returncode != 0
    assert "PE 16 out of bounds" in rejected.stderr


def test_stage6_validator_rejects_invalid_a1_ra_witness(tmp_path):
    _, roles, witness = _fixture(tmp_path)
    assert _validate(tmp_path, roles, witness, "a1").returncode == 0
    witness["allocation"]["outregs"]["0"] = 0
    rejected = _validate(tmp_path, roles, witness, "a1")
    assert rejected.returncode != 0
    assert "outregs disagree" in rejected.stderr
