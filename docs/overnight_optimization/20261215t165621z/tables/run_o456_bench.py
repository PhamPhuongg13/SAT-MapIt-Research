"""Run each A1/R4 case and variant in a fresh process with a 60-second wall cap."""

import argparse
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import subprocess
import sys
from time import perf_counter
import tracemalloc
from unittest.mock import patch

import pysat

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))

from strict_ra_validator import load_problem_from_dir
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import VARIANTS, iter_compact_c3_clauses
from src.cgra_physical_stage6 import torus_connections

CASES = {"sha11": 12, "long_pres_16": 10, "scale_24": 12}
CAP = 60


def load(case, sha11_dir):
    if case == "sha11":
        problem = load_problem_from_dir(sha11_dir, "sha11")
        return tuple(problem.nodes), tuple(map(tuple, problem.edges)), problem.neighbors
    size = 16 if case == "long_pres_16" else 24
    edges = [(str(i), str(i + 1), 0) for i in range(size - 1)]
    if size == 16:
        edges.extend([("0", "5", 0), ("1", "6", 0), ("2", "7", 0), ("5", "0", 1), ("10", "6", 1)])
    else:
        rng = random.Random(123)
        for _ in range(24):
            u = rng.randrange(0, 22)
            v = rng.randrange(u + 2, min(24, u + 5))
            edge = (str(u), str(v), 0)
            if edge not in edges:
                edges.append(edge)
        edges.extend([("2", "0", 1), ("8", "5", 1)])
    return tuple(map(str, range(size))), tuple(edges), torus_connections(4, 4)


def run(case, variant, sha11_dir):
    problem = load(case, sha11_dir)
    attempts = []
    solve_s = 0.0
    generator = (v3.iter_factorized_c3_clauses if variant == "O0"
                 else partial(iter_compact_c3_clauses, variant=variant))
    solver_type = v3.Solver

    def measured_c3(placements, info, edges, links, ii, next_var, *, mode, stats):
        active = attempts[-1]
        active.update(ii=ii, primary_vars=len(info))
        yield from generator(placements, info, edges, links, ii, next_var, mode=mode, stats=stats)
        active["aux_vars"] = stats["next_var"] - max(info, default=0) - 1

    class MeasuredSolver(solver_type):
        def __init__(self, *args, **kwargs):
            self.started = perf_counter()
            self.metrics = {"clauses": 0, "literals": 0}
            attempts.append(self.metrics)
            super().__init__(*args, **kwargs)

        def add_clause(self, clause, *args, **kwargs):
            if "encode_s" not in self.metrics:
                self.metrics["clauses"] += 1
                self.metrics["literals"] += len(clause)
            return super().add_clause(clause, *args, **kwargs)

        def solve(self, *args, **kwargs):
            if "encode_s" not in self.metrics:
                self.metrics["encode_s"] = perf_counter() - self.started
                report("RUNNING")
            started = perf_counter()
            try:
                return super().solve(*args, **kwargs)
            finally:
                nonlocal solve_s
                solve_s += perf_counter() - started

    def report(status, minimum_ii=None):
        totals = {key: sum(row[key] for row in attempts if "encode_s" in row)
                  for key in ("clauses", "literals", "primary_vars", "aux_vars", "encode_s")}
        print(json.dumps(dict(
            totals, case=case, variant=variant, status=status, minimum_ii=minimum_ii,
            solve_s=solve_s, total_s=perf_counter() - start,
            python_peak_mib=tracemalloc.get_traced_memory()[1] / 2**20, attempts=attempts,
        )), flush=True)

    tracemalloc.start()
    start = perf_counter()
    with patch.object(v3, "Solver", MeasuredSolver):
        result = v3.solve_v3_adaptive_min_ii(
            *problem, 4, max_ii=CASES[case], policy_override="always_eager",
            eager_c3_generator=measured_c3,
        )
    report(result["status"], result["minimum_ii"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        run(*args.worker, args.sha11_dir)
        return

    output = Path(__file__).with_name("o456_compact_bench.json")
    results = []
    data = {
        "baseline_sha": "38722f39a20dd74bafa2b83a0bf6fc10f7164c17",
        "model": "M_abstract A1", "registers": 4, "solver": "g3",
        "cap_s": CAP, "max_ii": CASES, "platform": platform.platform(),
        "python": platform.python_version(), "pysat": pysat.__version__,
        "sha11_input_sha256": {
            path.name: sha256(path.read_bytes()).hexdigest()
            for path in sorted(args.sha11_dir.glob("sha11_*"))
            if not path.suffix
        },
        "results": results,
    }
    for case in CASES:
        for variant in ("O0", *VARIANTS):
            command = [sys.executable, __file__, str(args.sha11_dir), "--worker", case, variant]
            try:
                process = subprocess.run(command, capture_output=True, timeout=CAP, check=True)
                row = json.loads(process.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired as exc:
                lines = (exc.stdout or b"").splitlines()
                partial_row = json.loads(lines[-1]) if lines else None
                row = dict.fromkeys(("clauses", "literals", "primary_vars", "aux_vars",
                                     "encode_s", "solve_s", "minimum_ii", "python_peak_mib"))
                row.update(case=case, variant=variant, status="WALL_TIMEOUT", total_s=CAP,
                           last_completed_encoding=partial_row)
            results.append(row)
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], row["minimum_ii"], flush=True)


if __name__ == "__main__":
    main()
