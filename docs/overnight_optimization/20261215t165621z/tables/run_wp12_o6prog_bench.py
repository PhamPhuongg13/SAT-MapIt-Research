"""Compare Always O6 Eager, existing O9, and O6-Prog (WP12) on A1 R=4 benchmarks."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

import pysat

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_o456_bench import CAP, CASES, load

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.fixed_ii_reference import validate_mapping

JOBS = {case: (case, 1, cap) for case, cap in CASES.items()}
JOBS.update(
    scale_24_ii7_unsat=("scale_24", 7, 7),
    scale_24_ii8_unsat=("scale_24", 8, 8),
)

SOLVERS = {
    "O6": (solve_compact_min_ii, {"variant": "O6"}),
    "O9 factorized": (solve_progressive_min_ii, {"promotion": "factorized"}),
    "O9 threshold": (solve_progressive_min_ii, {"promotion": "threshold"}),
    "O6-Prog conflict_budget (O5)": (
        solve_o6_progressive_min_ii,
        {"base_variant": "O5", "policy": "conflict_budget"},
    ),
    "O6-Prog conflict_budget (O4)": (
        solve_o6_progressive_min_ii,
        {"base_variant": "O4", "policy": "conflict_budget"},
    ),
    "O6-Prog edge (O5)": (
        solve_o6_progressive_min_ii,
        {"base_variant": "O5", "policy": "edge"},
    ),
    "O6-Prog producer (O5)": (
        solve_o6_progressive_min_ii,
        {"base_variant": "O5", "policy": "producer"},
    ),
    "O6-Prog producer_pe (O5)": (
        solve_o6_progressive_min_ii,
        {"base_variant": "O5", "policy": "producer_pe"},
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        case, variant = args.worker
        fixture, lo, hi = JOBS[case]
        nodes, edges, links = load(fixture, args.sha11_dir)
        solve, options = SOLVERS[variant]
        start = perf_counter()
        result = solve(nodes, edges, links, 4, min_ii=lo, max_ii=hi, **options)
        total_s = perf_counter() - start
        val_ok = False
        if result["status"] == "PROVEN_FEASIBLE" and result["minimum_ii"] is not None:
            ok, _ = validate_mapping(nodes, edges, links, result["minimum_ii"], result["mapping"])
            alloc = result.get("register_allocation") or {}
            val_ok = bool(ok and alloc.get("status") == "PROVEN_FEASIBLE" and alloc.get("proven_feasible") is True)
        print(json.dumps({
            "status": result["status"],
            "minimum_ii": result["minimum_ii"],
            "validator_ok": val_ok,
            "total_s": total_s,
            "runtime_feature_trace": result["runtime_feature_trace"],
        }))
        return

    output = Path(__file__).with_name("wp12_o6prog_bench.json")
    data = {
        "pinned_sha": "90045c9b5270158c9afa891e82bba0974b3e9d61",
        "cap_s": CAP,
        "architecture": "A1 4x4 torus",
        "model": "M_abstract",
        "registers": 4,
        "solver": "g3",
        "jobs": JOBS,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "pysat": pysat.__version__,
        "sha11_input_sha256": {
            file.name: sha256(file.read_bytes()).hexdigest()
            for file in sorted(args.sha11_dir.glob("sha11_*")) if not file.suffix
        },
        "results": [],
    }
    for case in JOBS:
        for variant in SOLVERS:
            try:
                process = subprocess.run(
                    [sys.executable, __file__, str(args.sha11_dir), "--worker", case, variant],
                    capture_output=True, timeout=CAP, check=True, text=True,
                )
                row = json.loads(process.stdout)
            except subprocess.TimeoutExpired:
                row = {"status": "WALL_TIMEOUT", "minimum_ii": None, "validator_ok": False, "total_s": CAP}
            data["results"].append(dict(row, case=case, variant=variant))
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(f"{case:20s} | {variant:28s} | {row['status']:19s} | II={row['minimum_ii']} | {row['total_s']:.3f}s", flush=True)


if __name__ == "__main__":
    main()
