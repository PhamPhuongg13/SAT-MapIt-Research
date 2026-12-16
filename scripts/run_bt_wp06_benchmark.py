#!/usr/bin/env python3
"""Run matched, isolated WP06 trials on author kernels or a smoke fixture."""

import argparse
import csv
import hashlib
import json
import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTHOR_BENCHMARKS = ROOT / "benchmarks"
KERNELS = ("BitCount", "GSM", "ReverseBits", "SHA1", "SHA2", "StringSearch", "sqrt")
FACTORIAL_VARIANTS = tuple(f"o6_factorial_{index:04b}" for index in range(16))
GENERALIZED_VARIANTS = ("o6", "o6_b", "o6_a2", "o6_b2", "o6_c2", "o6_b_b2",
                        "o6_b2_c2", "o6_a2_b", "o6_bound_only", "o6_b3p",
                        "o6_b3p_b2", "o6_b3p_a2", "night_unified")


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
    seen_edges = set()
    for line in (directory / f"{prefix}_edges").read_text().splitlines():
        fields = line.split()
        if len(fields) >= 3:
            edge = (int(fields[0]), int(fields[1]), int(fields[2]))
            if edge not in seen_edges:
                edges.append(list(edge))
                seen_edges.add(edge)
    return {"case_id": name, "nodes": nodes, "edges": edges,
            "architecture": {"rows": 4, "cols": 4}}


def generalized_cases(root):
    cases = [author_kernel(name, root) for name in KERNELS]
    cases.extend([
        {"case_id": "pure_star_high_fanout", "nodes": list(range(12)), "edges": [[0, v, 0] for v in range(1, 12)], "architecture": {"rows": 4, "cols": 4}},
        {"case_id": "pure_star_high_fanout_24", "nodes": list(range(24)), "edges": [[0, v, 0] for v in range(1, 24)], "architecture": {"rows": 4, "cols": 4}},
        {"case_id": "near_star", "nodes": list(range(24)), "edges": [[0, v, 0] for v in range(1, 18)] + [[v, v + 1, 0] for v in range(18, 23)], "architecture": {"rows": 4, "cols": 4}},
        {"case_id": "multiple_hubs", "nodes": list(range(12)), "edges": [[0, v, 0] for v in (2, 3, 4, 5, 6)] + [[1, v, 0] for v in (3, 4, 7, 8, 9)], "architecture": {"rows": 4, "cols": 4}},
        {"case_id": "shared_consumers", "nodes": list(range(8)), "edges": [[0, v, 0] for v in (2, 3, 4, 5)] + [[1, v, 0] for v in (3, 4, 6, 7)], "architecture": {"rows": 4, "cols": 4}},
        {"case_id": "high_fanout_scc", "nodes": list(range(8)), "edges": [[0, v, 0] for v in range(1, 7)] + [[6, 7, 0], [7, 0, 1]], "architecture": {"rows": 4, "cols": 4}},
        {"case_id": "loop_carried", "nodes": list(range(6)), "edges": [[i, i + 1, 0] for i in range(5)] + [[5, 0, 1]], "architecture": {"rows": 4, "cols": 4}},
        {"case_id": "register_pressure", "nodes": list(range(10)), "edges": [[0, i, 0] for i in range(1, 7)] + [[i, 7, 0] for i in range(1, 7)] + [[7, 8, 0], [8, 9, 0]], "architecture": {"rows": 4, "cols": 4}},
    ])
    mesh = {p: set() for p in range(16)}
    king = {p: set() for p in range(16)}
    for r in range(4):
        for c in range(4):
            p = 4 * r + c
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr, cc = r + dr, c + dc
                    if (dr or dc) and 0 <= rr < 4 and 0 <= cc < 4:
                        king[p].add(4 * rr + cc)
                        if abs(dr) + abs(dc) == 1:
                            mesh[p].add(4 * rr + cc)
    for name, links in (("mesh", mesh), ("king", king)):
        cases.append({"case_id": f"topology_{name}", "nodes": list(range(12)),
                      "edges": [[0, v, 0] for v in range(1, 12)],
                      "connections": {str(k): sorted(v) for k, v in links.items()},
                      "architecture": {"rows": 4, "cols": 4}})
    cases.append({"case_id": "topology_torus", "nodes": list(range(12)),
                  "edges": [[0, v, 0] for v in range(1, 12)],
                  "architecture": {"rows": 4, "cols": 4}})
    return cases


def _run_trial(payload, case, variant, repetition, args, outdir):
    trial_dir = outdir / "bt_wp06_trials" / case / variant / f"s{args.seed}-r{repetition}"
    trial_dir.mkdir(parents=True, exist_ok=True)
    source = trial_dir / "input.json"
    result_dir = trial_dir / "result"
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
            "variant": variant, "repetition": repetition,
            "status": record.get("search_status") or
                ("timeout" if timeout_reason or record.get("timeout_reason") else "worker_error"),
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
        "artifacts_dir": str(trial_dir),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", choices=KERNELS, default="BitCount")
    parser.add_argument("--benchmark-root", type=Path, default=AUTHOR_BENCHMARKS)
    parser.add_argument("--variant", action="append", help="repeat for matched solver variants")
    parser.add_argument("--variants", nargs="+", help="matched solver variants")
    parser.add_argument("--factorial", action="store_true", help="run the 2^3 A/B/C ablation")
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--seed", type=int, default=20261216)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--ra-timeout", type=float, default=5)
    parser.add_argument("--max-ii", type=int, default=30)
    parser.add_argument("--register-count", type=int, choices=(4, 10), default=4)
    parser.add_argument("--output-prefix", type=Path, default=Path("bt_wp06_benchmark"))
    parser.add_argument("--smoke", action="store_true", help="run one tiny local end-to-end trial")
    parser.add_argument("--generalized", action="store_true", help="run the bounded WP06 cohort")
    args = parser.parse_args(argv)
    if args.repetitions < 1:
        parser.error("--repetitions must be positive")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.generalized:
        cases = generalized_cases(args.benchmark_root)
        factorial_cases = {"BitCount", "SHA2", "pure_star_high_fanout_24",
                           "high_fanout_scc", "register_pressure", "topology_mesh"}
        rows = []
        trials = []
        for payload in cases:
            case = payload["case_id"]
            variants = list(args.variants or args.variant or GENERALIZED_VARIANTS)
            if not (args.variants or args.variant) and case in factorial_cases:
                variants.extend(FACTORIAL_VARIANTS)
            trials.extend((payload, case, variant, repetition)
                          for repetition in range(1, args.repetitions + 1)
                          for variant in variants)
        random.Random(args.seed).shuffle(trials)
        for payload, case, variant, repetition in trials:
            rows.append(_run_trial(payload, case, variant, repetition, args,
                                   args.output_prefix.parent))
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
        artifact = {
            "schema_version": 1, "pinned_sha": sha, "branch": "bt6/wp05-07",
            "python": sys.executable, "scope": "bounded matched local evaluation; no cloud VM",
            "configuration": {"per_run_cap_seconds": args.timeout,
                              "max_ii": args.max_ii, "register_count": args.register_count,
                              "seed": args.seed, "repetitions": args.repetitions},
            "cases": [{"case_id": p["case_id"], "nodes": len(p["nodes"]),
                       "edges": len(p["edges"]),
                       "topology": "custom" if "connections" in p else "4x4 torus"}
                      for p in cases],
            "factorial_design": {"factors": ["A2 conflict learning", "B lower bound/direct construction",
                                               "B2 domain propagation", "C2 certified lower bound"],
                                 "variants": list(FACTORIAL_VARIANTS),
                                 "cases": sorted(factorial_cases)},
            "trials": rows,
            "summary": {"trial_count": len(rows),
                        "independently_validated_witnesses": sum(r["independent_validation"] for r in rows),
                        "invalid_witnesses": sum(bool(r["witness_sha256"] and not r["independent_validation"]) for r in rows),
                        "statuses": {s: sum(r["status"] == s for r in rows)
                                     for s in sorted({r["status"] for r in rows})}},
        }
        output = args.output_prefix.with_suffix(".json")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(artifact, sort_keys=True, indent=2) + "\n")
        print(json.dumps({"trials": len(rows), "artifact": str(output)}, sort_keys=True))
        return 0 if artifact["summary"]["invalid_witnesses"] == 0 else 2
    if args.smoke:
        payload = {"case_id": "smoke-two-node", "nodes": [0, 1], "edges": [[0, 1, 0]],
                   "architecture": {"rows": 4, "cols": 4}}
        case = "smoke-two-node"
    else:
        payload = author_kernel(args.kernel, args.benchmark_root)
        case = args.kernel
    variants = FACTORIAL_VARIANTS if args.factorial else (args.variants or args.variant or ["o6_b"])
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
