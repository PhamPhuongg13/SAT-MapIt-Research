#!/usr/bin/env python3
"""Run the frozen official campaign as isolated, time-limited solver trials."""

import argparse
import csv
import hashlib
import json
import os
import platform
import random
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

VARIANT_REGISTRY = {name: name for name in
                   ("o0", "o6", "o6_b", "o6_prog", "o9", "exact_temporal_o6", "adaptive")}
VARIANTS = tuple(VARIANT_REGISTRY)
INPUTS = ("sha11", "long_pres_16", "high_fanout", "scale_24",
          "long_preservation-24", "high_fanout-24", "sparse_recurrence-24")
LOCAL = ("sha11", "long_pres_16", "high_fanout", "scale_24")
DEV24 = ("long_preservation-24", "high_fanout-24", "sparse_recurrence-24")
CSV_FIELDS = ("trial_id", "phase", "case_id", "variant", "repetition", "status",
              "minimum_ii", "initiation_interval", "wall_time_seconds", "exit_status",
              "timeout_reason", "input_sha256", "witness_sha256", "canonical_topology_hash",
              "solver_reported_minimum_ii", "independently_certified_minimum_ii",
              "solver_seed_applied", "full_timeout_failure_reason")


def register_variant(name, runner_variant=None):
    """Add a campaign label and the runner variant it invokes."""
    if not name or name in VARIANT_REGISTRY:
        raise ValueError(f"invalid or existing campaign variant: {name!r}")
    VARIANT_REGISTRY[name] = runner_variant or name


def build_plan(phase):
    if phase == "env":
        return []
    if phase == "main":
        trials = [("main", case, variant, rep, "minimum_ii")
                  for case in INPUTS for variant in VARIANTS for rep in range(1, 4)]
        random.Random(20261216).shuffle(trials)
        return trials
    cases = {
        "regression": INPUTS,
        "ablation": LOCAL,
        "scalability": DEV24,
        "holdout": (),
        "original": ("sha11",),
    }.get(phase)
    if phase == "ablation":
        abl_variants = ("o6", "o6_prog", "exact_temporal_only", "exact_temporal_o6",
                        "exact_temporal_o6_prog", "adaptive", "skip_aware")
        return [(phase, case, variant, 1, "minimum_ii")
                for case in cases for variant in abl_variants]
    if phase == "holdout":
        # The holdout payloads are materialized from the frozen V3 manifest at runtime.
        return [(phase, f"holdout:{i}", v, 1, "minimum_ii")
                for i in range(1, 24) for v in ("o6", "exact_temporal_o6", "skip_aware")]
    return [(phase, case, variant, 1, "minimum_ii")
            for case in cases for variant in VARIANTS]


def env_manifest(campaign):
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = None, None
    return {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "campaign_dir": str(campaign), "commit_sha": commit, "dirty_worktree": dirty,
        "system": platform.system(), "release": platform.release(),
        "machine": platform.machine(), "processor": platform.processor(),
        "cpu_count": os.cpu_count(), "python": sys.version,
        "taskset_available": shutil.which("taskset") is not None,
        "systemd_run_available": shutil.which("systemd-run") is not None,
        "isolation_policy": {"cpu_affinity": "CPU 0", "memory_cap_bytes": 8589934592,
                             "workers": 1},
        "isolation_status": "pending trial inspection; see per-record isolation fields",
        "runner_module_available": _module_available(),
    }


def _module_available():
    try:
        return subprocess.run([sys.executable, "-c",
                               "import importlib.util; raise SystemExit(importlib.util.find_spec('src.cgra_a1_official_runner') is None)"],
                              capture_output=True).returncode == 0
    except OSError:
        return False


def validate_campaign_inputs(campaign):
    manifest = json.loads((campaign / "EXPERIMENT_INPUT_MANIFEST.json").read_text())
    for entry in manifest["inputs"]:
        payload = (campaign / entry["path"]).read_bytes()
        if hashlib.sha256(payload).hexdigest() != entry["sha256"]:
            raise ValueError(f"checksum mismatch for {entry['path']}")
        if hashlib.sha256(payload.rstrip(b"\n")).hexdigest() != entry["serialized_payload_sha256"]:
            raise ValueError(f"serialized payload checksum mismatch for {entry['path']}")


def _holdout_payloads(repo_root):
    manifest = json.loads((repo_root / "docs/correctness_recovery/20261216t0254z/CHALLENGE_SET_MANIFEST_V3.json").read_text())
    freeze = json.loads((repo_root / "docs/correctness_recovery/20261216t0254z/HOLDOUT_FREEZE_MANIFEST.json").read_text())
    frozen = {entry["case_id"] for entry in freeze["cases"]}
    def connections(a):
        rows, cols, topology = a["rows"], a["cols"], a["topology"]
        offsets = ((0, 1), (0, -1), (1, 0), (-1, 0))
        if topology == "king":
            offsets += ((1, 1), (1, -1), (-1, 1), (-1, -1))
        result = {}
        for y in range(rows):
            for x in range(cols):
                i = y * cols + x
                linked = set()
                for dy, dx in offsets:
                    yy, xx = y + dy, x + dx
                    if topology == "torus":
                        yy, xx = yy % rows, xx % cols
                    if 0 <= yy < rows and 0 <= xx < cols and yy * cols + xx != i:
                        linked.add(yy * cols + xx)
                result[str(i)] = sorted(linked)
        return result
    cases = [case for case in manifest["cases"] if case["case_id"] in frozen]
    if {case["case_id"] for case in cases} != frozen:
        raise RuntimeError("holdout freeze and V3 manifest case IDs differ")
    payloads = {}
    for case in cases:
        payloads[case["case_id"]] = {
            "case_id": case["case_id"], "split": "holdout", "nodes": case["nodes"],
            "edges": case["edges"], "connections": connections(case["architecture"]),
            "max_ii": max(30, case.get("target_ii", 1)), "register_count": 4,
        }
    return payloads


def kill_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=0.5)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def write_trial(trial, campaign, repo_root, deadline, counters):
    phase, case_id, variant, repetition, measure = trial
    temp_path = None
    if case_id.startswith("holdout:"):
        key = case_id.split(":", 1)[1]
        payload = counters["holdout_payloads"][key]
        import tempfile
        handle = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        json.dump(payload, handle)
        handle.close()
        input_path = Path(handle.name)
        temp_path = input_path
    else:
        input_path = campaign / "inputs" / f"{case_id}.json"
    input_sha = hashlib.sha256(input_path.read_bytes()).hexdigest()
    from src.cgra_a1_official_runner import _load_input, canonical_topology_hash
    _, _, _, links, rows, cols = _load_input(input_path)
    trial_id = f"{phase}:{case_id}:{variant}:r{repetition}"
    safe_id = trial_id.replace(":", "__")
    trial_dir = campaign / "witnesses" / safe_id
    trial_dir.mkdir(parents=True, exist_ok=True)
    max_ii = json.loads(input_path.read_text()).get("max_ii", 30)
    seed = 20261216 + repetition
    command = [sys.executable, "-m", "src.cgra_a1_official_runner",
               "--input-json", str(input_path), "--variant", VARIANT_REGISTRY[variant],
               "--model", "A1", "--register-count", "4", "--max-ii", str(max_ii),
               "--wall-timeout", "30", "--ra-timeout", "5",
               "--temporal-budget-assignments", "4", "--temporal-budget-seconds", "2.0",
               "--seed", str(seed), "--output-dir", str(trial_dir)]
    taskset = shutil.which("taskset")
    affinity = "unavailable"
    if taskset and platform.system() == "Linux":
        command = [taskset, "-c", "0", *command]
        affinity = "applied"
    cgroup = "unavailable"
    systemd = shutil.which("systemd-run")
    if systemd and platform.system() == "Linux":
        command = [systemd, "--user", "--scope", "--quiet", "--property=MemoryMax=8G", "--", *command]
        cgroup = "requested"
    now = time.monotonic()
    left = deadline - now
    record = {"trial_id": trial_id, "phase": phase, "case_id": case_id,
              "variant": variant, "repetition": repetition, "measure": measure,
              "command": command, "input_sha256": input_sha,
              "raw_config": {"model": "A1", "register_count": 4, "max_ii": max_ii,
                             "wall_timeout_seconds": 30, "ra_timeout_seconds": 5,
                             "seed": seed, "temporal_budget_assignments": 4,
                             "temporal_budget_seconds": 2.0},
              "canonical_topology_hash": canonical_topology_hash(rows, cols, links),
              "solver_seed_applied": False,
              "started_at_utc": datetime.now(timezone.utc).isoformat(),
              "isolation": {"cpu0_affinity": affinity, "cgroup_8g": cgroup,
                            "workers": 1}}
    if left <= 0:
        record.update(status="NOT_STARTED_LEASE_EXPIRED", exit_status=None, wall_time_seconds=0)
    else:
        started = time.monotonic()
        proc = subprocess.Popen(command, cwd=repo_root, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            stdout, stderr = proc.communicate(timeout=min(35, left))
            record.update(stdout=stdout, stderr=stderr, exit_status=proc.returncode,
                          wall_time_seconds=time.monotonic() - started,
                          status="completed", timeout_reason=None)
            trial_rec_path = trial_dir / "trial_record.json"
            if trial_rec_path.exists():
                parsed = json.loads(trial_rec_path.read_text())
                record.update(parsed)
                record["status"] = parsed.get("search_status") or ("completed" if proc.returncode == 0 else "worker_error")
            else:
                try:
                    parsed = json.loads(stdout.strip().splitlines()[-1]) if stdout.strip() else {}
                    record.update(parsed)
                    if parsed.get("search_status"):
                        record["status"] = parsed["search_status"]
                    elif proc.returncode:
                        record["status"] = "worker_error"
                except (json.JSONDecodeError, IndexError):
                    record["status"] = "worker_error" if proc.returncode else "invalid_json_output"
        except subprocess.TimeoutExpired:
            kill_group(proc)
            stdout, stderr = proc.communicate()
            record.update(stdout=stdout, stderr=stderr, exit_status=proc.returncode,
                          wall_time_seconds=time.monotonic() - started,
                          status="timeout", timeout_reason=("lease" if time.monotonic() >= deadline else "wall"))
        if cgroup == "requested" and "Interactive authentication required" in (record.get("stderr") or ""):
            record["isolation"]["cgroup_8g"] = "not_confirmed"
        elif cgroup == "requested":
            record["isolation"]["cgroup_8g"] = "applied"
    record["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    record.setdefault("solver_reported_minimum_ii", record.get("minimum_ii"))
    record.setdefault("independently_certified_minimum_ii",
                      record.get("minimum_ii") if record.get("independent_validation") is True else None)
    record.setdefault("solver_seed_applied", False)
    record.setdefault("full_timeout_failure_reason", (
        f"timeout={record.get('timeout_reason')}" if record.get("timeout_reason") else
        f"status={record.get('status')} exit={record.get('exit_status')} "
        f"search_reason={record.get('search_reason')} stderr={record.get('stderr', '')}"))
    with (campaign / "MATCHED_BENCHMARK_RAW.jsonl").open("a") as raw:
        raw.write(json.dumps(record, sort_keys=True) + "\n")
    csv_path = campaign / "MATCHED_BENCHMARK_RESULTS.csv"
    _append_csv(csv_path, CSV_FIELDS, {k: record.get(k) for k in CSV_FIELDS})
    if record.get("witness_artifact") or record.get("witness_sha256"):
        _append_csv(campaign / "WITNESS_VALIDATION_LEDGER.csv",
                    ("trial_id", "case_id", "variant", "witness_artifact", "witness_sha256",
                     "independent_validation", "validator_exit_code", "validator_output"),
                    {"trial_id": trial_id, "case_id": case_id, "variant": variant,
                     **{k: record.get(k) for k in ("witness_artifact", "witness_sha256",
                         "independent_validation", "validator_exit_code", "validator_output")}})
    if record.get("status") not in ("completed", "PROVEN_FEASIBLE", "PROVEN_INFEASIBLE", "SAT", "UNSAT", "UNKNOWN", "FEASIBLE", "INFEASIBLE") or record.get("timeout_reason"):
        _append_csv(campaign / "EXPERIMENT_FAILURE_LEDGER.csv",
                    ("trial_id", "phase", "case_id", "variant", "status", "exit_status",
                     "timeout_reason", "stderr"),
                    {k: record.get(k) for k in ("trial_id", "phase", "case_id", "variant",
                     "status", "exit_status", "timeout_reason", "stderr")})
    if temp_path:
        temp_path.unlink(missing_ok=True)
    _update_isolation_manifest(campaign, record)
    counters["completed"] += 1
    print(f"{counters['completed']}: {trial_id} -> {record['status']}", flush=True)
    return record


def _append_csv(path, fields, row):
    exists = path.exists()
    with path.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def _update_isolation_manifest(campaign, record):
    path = campaign / "VM_ENVIRONMENT_MANIFEST.json"
    if not path.exists():
        return
    manifest = json.loads(path.read_text())
    summary = manifest.setdefault("trial_isolation_status", {"trials": 0, "cpu0_applied": 0,
                                                                "cgroup_8g_requested": 0, "cgroup_8g_applied": 0})
    summary["trials"] += 1
    summary["cpu0_applied"] += record["isolation"]["cpu0_affinity"] == "applied"
    summary["cgroup_8g_requested"] += record["isolation"]["cgroup_8g"] in ("requested", "applied")
    summary["cgroup_8g_applied"] = summary.get("cgroup_8g_applied", 0) + (record["isolation"]["cgroup_8g"] == "applied")
    manifest["isolation_status"] = "per-trial requests summarized; see raw JSONL for each trial"
    path.write_text(json.dumps(manifest, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign-dir", type=Path,
                        default=Path("docs/official_experimental_campaign/20261216t0443z"))
    parser.add_argument("--phase", choices=("env", "regression", "main", "ablation",
                        "scalability", "holdout", "original", "all"), default="main")
    parser.add_argument("--lease-minutes", type=float, default=105)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    campaign = args.campaign_dir.resolve()
    repo_root = Path.cwd()
    phases = ("env", "regression", "main", "ablation", "scalability", "holdout", "original") if args.phase == "all" else (args.phase,)
    plan = [(p, t) for p in phases for t in build_plan(p)]
    validate_campaign_inputs(campaign)
    if args.dry_run:
        print(json.dumps({"campaign_dir": str(campaign), "phases": phases,
                          "planned_trials": len(plan), "main_trials": len(build_plan("main")),
                          "lease_minutes": args.lease_minutes,
                          "trials_by_phase": {p: len(build_plan(p)) for p in phases}}, sort_keys=True))
        return 0
    campaign.mkdir(parents=True, exist_ok=True)
    (campaign / "VM_ENVIRONMENT_MANIFEST.json").write_text(
        json.dumps(env_manifest(campaign), indent=2) + "\n")
    if args.phase == "env":
        manifest_path = campaign / "VM_ENVIRONMENT_MANIFEST.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["isolation_status"] = "environment recorded; no solver trials in env phase"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        return 0
    deadline = time.monotonic() + max(0, args.lease_minutes) * 60
    counters = {"completed": 0}
    if "holdout" in phases:
        payloads = _holdout_payloads(repo_root)
        counters["holdout_payloads"] = payloads
        expanded = []
        for phase, trial in plan:
            if phase == "holdout":
                expanded.extend((phase, (phase, f"holdout:{case_id}", variant, 1, "minimum_ii"))
                                for case_id in payloads for variant in ("o6", "exact_temporal_o6", "skip_aware"))
            else:
                expanded.append((phase, trial))
        plan = expanded
    for _, trial in plan:
        if time.monotonic() >= deadline:
            print("Lease reached; stopped before starting the next trial.", file=sys.stderr)
            break
        write_trial(trial, campaign, repo_root, deadline, counters)
        if time.monotonic() >= deadline:
            print("Lease reached; campaign stopped after current trial.", file=sys.stderr)
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
