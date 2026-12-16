"""Run one solver command and emit a provenance-complete JSON record."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import threading
import time


def _versions():
    result = {"python": sys.version.split()[0]}
    for package in ("python-sat", "pytest"):
        try:
            result[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            result[package] = None
    return result


def run(command, *, input_path, architecture, ii, seed, timeout_seconds=None):
    """Execute command; memory RSS is sampled from the worker process when possible."""
    input_path = Path(input_path)
    started = time.perf_counter()
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    peak_rss = None
    finished = threading.Event()

    def sample_rss():
        nonlocal peak_rss
        while not finished.is_set() and proc.poll() is None:
            try:
                raw = subprocess.check_output(["ps", "-o", "rss=", "-p", str(proc.pid)], text=True).strip()
                if raw:
                    peak_rss = max(peak_rss or 0, int(raw) * 1024)
            except (OSError, ValueError, subprocess.CalledProcessError):
                pass
            finished.wait(0.02)

    sampler = threading.Thread(target=sample_rss, daemon=True)
    sampler.start()
    timeout_class = "none"
    try:
        stdout, stderr = proc.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        timeout_class = "wall"
        proc.kill()
        stdout, stderr = proc.communicate()
    finished.set()
    sampler.join()
    wall = time.perf_counter() - started
    try:
        payload = json.loads(stdout) if stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    return {
        "schema_version": 1, "commit_sha": commit,
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "solver_versions": payload.get("solver_versions", {
            "worker_command": Path(command[0]).name, "python-sat": _versions()["python-sat"],
        }),
        "dependency_versions": _versions(), "architecture": architecture, "R": ii, "seed": seed,
        "wall_time_seconds": wall, "inner_time_seconds": payload.get("inner_time_seconds"),
        "worker_peak_rss_bytes": peak_rss, "cgroup_peak_bytes": None,
        "exit_status": proc.returncode, "timeout_class": timeout_class,
        "witness_artifact": payload.get("witness_artifact"),
        "independent_validation": payload.get("independent_validation"),
        "stderr": stderr,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--architecture", required=True)
    parser.add_argument("--ii", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--timeout", type=float)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("provide a worker command after --")
    record = run(command, input_path=args.input, architecture=args.architecture, ii=args.ii,
                 seed=args.seed, timeout_seconds=args.timeout)
    print(json.dumps(record, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
