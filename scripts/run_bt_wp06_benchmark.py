#!/usr/bin/env python3
"""Run matched, isolated WP06 trials on author kernels or a smoke fixture."""

import argparse
import csv
import hashlib
import json
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTHOR_BENCHMARKS = Path("/private/tmp/stage6-sat-mapit-original/benchmarks")
KERNELS = ("BitCount", "GSM", "ReverseBits", "SHA1", "SHA2", "StringSearch", "sqrt")
FACTORIAL_VARIANTS = ("o6", "o6_a", "o6_b", "o6_c", "o6_ab", "o6_ac", "o6_bc", "o6_abc")


def author_kernel(name, root):
    directory = root / name
    node_file = next(directory.glob("*_nodes"), None)
    if node_file is None:
        raise FileNotFoundError(f"no *_nodes file in {directory}")
    prefix = node_file.name[:-6]
    nodes = []
    for line in node_file.read_text().splitlines():
        fields = line.split()
        if fields:
            nodes.append(int(fields[0]))
    edges = []
    for line in (directory / f"{prefix}_edges").read_text().splitlines():
        fields = line.split()
        if len(fields) >= 3:
            edges.append([int(fields[0]), int(fields[1]), int(fields[2])])
    return {"case_id": name, "nodes": nodes, "edges": edges,
            "architecture": {"rows": 4, "cols": 4}}


def _run_trial(payload, case, variant, repetition, args, outdir):
    with tempfile.TemporaryDirectory(prefix="bt-wp06-") as tmp:
        tmp = Path(tmp)
        source = tmp / "input.json"
        result_dir = tmp / "result"
        source.write_text(json.dumps(payload, sort_keys=True) + "\n")
        seed = args.seed + repetition
        command = [sys.executable, "-m", "src.cgra_a1_official_runner",
                   "--input-json", str(source), "--variant", variant,
                   "--model", "A1", "--register-count", str(args.register_count),
                   "--max-ii", str(args.max_ii), "--wall-timeout", str(args.timeout),
                   "--ra-timeout", str(args.ra_timeout), "--seed", str(seed),
                   "--output-dir", str(result_dir)]
        started = time.monotonic()
        try:
            proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                  timeout=args.timeout + 5)
            exit_status, stdout, stderr, timeout_reason = proc.returncode, proc.stdout, proc.stderr, None
        except subprocess.TimeoutExpired as error:
            exit_status, stdout, stderr, timeout_reason = None, error.stdout or "", error.stderr or "", "outer_wall_timeout"
        elapsed = time.monotonic() - started
        record_path = result_dir / "trial_record.json"
        record = json.loads(record_path.read_text()) if record_path.exists() else {}
        return {
            "trial_id": f"{case}:{variant}:r{repetition}", "case_id": case,
            "variant": variant, "repetition": repetition, "status": record.get("search_status", "timeout" if timeout_reason else "worker_error"),
            "solver_reported_minimum_ii": record.get("solver_reported_minimum_ii", record.get("minimum_ii")),
            "independently_certified_minimum_ii": record.get("independently_certified_minimum_ii"),
            "independent_validation": record.get("independent_validation", False),
            "canonical_topology_hash": record.get("canonical_topology_hash"),
            "solver_seed_applied": record.get("solver_seed_applied", False),
            "raw_command": command,
            "raw_config": {"model": "A1", "register_count": args.register_count,
                           "max_ii": args.max_ii, "timeout_seconds": args.timeout,
                           "ra_timeout_seconds": args.ra_timeout, "seed": seed},
            "wall_time_seconds": record.get("wall_time_seconds", elapsed),
            "exit_status": exit_status if exit_status is not None else record.get("exit_status"),
            "timeout_reason": timeout_reason or record.get("timeout_reason"),
            "full_timeout_failure_reason": record.get("full_timeout_failure_reason") or
                (f"timeout={timeout_reason}" if timeout_reason else f"exit={exit_status}; stderr={stderr}"),
            "input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "witness_sha256": record.get("witness_sha256"),
            "stdout": stdout, "stderr": stderr,
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", choices=KERNELS, default="BitCount")
    parser.add_argument("--benchmark-root", type=Path, default=AUTHOR_BENCHMARKS)
    parser.add_argument("--variant", action="append", help="repeat for matched solver variants")
    parser.add_argument("--factorial", action="store_true", help="run the 2^3 A/B/C ablation")
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--seed", type=int, default=20261216)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--ra-timeout", type=float, default=5)
    parser.add_argument("--max-ii", type=int, default=30)
    parser.add_argument("--register-count", type=int, choices=(4, 10), default=4)
    parser.add_argument("--output-prefix", type=Path, default=Path("bt_wp06_benchmark"))
    parser.add_argument("--smoke", action="store_true", help="run one tiny local end-to-end trial")
    args = parser.parse_args(argv)
    if args.repetitions < 1:
        parser.error("--repetitions must be positive")
    if args.smoke:
        payload = {"case_id": "smoke-two-node", "nodes": [0, 1], "edges": [[0, 1, 0]],
                   "architecture": {"rows": 4, "cols": 4}}
        case = "smoke-two-node"
    else:
        payload = author_kernel(args.kernel, args.benchmark_root)
        case = args.kernel
    variants = FACTORIAL_VARIANTS if args.factorial else (args.variant or ["o6_b"])
    trials = [(case, v, r) for r in range(1, args.repetitions + 1) for v in variants]
    random.Random(args.seed).shuffle(trials)
    rows = [_run_trial(payload, c, v, r, args, args.output_prefix.parent)
            for c, v, r in trials]
    json_path = args.output_prefix.with_suffix(".jsonl")
    csv_path = args.output_prefix.with_suffix(".csv")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))
    fields = list(rows[0]) if rows else []
    with csv_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"trials": len(rows), "json_ledger": str(json_path), "csv_ledger": str(csv_path)}, sort_keys=True))
    return 0 if rows and all(row["independent_validation"] for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
