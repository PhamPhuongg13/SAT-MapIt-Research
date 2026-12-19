"""Local dev/synthetic acceptance tests for WP52 runner and set_phases worker.

These tests MUST NEVER execute any V3 holdout solver trials locally.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN_CAMPAIGN = ROOT / "scripts/run_wp52_holdout_campaign.py"
SET_PHASES_WORKER = ROOT / "scripts/wp52_set_phases_worker.py"
FREEZE_MANIFEST = ROOT / "docs/correctness_recovery/20261216t0254z/HOLDOUT_FREEZE_MANIFEST.json"
V3_MANIFEST = ROOT / "docs/correctness_recovery/20261216t0254z/CHALLENGE_SET_MANIFEST_V3.json"

EXPECTED_FREEZE_MANIFEST_SHA256 = (
    "132ccb5edcd9356d8a2a7c8a44414c79eca0add8944962c76f4e5beb90af3d7d"
)
EXPECTED_HOLDOUT_SHA256 = (
    "ff8346e8b7edd6be483d6cb0ace5362d619fa5f8a22e51a97bde856ff12d0592"
)
DEV_SMOKE_CASES = {"high_fanout-24", "long_preservation-24"}


def _write_synthetic_cycle_2x2(path: Path) -> Path:
    """Write a guaranteed II >= 2 non-star 3-node directed cycle on a 2x2 mesh."""
    payload = {
        "nodes": [0, 1, 2],
        "edges": [[0, 1, 0], [1, 2, 0], [2, 0, 1]],
        "architecture": {"rows": 2, "cols": 2, "topology": "mesh", "latency": 1},
        "connections": {"0": [1, 2], "1": [0, 3], "2": [0, 3], "3": [1, 2]},
    }
    path.write_text(json.dumps(payload, indent=2))
    return path


def _trial_dir_for_row(root: Path, row: dict) -> Path:
    if row["track"] == "primary":
        return root / "trials" / f"{row['case_id']}__{row['variant']}__r{row['rep']}"
    return root / "set_phases_track" / "trials" / f"{row['case_id']}__{row['variant']}__s{row['seed']}"


def test_wp46_03_non_overwrite_guard(tmp_path):
    sentinel = tmp_path / "historical.json"
    sentinel.write_text("unchanged")
    completed = subprocess.run(
        [sys.executable, str(RUN_CAMPAIGN), "--output-dir", str(tmp_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode != 0
    assert "FileExistsError" in completed.stderr
    assert sentinel.read_text() == "unchanged"
    assert list(tmp_path.iterdir()) == [sentinel]


def test_holdout_freeze_and_23_input_sha256_verification(tmp_path):
    from scripts import run_wp52_holdout_campaign as campaign

    verified = campaign.verify_holdout_manifest(FREEZE_MANIFEST, V3_MANIFEST)
    assert verified["manifest_sha256"] == EXPECTED_FREEZE_MANIFEST_SHA256
    assert verified["holdout_sha256"] == EXPECTED_HOLDOUT_SHA256
    assert verified["holdout_sha256"].startswith("ff8346e8")
    assert verified["holdout_case_count"] == 23
    assert len(verified["holdout_cases"]) == 23
    assert len(verified["verified_input_sha256"]) == 23

    freeze = verified["freeze_manifest"]
    assert freeze["holdout_sha256"] == EXPECTED_HOLDOUT_SHA256
    assert len(freeze["cases"]) == 23
    for entry in freeze["cases"]:
        assert verified["verified_input_sha256"][entry["case_id"]] == entry["input_sha256"]

    tampered_freeze = json.loads(FREEZE_MANIFEST.read_text())
    tampered_freeze["cases"][0]["input_sha256"] = "0" * 64
    tampered_path = tmp_path / "tampered_freeze.json"
    tampered_path.write_text(json.dumps(tampered_freeze))
    with pytest.raises(ValueError):
        campaign.verify_holdout_manifest(tampered_path, V3_MANIFEST)


def test_skip_cgroup_check_rejected_without_smoke_dev(tmp_path):
    out_dir = tmp_path / "holdout_rejected"
    completed = subprocess.run(
        [
            sys.executable,
            str(RUN_CAMPAIGN),
            "--skip-cgroup-check",
            "--output-dir",
            str(out_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode != 0
    assert not (out_dir / "raw_trials.jsonl").exists()
    assert not (out_dir / "trials").exists()
    assert not (out_dir / "set_phases_track").exists()
    assert not (out_dir / "inputs").exists()


def test_wp52_set_phases_worker_determinism_validation_and_ii_gt_1(tmp_path):
    input_path = _write_synthetic_cycle_2x2(tmp_path / "cycle_2x2.json")
    runs = []
    for label, seed in (("s101_a", 101), ("s101_b", 101), ("s202", 202)):
        out_dir = tmp_path / label
        completed = subprocess.run(
            [
                sys.executable,
                str(SET_PHASES_WORKER),
                "--input-json",
                str(input_path),
                "--variant",
                "dir_g_lite_v2",
                "--model",
                "A1",
                "--register-count",
                "4",
                "--max-ii",
                "10",
                "--wall-timeout",
                "30",
                "--ra-timeout",
                "2",
                "--seed",
                str(seed),
                "--output-dir",
                str(out_dir),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=40,
        )
        assert completed.returncode == 0, completed.stderr + completed.stdout
        record = json.loads((out_dir / "trial_record.json").read_text())
        assert record["independent_validation"] is True
        assert record["solver_seed_applied"] is True
        assert record["phase_seeding_mode"] == "pysat_set_phases"
        assert isinstance(record["sat_calls"], int) and record["sat_calls"] >= 1
        assert (
            isinstance(record["set_phases_invocations"], int)
            and record["set_phases_invocations"] >= 1
        )
        assert (
            isinstance(record["verified_feasible_ii"], int)
            and record["verified_feasible_ii"] >= 2
        )
        assert record["independently_certified_minimum_ii"] is None
        assert (out_dir / "witness.json").exists()
        assert record["witness_sha256"]
        runs.append(record)

    r101_a, r101_b, _r202 = runs
    assert r101_a["total_conflicts"] == r101_b["total_conflicts"]
    assert r101_a["total_decisions"] == r101_b["total_decisions"]
    assert r101_a["witness_sha256"] == r101_b["witness_sha256"]
    assert r101_a["sat_calls"] == r101_b["sat_calls"]
    assert r101_a["set_phases_invocations"] == r101_b["set_phases_invocations"]


def test_wp52_set_phases_worker_preserves_seed_metadata_on_missing_worker_result(
    tmp_path, monkeypatch
):
    from scripts import wp52_set_phases_worker as worker

    input_path = _write_synthetic_cycle_2x2(tmp_path / "cycle_2x2_timeout.json")
    out_dir = tmp_path / "timeout_run"
    expected_input_sha = hashlib.sha256(input_path.read_bytes()).hexdigest()

    def fake_run(command, **kwargs):
        return {
            "schema_version": 2,
            "input_sha256": expected_input_sha,
            "command": [str(part) for part in command],
            "solver_seed_applied": False,
            "wall_time_seconds": 30.0,
            "worker_last_rss_bytes": None,
            "worker_peak_rss_bytes": None,
            "worker_vmhwm_bytes": None,
            "process_tree_peak_bytes": None,
            "cgroup_isolated": False,
            "cgroup_path": None,
            "cgroup_identity": None,
            "cgroup_memory_max_bytes": None,
            "cgroup_worker_membership_verified": False,
            "cgroup_peak_bytes": None,
            "cgroup_peak_timestamp_utc": None,
            "exit_status": -9,
            "timeout_reason": "wall_timeout",
        }

    monkeypatch.setattr(worker.cgra_repro_runner, "run", fake_run)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(SET_PHASES_WORKER),
            "--input-json",
            str(input_path),
            "--variant",
            "dir_g_lite_v2",
            "--model",
            "A1",
            "--register-count",
            "4",
            "--max-ii",
            "10",
            "--wall-timeout",
            "30",
            "--ra-timeout",
            "2",
            "--seed",
            "101",
            "--output-dir",
            str(out_dir),
        ],
    )
    rc = worker.main()
    assert rc == 2
    assert not (out_dir / "_worker_result.json").exists()
    record = json.loads((out_dir / "trial_record.json").read_text())
    assert record["solver_seed_applied"] is True
    assert record["phase_seeding_mode"] == "pysat_set_phases"
    assert record["timeout_reason"] == "wall_timeout"
    assert record["sat_calls"] is None
    assert record["set_phases_invocations"] is None
    assert record["total_conflicts"] is None
    assert record["total_decisions"] is None
    assert record["solver_config"]["phase_seeding_mode"] == "pysat_set_phases"
    assert record["solver_config"]["seed"] == 101


def test_smoke_dev_and_resume_from_end_to_end(tmp_path):
    smoke_dir = tmp_path / "smoke_dev"
    completed = subprocess.run(
        [
            sys.executable,
            str(RUN_CAMPAIGN),
            "--smoke-dev",
            "--track",
            "all",
            "--skip-cgroup-check",
            "--output-dir",
            str(smoke_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stderr + completed.stdout

    assert (smoke_dir / "campaign_meta.json").exists()
    raw_path = smoke_dir / "raw_trials.jsonl"
    primary_path = smoke_dir / "results_wp52_primary.json"
    sp_path = smoke_dir / "results_wp52_set_phases.json"
    assert raw_path.exists() and primary_path.exists() and sp_path.exists()

    raw_rows = [json.loads(line) for line in raw_path.read_text().splitlines() if line.strip()]
    assert len(raw_rows) == 10
    assert all(row["case_id"] in DEV_SMOKE_CASES for row in raw_rows)

    primary_res = json.loads(primary_path.read_text())
    sp_res = json.loads(sp_path.read_text())
    assert primary_res["track"] == "primary"
    assert primary_res["smoke_dev"] is True
    assert len(primary_res["trials"]) == 8
    assert len({t["trial_id"] for t in primary_res["trials"]}) == 8
    assert all(
        t["track"] == "primary"
        and t["case_id"] in DEV_SMOKE_CASES
        and t["solver_seed_applied"] is False
        and t["phase_seeding_mode"] is None
        for t in primary_res["trials"]
    )

    assert sp_res["track"] == "set_phases"
    assert sp_res["smoke_dev"] is True
    assert len(sp_res["trials"]) == 2
    assert len({t["trial_id"] for t in sp_res["trials"]}) == 2
    assert all(
        t["track"] == "set_phases"
        and t["case_id"] == "long_preservation-24"
        and t["solver_seed_applied"] is True
        and t["phase_seeding_mode"] == "pysat_set_phases"
        for t in sp_res["trials"]
    )
    for trial in sp_res["trials"]:
        if trial["solved_ok"]:
            assert isinstance(trial.get("model_canonical_sha256"), str)
            assert len(trial["model_canonical_sha256"]) == 64

    # Simulate crash/resume:
    # 1) Mark first primary row as OUTER_TIMEOUT (and delete its trial_record.json)
    # 2) Drop the final row (delete its trial_record.json so it must re-run)
    # 3) Append a truncated trailing JSONL line
    resume_src = tmp_path / "resume_src"
    shutil.copytree(smoke_dir, resume_src)

    mutated_rows = [dict(row) for row in raw_rows]
    outer_row = mutated_rows[0]
    outer_row["status"] = "OUTER_TIMEOUT"
    outer_row["solved_ok"] = False
    outer_row["timeout_reason"] = "outer_timeout"
    (_trial_dir_for_row(resume_src, outer_row) / "trial_record.json").unlink(missing_ok=True)

    dropped_row = mutated_rows[-1]
    (_trial_dir_for_row(resume_src, dropped_row) / "trial_record.json").unlink(missing_ok=True)
    kept_lines = [json.dumps(row, sort_keys=True) for row in mutated_rows[:-1]]
    kept_lines.append('{"trial_id": "partial_corrupt_trailing_line')
    (resume_src / "raw_trials.jsonl").write_text("\n".join(kept_lines) + "\n")

    resumed_dir = tmp_path / "resumed_out"
    resumed = subprocess.run(
        [
            sys.executable,
            str(RUN_CAMPAIGN),
            "--smoke-dev",
            "--track",
            "all",
            "--skip-cgroup-check",
            "--resume-from",
            str(resume_src),
            "--output-dir",
            str(resumed_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert resumed.returncode == 0, resumed.stderr + resumed.stdout

    resumed_raw = [
        json.loads(line)
        for line in (resumed_dir / "raw_trials.jsonl").read_text().splitlines()
        if line.strip()
    ]
    assert len(resumed_raw) == 10

    resumed_primary = json.loads((resumed_dir / "results_wp52_primary.json").read_text())
    resumed_sp = json.loads((resumed_dir / "results_wp52_set_phases.json").read_text())
    assert len(resumed_primary["trials"]) == 8
    assert len({t["trial_id"] for t in resumed_primary["trials"]}) == 8
    assert len(resumed_sp["trials"]) == 2
    assert len({t["trial_id"] for t in resumed_sp["trials"]}) == 2

    all_resumed = {t["trial_id"]: t for t in resumed_primary["trials"] + resumed_sp["trials"]}
    assert all_resumed[outer_row["trial_id"]]["status"] == "OUTER_TIMEOUT"
    assert dropped_row["trial_id"] in all_resumed
    assert all(t["case_id"] in DEV_SMOKE_CASES for t in all_resumed.values())
