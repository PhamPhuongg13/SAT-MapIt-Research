"""Compare both O9 promotion rules against O0, V3 Lazy, and O6."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

import pysat

from run_o456_bench import CAP, CASES, load

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_progressive_cegar_o9 import PROMOTIONS, solve_progressive_min_ii
from src.cgra_v3_research import solve_v3_adaptive_min_ii

JOBS = {case: (case, 1, cap) for case, cap in CASES.items()}
JOBS.update(
    sha11_ii7_unsat=("sha11", 7, 7),
    scale_24_ii8_unsat=("scale_24", 8, 8),
    scale_24_ii7_unsat=("scale_24", 7, 7),
)
SOLVERS = {
    "O0": (solve_v3_adaptive_min_ii, {"policy_override": "always_eager"}),
    "V3 Lazy": (solve_v3_adaptive_min_ii, {"policy_override": "always_lazy"}),
    "O6": (solve_compact_min_ii, {}),
    **{f"O9 {rule}": (solve_progressive_min_ii, {"promotion": rule}) for rule in PROMOTIONS},
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        case, variant = args.worker
        fixture, lo, hi = JOBS[case]
        problem = load(fixture, args.sha11_dir)
        solve, options = SOLVERS[variant]
        start = perf_counter()
        result = solve(*problem, 4, min_ii=lo, max_ii=hi, **options)
        print(json.dumps({
            "status": result["status"], "minimum_ii": result["minimum_ii"],
            "total_s": perf_counter() - start,
            "runtime_feature_trace": result["runtime_feature_trace"],
        }))
        return

    output = Path(__file__).with_name("o9_cegar_bench.json")
    data = {
        "baseline_sha": "240a007b3b895de0c88496bc9cb834633feca4ff",
        "cap_s": CAP, "architecture": "A1 4x4 torus", "model": "M_abstract",
        "registers": 4, "solver": "g3", "jobs": JOBS,
        "platform": platform.platform(), "python": platform.python_version(),
        "pysat": pysat.__version__, "o9_promote_after": 2,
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
                row = {"status": "WALL_TIMEOUT", "minimum_ii": None, "total_s": CAP}
            data["results"].append(dict(row, case=case, variant=variant))
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], row["minimum_ii"], flush=True)


if __name__ == "__main__":
    main()
