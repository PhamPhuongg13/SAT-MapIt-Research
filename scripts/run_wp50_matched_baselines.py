#!/usr/bin/env python3
"""Run WP50's bounded matched M_abstract pilot and the original SAT-MapIt reference."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ORIGINAL = Path("/private/tmp/stage6-sat-mapit-original")
KERNELS = ("BitCount", "GSM", "ReverseBits", "SHA1", "SHA2", "StringSearch")
VARIANTS = ("o6", "o6_sb_twin", "dir_g_lite_v2", "dir_g_lite_v2_nostab")
BENCH_FILES = {
    "BitCount": "bit_count1", "GSM": "gsm1", "ReverseBits": "ReverseBits1",
    "SHA1": "sha_transform1", "SHA2": "sha11", "StringSearch": "stringsearch1",
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_kernel(name, benchmark_root):
    directory = benchmark_root / name
    prefix = BENCH_FILES[name]
    node_path, edge_path = directory / f"{prefix}_nodes", directory / f"{prefix}_edges"
    nodes = [int(line.split()[0]) for line in node_path.read_text().splitlines() if line.split()]
    edges, seen = [], set()
    for line in edge_path.read_text().splitlines():
        fields = line.split()
        if len(fields) >= 3:
            edge = (int(fields[0]), int(fields[1]), int(fields[2]))
            if edge not in seen:
                edges.append(list(edge))
                seen.add(edge)
    if not nodes or any(u not in nodes or v not in nodes for u, v, _ in edges):
        raise ValueError(f"invalid author DFG for {name}: {node_path}")
    payload = {"case_id": name, "nodes": nodes, "edges": edges,
               "architecture": {"rows": 4, "cols": 4}}
    payload["source_files"] = {
        "nodes": {"path": str(node_path), "sha256": sha256(node_path)},
        "edges": {"path": str(edge_path), "sha256": sha256(edge_path)},
    }
    return payload


def run_repo(payload, variant, args, trial_dir):
    trial_dir.mkdir(parents=True, exist_ok=True)
    inp, out = trial_dir / "input.json", trial_dir / "output"
    inp.write_text(json.dumps(payload, sort_keys=True) + "\n")
    cmd = [sys.executable, "-m", "src.cgra_a1_official_runner", "--input-json", str(inp),
           "--variant", variant, "--model", "A1", "--register-count", str(args.registers),
           "--max-ii", str(args.max_ii), "--wall-timeout", str(args.timeout),
           "--ra-timeout", str(args.ra_timeout), "--seed", str(args.seed),
           "--output-dir", str(out)]
    start = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           timeout=args.timeout + 5)
        elapsed, rc, stdout, stderr = time.monotonic() - start, p.returncode, p.stdout, p.stderr
        timeout_reason = None
    except subprocess.TimeoutExpired as e:
        elapsed, rc, stdout, stderr, timeout_reason = time.monotonic() - start, None, e.stdout or "", e.stderr or "", "outer_wall_timeout"
    record_path = out / "trial_record.json"
    record = json.loads(record_path.read_text()) if record_path.exists() else {}
    return {
        "system": variant, "comparability": "COMPARABLE_M_ABSTRACT_A1",
        "status": record.get("search_status") or record.get("status") or
                 ("TIMEOUT" if timeout_reason else "WORKER_ERROR"),
        "minimum_ii": record.get("solver_reported_minimum_ii", record.get("minimum_ii")),
        "verified_feasible_ii": record.get("verified_feasible_ii"),
        "independently_certified_minimum_ii": record.get("independently_certified_minimum_ii"),
        "independent_validation": record.get("independent_validation"),
        "witness_sha256": record.get("witness_sha256"),
        "inner_time_seconds": record.get("inner_time_seconds"),
        "outer_wall_seconds": round(elapsed, 6), "exit_code": rc,
        "timeout_reason": timeout_reason or record.get("timeout_reason"),
        "failure_reason": record.get("full_timeout_failure_reason"),
        "input_sha256": sha256(inp), "source_files": payload.get("source_files"),
        "command": cmd, "stdout_tail": stdout[-2000:], "stderr_tail": stderr[-2000:],
        "artifacts_dir": str(trial_dir),
    }


def run_original(name, original_root, args, trial_dir):
    """Run upstream's published entry flow in an isolated subprocess; never patches its checkout."""
    prefix = BENCH_FILES[name]
    bdir = original_root / "benchmarks" / name
    script = r'''import json, sys
from parser import Parser
from mapper import Mapper
bdir, prefix, name = sys.argv[1:4]
p = Parser()
for method, suffix in (("parseNodeFile", "_nodes"), ("parseEdgeFile", "_edges"),
                       ("parseLiveInNodeFile", "_liveinnodes"), ("parseLiveOutNodeFile", "_liveoutnodes"),
                       ("parseLiveInEdgeFile", "_livein_edges"), ("parseLiveOutEdgeFile", "_liveout_edges"),
                       ("parseConstantsFile", "_constants")):
    getattr(p, method)(bdir + "/" + prefix + suffix)
dfg = p.getDFG()
m = Mapper(4, 4, 10, dfg, name)
m.findMapping()
ii = m.II
kernel = m.getKernel()
from main import generateInstructions
instructions = generateInstructions(kernel, dfg)
m.generateMapping(instructions)
m.printAssembly()
print("__WP50_RESULT__" + json.dumps({"minimum_ii": ii, "kernel_cycles": len(kernel), "mapped_pes": sum(len(x) for x in kernel.values()), "physical_mapping_and_assembly_generated": True}))
'''
    cmd = [sys.executable, "-c", script, str(bdir), prefix, name]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(original_root / "Mapper") + os.pathsep + env.get("PYTHONPATH", "")
    start = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=original_root / "Mapper", env=env, capture_output=True,
                           text=True, timeout=args.original_timeout)
        elapsed, rc, stdout, stderr = time.monotonic() - start, p.returncode, p.stdout, p.stderr
        timeout_reason = None
    except subprocess.TimeoutExpired as e:
        elapsed, rc, stdout, stderr, timeout_reason = time.monotonic() - start, None, e.stdout or "", e.stderr or "", "outer_wall_timeout"
    if isinstance(stdout, bytes): stdout = stdout.decode(errors="replace")
    if isinstance(stderr, bytes): stderr = stderr.decode(errors="replace")
    marker = next((line[len("__WP50_RESULT__"):]
                   for line in reversed(stdout.splitlines()) if line.startswith("__WP50_RESULT__")), None)
    result = json.loads(marker) if marker else {}
    return {
        "system": "SAT-MapIt Original", "comparability": "NOT_COMPARABLE_PHYSICAL_ISA_PC_INSTRUCTIONS",
        "status": "PHYSICAL_FLOW_COMPLETED" if result else ("TIMEOUT" if timeout_reason else "ERROR_OR_NO_RESULT"),
        "minimum_ii": result.get("minimum_ii"), "physical_result": result or None,
        "independent_validation": None, "outer_wall_seconds": round(elapsed, 6),
        "exit_code": rc, "timeout_reason": timeout_reason,
        "failure_reason": stderr[-2000:] if rc not in (0, None) else None,
        "command": cmd, "stdout_tail": stdout[-2000:], "stderr_tail": stderr[-2000:],
        "artifacts_dir": str(trial_dir),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-root", type=Path, default=DEFAULT_ORIGINAL)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/wp48_scientific_campaign/20261217t1415z/results_wp50_matched_pilot.json")
    parser.add_argument("--work-dir", type=Path, default=Path("/tmp/wp50_matched_trials"))
    parser.add_argument("--timeout", type=float, default=12)
    parser.add_argument("--original-timeout", type=float, default=12)
    parser.add_argument("--ra-timeout", type=float, default=2)
    parser.add_argument("--max-ii", type=int, default=12)
    parser.add_argument("--registers", type=int, default=10)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()
    if args.timeout <= 0 or args.original_timeout <= 0 or args.ra_timeout <= 0:
        parser.error("timeouts must be positive")
    source_root = args.original_root / "benchmarks"
    trials = []
    for name in (*KERNELS, "sha11"):
        actual_name, dname, prefix = ("SHA2", "SHA2", "sha11") if name == "sha11" else (name, name, BENCH_FILES[name])
        payload = load_kernel(dname, source_root)
        if name == "sha11": payload["case_id"] = name
        trials.extend({"case_id": name, "result": run_repo(payload, variant, args,
                      args.work_dir / name / variant)} for variant in VARIANTS)
        node_file = source_root / dname / f"{prefix}_nodes"
        edge_file = source_root / dname / f"{prefix}_edges"
        trials.append({"case_id": name, "result": run_original(name if name != "sha11" else "SHA2",
                      args.original_root, args, args.work_dir / name / "sat_mapit_original")})
        trials[-1]["source_files"] = payload["source_files"]
    artifact = {
        "schema_version": 1, "work_package": "WP50",
        "pinned_base_commit": "6bf3ffa1e502de16b8f096087a986f30c27d8710",
        "git_head_at_run": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                             capture_output=True, text=True, check=True).stdout.strip(),
        "branch": "mr/wp50-baselines", "created_utc": "2026-12-17",
        "scope": "matched local 4x4 torus author-kernel pilot; no VM",
        "machine": {"platform": sys.platform, "python": sys.version.split()[0], "cpu": os.uname().machine},
        "dependencies": {name: importlib.metadata.version(name) for name in ("python-sat", "z3-solver")},
        "benchmark_provenance": "SAT-MapIt Original checkout at " + str(args.original_root),
        "configuration": {"repo_model": "M_abstract (runner label A1)", "registers_per_pe": args.registers,
                          "rows": 4, "cols": 4, "topology": "4x4 torus",
                          "max_ii": args.max_ii, "per_trial_timeout_s": args.timeout,
                          "original_outer_timeout_s": args.original_timeout,
                          "register_allocation_timeout_s": args.ra_timeout, "seed": args.seed,
                          "repetitions": 1},
        "systems": {"repo_variants": list(VARIANTS), "upstream_original": {
            "path": str(args.original_root), "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=args.original_root,
              capture_output=True, text=True, check=True).stdout.strip(),
            "model_boundary": "NOT_COMPARABLE: source DFG includes opcode/predicate/constants/live-in/out; mapper emits physical ISA instructions and PC/prologue/epilogue plus physical register assignment; no M_abstract conformance adapter exists.",
            "src_cgra_original_py_equivalence": "NOT_EQUIVALENT: this file is a small edge-only CNF illustration using PySAT/Glucose3, with no source DFG parser, ISA, PC, physical RA, or full original code-generation pipeline."}},
        "evidence_separation": {"independently_reproduced_trials": trials,
                                "paper_reported_numbers": [],
                                "note": "This pilot contains independently executed outcomes only. Literature-reported measurements belong in the VI report and are not mixed into these trials."},
        "summary": {"trial_count": len(trials),
                    "comparable_trials": sum(t["result"]["comparability"] == "COMPARABLE_M_ABSTRACT_A1" for t in trials),
                    "not_comparable_trials": sum(t["result"]["comparability"] != "COMPARABLE_M_ABSTRACT_A1" for t in trials)},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), **artifact["summary"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
