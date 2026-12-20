"""Dev-only unit tests for scripts/verify_wp52_evidence.py.

NEVER executes any V3 holdout solver trials locally.
"""

from __future__ import annotations

import ast
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN_CAMPAIGN = ROOT / "scripts/run_wp52_holdout_campaign.py"
VERIFY_EVIDENCE = ROOT / "scripts/verify_wp52_evidence.py"


def _trial_dir_for_row(root: Path, row: dict) -> Path:
    if row["track"] == "primary":
        return root / "trials" / f"{row['case_id']}__{row['variant']}__r{row['rep']}"
    return root / "set_phases_track" / "trials" / f"{row['case_id']}__{row['variant']}__s{row['seed']}"


@pytest.fixture(scope="module")
def smoke_dev_campaign_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out_dir = tmp_path_factory.mktemp("wp52_smoke_dev") / "run"
    completed = subprocess.run(
        [
            sys.executable,
            str(RUN_CAMPAIGN),
            "--smoke-dev",
            "--track",
            "all",
            "--skip-cgroup-check",
            "--output-dir",
            str(out_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stderr + completed.stdout
    return out_dir


def test_verify_wp52_evidence_smoke_dev_passes_and_rejects_strict_mode(
    smoke_dev_campaign_dir: Path, tmp_path: Path
):
    json_out = tmp_path / "verify_summary.json"
    completed = subprocess.run(
        [
            sys.executable,
            str(VERIFY_EVIDENCE),
            "--campaign-dir",
            str(smoke_dev_campaign_dir),
            "--allow-smoke-dev",
            "--json-out",
            str(json_out),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr + completed.stdout
    assert "[WP52-VERIFY] PASS" in completed.stdout

    summary = json.loads(json_out.read_text())
    assert summary["passed"] is True
    assert summary["smoke_dev"] is True
    assert summary["manifest_verified_holdout_count"] == 23
    assert summary["primary_trial_count"] == 8
    assert summary["set_phases_trial_count"] == 2
    assert summary["primary_solver_seed_applied_false_count"] == 8
    assert summary["set_phases_solver_seed_applied_true_count"] == 2
    assert summary["proven_feasible_count"] > 0
    assert summary["revalidated_witness_count"] == summary["proven_feasible_count"]
    assert summary["invalid_witness_count"] == 0
    assert summary["errors"] == []

    # Without --allow-smoke-dev, full holdout invariants reject smoke-dev outputs
    strict_run = subprocess.run(
        [
            sys.executable,
            str(VERIFY_EVIDENCE),
            "--campaign-dir",
            str(smoke_dev_campaign_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert strict_run.returncode != 0


def test_verify_wp52_evidence_uses_relative_paths_only(
    smoke_dev_campaign_dir: Path, tmp_path: Path
):
    copied = tmp_path / "rel_paths"
    shutil.copytree(smoke_dev_campaign_dir, copied)

    raw_rows = [
        json.loads(line)
        for line in (copied / "raw_trials.jsonl").read_text().splitlines()
        if line.strip()
    ]
    solved_row = next(r for r in raw_rows if r.get("solved_ok") is True)
    tdir = _trial_dir_for_row(copied, solved_row)
    rec_path = tdir / "trial_record.json"
    rec = json.loads(rec_path.read_text())
    rec["witness_artifact"] = "/nonexistent/vm/path/witness.json"
    rec["command"] = ["/nonexistent/vm/venv/bin/python", "/nonexistent/vm/repo/worker.py"]
    rec_path.write_text(json.dumps(rec, sort_keys=True, indent=2) + "\n")

    completed = subprocess.run(
        [
            sys.executable,
            str(VERIFY_EVIDENCE),
            "--campaign-dir",
            str(copied),
            "--allow-smoke-dev",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr + completed.stdout


def test_verify_wp52_evidence_detects_tampered_witness(
    smoke_dev_campaign_dir: Path, tmp_path: Path
):
    # Case A: direct witness.json corruption (hash mismatch + validator failure)
    copied_a = tmp_path / "tampered_raw_witness"
    shutil.copytree(smoke_dev_campaign_dir, copied_a)

    raw_rows = [
        json.loads(line)
        for line in (copied_a / "raw_trials.jsonl").read_text().splitlines()
        if line.strip()
    ]
    solved_row = next(r for r in raw_rows if r.get("solved_ok") is True)
    tdir_a = _trial_dir_for_row(copied_a, solved_row)
    wit_path_a = tdir_a / "witness.json"
    wit_a = json.loads(wit_path_a.read_text())
    assert len(wit_a["placements"]) >= 2
    wit_a["placements"][1]["pe"] = wit_a["placements"][0]["pe"]
    wit_a["placements"][1]["cycle"] = wit_a["placements"][0]["cycle"]
    wit_a["placements"][1]["time"] = wit_a["placements"][0]["time"]
    wit_path_a.write_text(json.dumps(wit_a, sort_keys=True, indent=2) + "\n")

    out_a = tmp_path / "summary_a.json"
    res_a = subprocess.run(
        [
            sys.executable,
            str(VERIFY_EVIDENCE),
            "--campaign-dir",
            str(copied_a),
            "--allow-smoke-dev",
            "--json-out",
            str(out_a),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res_a.returncode != 0
    summary_a = json.loads(out_a.read_text())
    assert summary_a["passed"] is False
    assert summary_a["invalid_witness_count"] >= 1

    # Case B: witness placement corrupted AND witness_sha256 updated in records so
    # independent validator must reject the corrupted placement itself.
    copied_b = tmp_path / "tampered_witness_rehashed"
    shutil.copytree(smoke_dev_campaign_dir, copied_b)
    tdir_b = _trial_dir_for_row(copied_b, solved_row)
    wit_path_b = tdir_b / "witness.json"
    wit_b = json.loads(wit_path_b.read_text())
    wit_b["placements"][1]["pe"] = wit_b["placements"][0]["pe"]
    wit_b["placements"][1]["cycle"] = wit_b["placements"][0]["cycle"]
    wit_b["placements"][1]["time"] = wit_b["placements"][0]["time"]
    wit_path_b.write_text(json.dumps(wit_b, sort_keys=True, indent=2) + "\n")
    new_wit_sha = hashlib.sha256(wit_path_b.read_bytes()).hexdigest()

    rec_path_b = tdir_b / "trial_record.json"
    rec_b = json.loads(rec_path_b.read_text())
    rec_b["witness_sha256"] = new_wit_sha
    rec_path_b.write_text(json.dumps(rec_b, sort_keys=True, indent=2) + "\n")

    raw_rows_b = [
        json.loads(line)
        for line in (copied_b / "raw_trials.jsonl").read_text().splitlines()
        if line.strip()
    ]
    for r in raw_rows_b:
        if r["trial_id"] == solved_row["trial_id"]:
            r["witness_sha256"] = new_wit_sha
    (copied_b / "raw_trials.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in raw_rows_b) + "\n"
    )
    res_file_name = (
        "results_wp52_primary.json"
        if solved_row["track"] == "primary"
        else "results_wp52_set_phases.json"
    )
    res_obj_b = json.loads((copied_b / res_file_name).read_text())
    for r in res_obj_b["trials"]:
        if r["trial_id"] == solved_row["trial_id"]:
            r["witness_sha256"] = new_wit_sha
    (copied_b / res_file_name).write_text(json.dumps(res_obj_b, sort_keys=True, indent=2) + "\n")

    out_b = tmp_path / "summary_b.json"
    res_b = subprocess.run(
        [
            sys.executable,
            str(VERIFY_EVIDENCE),
            "--campaign-dir",
            str(copied_b),
            "--allow-smoke-dev",
            "--json-out",
            str(out_b),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res_b.returncode != 0
    summary_b = json.loads(out_b.read_text())
    assert summary_b["passed"] is False
    assert summary_b["invalid_witness_count"] >= 1
    assert any("independent witness re-validation FAILED" in err for err in summary_b["errors"])


def test_verify_wp52_evidence_detects_certified_min_ii_violation_for_ii_gt_1(
    smoke_dev_campaign_dir: Path, tmp_path: Path
):
    copied = tmp_path / "tampered_min_ii"
    shutil.copytree(smoke_dev_campaign_dir, copied)

    raw_rows = [
        json.loads(line)
        for line in (copied / "raw_trials.jsonl").read_text().splitlines()
        if line.strip()
    ]
    gt1_row = next(
        r
        for r in raw_rows
        if r.get("solved_ok") is True
        and isinstance(r.get("verified_feasible_ii"), int)
        and r["verified_feasible_ii"] > 1
    )
    tdir = _trial_dir_for_row(copied, gt1_row)
    rec_path = tdir / "trial_record.json"
    rec = json.loads(rec_path.read_text())
    rec["independently_certified_minimum_ii"] = gt1_row["verified_feasible_ii"]
    rec_path.write_text(json.dumps(rec, sort_keys=True, indent=2) + "\n")

    out_json = tmp_path / "summary_min_ii.json"
    completed = subprocess.run(
        [
            sys.executable,
            str(VERIFY_EVIDENCE),
            "--campaign-dir",
            str(copied),
            "--allow-smoke-dev",
            "--json-out",
            str(out_json),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode != 0
    summary = json.loads(out_json.read_text())
    assert summary["passed"] is False
    assert any("independently_certified_minimum_ii" in err for err in summary["errors"])


def test_verify_wp52_evidence_imports_zero_solver_modules(
    smoke_dev_campaign_dir: Path,
):
    tree = ast.parse(VERIFY_EVIDENCE.read_text())
    imported_modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.append(node.module)
    assert not any(mod.startswith("src") for mod in imported_modules), imported_modules

    from scripts import verify_wp52_evidence as verifier

    before_src = {m for m in sys.modules if m.startswith("src")}
    summary = verifier.verify_campaign(smoke_dev_campaign_dir, allow_smoke_dev=True)
    after_src = {m for m in sys.modules if m.startswith("src")}
    assert summary["passed"] is True
    assert after_src == before_src
