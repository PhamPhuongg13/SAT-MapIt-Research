"""Measure O14 phase encodings against O0/O6 on the overnight A1/R4 cohort."""

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter
import tracemalloc
from unittest.mock import patch

import pysat

from run_o456_bench import CAP, CASES, load
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_phase_o14 import VARIANTS, iter_o14_clauses, solve_o14_min_ii
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream, iter_factorized_c3_clauses
from src.cgra_v3_research import solve_v3_adaptive_min_ii


def run(case, variant, fixture_dir):
    problem = load(case, fixture_dir)
    attempts, solve_s = [], 0.0
    original = solve_v3_adaptive_min_ii
    solver_type = __import__("src.cgra_v3_research", fromlist=["Solver"]).Solver

    def report(status, minimum_ii=None):
        keys = ("variables", "clauses", "literals", "encode_s")
        totals = {key: sum(row.get(key, 0) for row in attempts) for key in keys}
        print(json.dumps(dict(totals, case=case, variant=variant, status=status,
                              minimum_ii=minimum_ii, solve_s=solve_s,
                              total_s=perf_counter() - start, attempts=attempts)), flush=True)

    class MeasuredSolver(solver_type):
        def __init__(self, *args, **kwargs):
            self.metrics = {"clauses": 0, "literals": 0}
            attempts.append(self.metrics)
            self.started = perf_counter()
            super().__init__(*args, **kwargs)

        def add_clause(self, clause, *args, **kwargs):
            if "encode_s" not in self.metrics:
                self.metrics["clauses"] += 1
                self.metrics["literals"] += len(clause)
            return super().add_clause(clause, *args, **kwargs)

        def solve(self, *args, **kwargs):
            nonlocal solve_s
            self.metrics.setdefault("encode_s", perf_counter() - self.started)
            variables = self.nof_vars()
            self.metrics["variables"] = variables
            before = perf_counter()
            try:
                return super().solve(*args, **kwargs)
            finally:
                solve_s += perf_counter() - before

    tracemalloc.start()
    start = perf_counter()
    module = __import__("src.cgra_v3_research", fromlist=["Solver"])
    with patch.object(module, "Solver", MeasuredSolver):
        if variant == "O0":
            result = original(*problem, 4, max_ii=CASES[case], policy_override="always_eager")
        elif variant == "O6":
            from src.cgra_compact_o456 import solve_compact_min_ii
            result = solve_compact_min_ii(*problem, 4, max_ii=CASES[case], variant="O6")
        else:
            result = solve_o14_min_ii(*problem, 4, max_ii=CASES[case], variant=variant)
    report(result["status"], result["minimum_ii"])


def measure_scaling(offsets, variant):
    """Measure CNF size and one solve as unfolded horizon grows at fixed II=4."""
    from pysat.solvers import Solver
    from src.cgra_physical_stage6 import torus_connections

    ii = 4
    nodes = tuple(range(6))
    edges = tuple((i, i + 1, 0) for i in range(5))
    links = torus_connections(4, 4)
    placements, info = {node: [] for node in nodes}, {}
    for node in nodes:
        for offset in range(-offsets, offsets + 1):
            for pe in (0, 1):
                for cycle in range(ii):
                    lit = 101 + 17 * len(info)
                    placements[node].append(lit)
                    info[lit] = node, pe, cycle, -offset - 1
    counts = {"clauses": 0, "literals": 0}
    encode_start, solve_s = perf_counter(), 0.0
    with Solver(name="g3") as solver:
        cursor = max(info) + 1
        c1, c2 = {}, {}
        for clause in _iter_c1_stream(placements, cursor, "hybrid", 6, c1):
            solver.add_clause(clause)
            counts["clauses"] += 1; counts["literals"] += len(clause)
        for clause in _iter_c2_stream(placements, info, c1["next_var"], "hybrid", 6, c2):
            solver.add_clause(clause)
            counts["clauses"] += 1; counts["literals"] += len(clause)
        if variant == "O0":
            generator = iter_factorized_c3_clauses
            options = {}
        elif variant == "O6":
            generator = iter_compact_c3_clauses
            options = {"variant": "O6"}
        else:
            generator = iter_o14_clauses
            options = {"variant": variant}
        stats = {}
        for clause in generator(placements, info, edges, links, ii, c2["next_var"], stats=stats, **options):
            solver.add_clause(clause)
            counts["clauses"] += 1; counts["literals"] += len(clause)
        encode_s = perf_counter() - encode_start
        variables = solver.nof_vars()
        before = perf_counter()
        solver.solve()
        solve_s = perf_counter() - before
    return dict(offsets=offsets, horizon=ii * (2 * offsets + 1), variant=variant,
                variables=variables, **counts, encode_s=encode_s, solve_s=solve_s,
                total_s=encode_s + solve_s)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    parser.add_argument("--scaling", nargs=2, type=str)
    args = parser.parse_args()
    if args.scaling:
        offsets, variant = args.scaling
        print(json.dumps(measure_scaling(int(offsets), variant)))
        return
    if args.worker:
        run(*args.worker, args.sha11_dir)
        return
    output = Path(__file__).with_name("o14_phase_bench.json")
    variants = ("O0", "O6", *VARIANTS)
    data = {"baseline_sha": "8e8a005b9eb93600a111c5a691681629beb6fe95",
            "model": "M_abstract A1", "registers": 4, "solver": "g3",
            "cap_s": CAP, "cases": CASES, "variants": variants,
            "platform": platform.platform(), "python": platform.python_version(),
            "pysat": pysat.__version__, "results": [], "large_horizon_scaling": []}
    for case in CASES:
        for variant in variants:
            try:
                proc = subprocess.run([sys.executable, __file__, str(args.sha11_dir),
                                       "--worker", case, variant], capture_output=True,
                                      timeout=CAP, check=True, text=True)
                row = json.loads(proc.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired:
                row = {"case": case, "variant": variant, "status": "WALL_TIMEOUT",
                       "total_s": CAP}
            data["results"].append(row)
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], flush=True)
    for offsets in (1, 2, 4, 8, 16):
        for variant in variants:
            proc = subprocess.run([sys.executable, __file__, str(args.sha11_dir), "--scaling",
                                   str(offsets), variant], capture_output=True, timeout=CAP,
                                  check=True, text=True)
            data["large_horizon_scaling"].append(json.loads(proc.stdout.splitlines()[-1]))
            output.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
