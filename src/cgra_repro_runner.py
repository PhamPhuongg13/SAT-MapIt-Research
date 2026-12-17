"""Run one solver command and emit a provenance-complete JSON record."""

from __future__ import annotations

from datetime import datetime, timezone
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid


RSS_SAMPLING_INTERVAL_SECONDS = 0.05
TIMEOUT_GRACE_SECONDS = 0.15


def _versions():
    result = {"python": sys.version.split()[0]}
    for package in ("python-sat", "pytest"):
        try:
            result[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            result[package] = None
    return result


def read_record(source):
    """Read v1 or v2 JSON records; v1 aliases remain available to old consumers."""
    record = json.loads(Path(source).read_text()) if isinstance(source, (str, Path)) else dict(source)
    version = record.get("schema_version", 1)
    if version == 1:
        record.setdefault("initiation_interval", record.get("ii", record.get("R")))
        record.setdefault("register_count", record.get("registers"))
        record.setdefault("minimum_ii", None)
        record.setdefault("max_ii", None)
        record.setdefault("solver_config", {})
        record.setdefault("search_status", None)
        record.setdefault("timeout_reason", record.get("timeout_class"))
        record["schema_version"] = 2
    elif version != 2:
        raise ValueError(f"unsupported repro record schema: {version}")
    return record


def _rss_metrics(pid):
    try:
        status = Path(f"/proc/{pid}/status").read_text()
        metrics = {}
        for line in status.splitlines():
            if line.startswith(("VmRSS:", "VmHWM:")):
                metrics[line.split(":", 1)[0]] = int(line.split()[1]) * 1024
        if "VmRSS" in metrics:
            return metrics["VmRSS"], metrics.get("VmHWM")
    except (OSError, ValueError):
        pass
    try:
        value = subprocess.check_output(["ps", "-o", "rss=", "-p", str(pid)], text=True).strip()
        rss = int(value) * 1024 if value else None
        return rss, None
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None, None


def _tree_rss_bytes(pgid):
    try:
        values = subprocess.check_output(["ps", "-o", "rss=", "-g", str(pgid)], text=True).split()
        return sum(int(value) for value in values) * 1024 if values else None
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None


def _cgroup_info(pid):
    """Read cgroup v2 path, memory.peak, and memory.max for pid when exposed."""
    try:
        line = next(line for line in Path(f"/proc/{pid}/cgroup").read_text().splitlines()
                    if line.startswith("0::"))
        cgroup_path = line[3:].strip()
        cg_dir = Path("/sys/fs/cgroup") / cgroup_path.lstrip("/")
        peak_raw = (cg_dir / "memory.peak").read_text().strip()
        peak_bytes = int(peak_raw) if peak_raw.isdigit() else None
        max_bytes = None
        try:
            max_raw = (cg_dir / "memory.max").read_text().strip()
            max_bytes = "max" if max_raw == "max" else (int(max_raw) if max_raw.isdigit() else max_raw)
        except OSError:
            pass
        return {
            "cgroup_path": cgroup_path,
            "memory_peak_bytes": peak_bytes,
            "memory_max_bytes": max_bytes,
        }
    except (OSError, ValueError, StopIteration):
        return None


_SYSTEMD_USER_SCOPE_OK = None


def _systemd_scope_prefix(unit_name):
    """Return systemd-run --user --scope prefix on Linux when functional."""
    global _SYSTEMD_USER_SCOPE_OK
    if not sys.platform.startswith("linux"):
        return None
    if shutil.which("systemd-run") is None:
        return None
    if _SYSTEMD_USER_SCOPE_OK is None:
        try:
            probe = subprocess.run(
                ["systemd-run", "--user", "--scope", "-q", "--", "true"],
                capture_output=True, text=True, timeout=5.0,
            )
            _SYSTEMD_USER_SCOPE_OK = (probe.returncode == 0)
        except (OSError, subprocess.SubprocessError):
            _SYSTEMD_USER_SCOPE_OK = False
    if not _SYSTEMD_USER_SCOPE_OK:
        return None
    return [
        "systemd-run", "--user", "--scope", "-q",
        f"--unit={unit_name}", "-p", "MemoryAccounting=yes", "--",
    ]


def _kill_process_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=TIMEOUT_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=TIMEOUT_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def run(command, *, input_path, architecture, ii=None, initiation_interval=None,
        minimum_ii=None, register_count=None, max_ii=None, solver_config=None,
        search_status=None, seed=None, timeout_seconds=None):
    """Execute command; sample worker and process-group RSS until it exits."""
    input_path = Path(input_path)
    command = [str(part) for part in command]
    if initiation_interval is None:
        initiation_interval = ii  # v1 caller compatibility
    started = time.perf_counter()
    input_sha256 = hashlib.sha256(input_path.read_bytes()).hexdigest()
    unit_name = f"satmapit-trial-{os.getpid()}-{uuid.uuid4().hex[:10]}"
    scope_prefix = _systemd_scope_prefix(unit_name)
    launch_cmd = (scope_prefix + command) if scope_prefix else command
    expected_identity = f"{unit_name}.scope" if scope_prefix else None
    proc = subprocess.Popen(launch_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True)
    worker_sampled_rss = worker_last_rss = worker_peak_rss = tree_peak_rss = None
    cgroup_peak = cgroup_path = cgroup_memory_max = cgroup_peak_ts = None
    cgroup_isolated = False
    cgroup_membership_verified = False
    finished = threading.Event()

    def sample_rss():
        nonlocal worker_sampled_rss, worker_last_rss, worker_peak_rss, tree_peak_rss
        nonlocal cgroup_peak, cgroup_path, cgroup_memory_max, cgroup_peak_ts
        nonlocal cgroup_isolated, cgroup_membership_verified
        while not finished.is_set():
            worker_rss, worker_hwm = _rss_metrics(proc.pid)
            if worker_rss is not None:
                worker_last_rss = worker_rss
                worker_sampled_rss = max(worker_sampled_rss or 0, worker_rss)
            if worker_hwm is not None:
                worker_peak_rss = max(worker_peak_rss or 0, worker_hwm)
            tree_rss = _tree_rss_bytes(proc.pid)
            if tree_rss is not None:
                tree_peak_rss = max(tree_peak_rss or 0, tree_rss)
            cg = _cgroup_info(proc.pid)
            if cg is not None:
                cgroup_path = cg["cgroup_path"]
                if cg["memory_max_bytes"] is not None:
                    cgroup_memory_max = cg["memory_max_bytes"]
                if expected_identity and expected_identity in cgroup_path:
                    cgroup_isolated = True
                    cgroup_membership_verified = True
                    if cg["memory_peak_bytes"] is not None:
                        cgroup_peak = max(cgroup_peak or 0, cg["memory_peak_bytes"])
                        cgroup_peak_ts = datetime.now(timezone.utc).isoformat()
            finished.wait(RSS_SAMPLING_INTERVAL_SECONDS)

    sampler = threading.Thread(target=sample_rss, daemon=True)
    sampler.start()
    timeout_reason = None
    try:
        stdout, stderr = proc.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        timeout_reason = "wall_timeout"
        _kill_process_group(proc)
        # All descendants in the session have been killed, so inherited pipe ends close.
        stdout, stderr = proc.communicate()
    finally:
        finished.set()
        sampler.join(timeout=RSS_SAMPLING_INTERVAL_SECONDS * 2)
        for pipe in (proc.stdout, proc.stderr):
            if pipe and not pipe.closed:
                pipe.close()
    wall = time.perf_counter() - started
    try:
        payload = json.loads(stdout) if stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = None, None
    host = {"system": platform.system(), "release": platform.release(),
            "machine": platform.machine(), "python": platform.python_version()}
    applied_seed = payload.get("solver_seed_applied")
    return {
        "schema_version": 2, "commit_sha": commit, "dirty_worktree": dirty,
        "input_sha256": input_sha256, "command": command,
        "solver_versions": payload.get("solver_versions", {
            "worker_command": Path(command[0]).name, "python-sat": _versions()["python-sat"],
        }),
        "dependency_versions": _versions(), "host_info": host,
        "architecture": architecture, "initiation_interval": initiation_interval,
        "minimum_ii": payload.get("minimum_ii", minimum_ii),
        "register_count": register_count, "max_ii": max_ii,
        "solver_config": payload.get("solver_config", solver_config or {}),
        "search_status": payload.get("search_status", search_status),
        "seed": seed, "solver_seed_applied": bool(applied_seed) if applied_seed is not None else False,
        "wall_time_seconds": wall, "inner_time_seconds": payload.get("inner_time_seconds"),
        "worker_sampled_rss_bytes": worker_sampled_rss,
        "worker_last_rss_bytes": worker_last_rss,
        "worker_peak_rss_bytes": worker_peak_rss,
        "worker_vmhwm_bytes": worker_peak_rss,
        "process_tree_peak_bytes": tree_peak_rss,
        "python_alloc_peak_bytes": payload.get("python_alloc_peak_bytes"),
        "rss_sampling_interval_seconds": RSS_SAMPLING_INTERVAL_SECONDS,
        "cgroup_isolated": cgroup_isolated,
        "cgroup_path": cgroup_path,
        "cgroup_identity": expected_identity if cgroup_isolated else None,
        "cgroup_memory_max_bytes": cgroup_memory_max,
        "cgroup_worker_membership_verified": cgroup_membership_verified,
        "cgroup_peak_bytes": cgroup_peak if (cgroup_isolated and cgroup_membership_verified) else None,
        "cgroup_peak_timestamp_utc": cgroup_peak_ts,
        "exit_status": proc.returncode,
        "timeout_class": "wall" if timeout_reason else "none", "timeout_reason": timeout_reason,
        "witness_artifact": payload.get("witness_artifact"),
        "witness_sha256": payload.get("witness_sha256"),
        "validator_exit_code": payload.get("validator_exit_code"),
        "validator_output": payload.get("validator_output"),
        "independent_validation": payload.get("independent_validation"), "stderr": stderr,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--architecture", required=True)
    parser.add_argument("--ii", type=int)
    parser.add_argument("--minimum-ii", type=int)
    parser.add_argument("--register-count", type=int)
    parser.add_argument("--max-ii", type=int)
    parser.add_argument("--solver-config", default="{}")
    parser.add_argument("--search-status")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--timeout", type=float)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("provide a worker command after --")
    record = run(command, input_path=args.input, architecture=args.architecture, ii=args.ii,
                 minimum_ii=args.minimum_ii, register_count=args.register_count, max_ii=args.max_ii,
                 solver_config=json.loads(args.solver_config), search_status=args.search_status,
                 seed=args.seed, timeout_seconds=args.timeout)
    print(json.dumps(record, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
