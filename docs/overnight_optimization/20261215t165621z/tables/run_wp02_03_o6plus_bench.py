"""Run O0, O6 and shared-guard O6 variants with a per-case wall cap."""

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
from strict_ra_validator import load_problem_from_dir
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_o6_plus import VARIANTS, iter_o6_plus_clauses
from src.cgra_physical_stage6 import torus_connections

CASES = {"sha11": 12, "long_pres_16": 10, "scale_24": 12}
VARIANTS_ALL = ("O0", "O6", *VARIANTS)
CAP = 60


def load(case, sha11_dir):
    if case == "sha11":
        p = load_problem_from_dir(sha11_dir, "sha11")
        return tuple(p.nodes), tuple(map(tuple, p.edges)), p.neighbors
    size = 16 if case == "long_pres_16" else 24
    edges = [(str(i), str(i + 1), 0) for i in range(size - 1)]
    if size == 16:
        edges.extend([("0", "5", 0), ("1", "6", 0), ("2", "7", 0),
                      ("5", "0", 1), ("10", "6", 1)])
    else:
        import random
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
    attempts, solve_s = [], 0.0
    generator = (v3.iter_factorized_c3_clauses if variant == "O0" else
                 (lambda *a, **kw: iter_compact_c3_clauses(*a, variant="O6", **kw))
                 if variant == "O6" else
                 (lambda *a, **kw: iter_o6_plus_clauses(*a, variant=variant, **kw)))
    original = v3.Solver

    class MeasuredSolver(original):
        def __init__(self, *a, **kw):
            self.started = perf_counter()
            self.metrics = {"clauses": 0, "literals": 0}
            attempts.append(self.metrics)
            super().__init__(*a, **kw)

        def add_clause(self, clause, *a, **kw):
            if "encode_s" not in self.metrics:
                self.metrics["clauses"] += 1
                self.metrics["literals"] += len(clause)
            return super().add_clause(clause, *a, **kw)

        def solve(self, *a, **kw):
            if "encode_s" not in self.metrics:
                self.metrics["encode_s"] = perf_counter() - self.started
            started = perf_counter()
            try:
                return super().solve(*a, **kw)
            finally:
                nonlocal solve_s
                solve_s += perf_counter() - started

    start = perf_counter()
    with __import__("unittest.mock", fromlist=["patch"]).patch.object(v3, "Solver", MeasuredSolver):
        formula_kw = ({"eager_formula_generator": generator} if variant in VARIANTS else
                      {"eager_c3_generator": generator})
        result = v3.solve_v3_adaptive_min_ii(
            *problem, 4, max_ii=CASES[case], policy_override="always_eager", **formula_kw,
        )
    return dict(case=case, variant=variant, status=result["status"],
                minimum_ii=result.get("minimum_ii"), solve_s=solve_s,
                total_s=perf_counter() - start, attempts=attempts,
                clauses=sum(x["clauses"] for x in attempts),
                literals=sum(x["literals"] for x in attempts),
                encode_s=sum(x.get("encode_s", 0) for x in attempts))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(run(*args.worker, args.sha11_dir)))
        return
    output = Path(__file__).with_name("wp02_03_o6plus_bench.json")
    data = {"baseline_sha": "90045c9b5270158c9afa891e82bba0974b3e9d61",
            "model": "M_abstract A1", "registers": 4, "solver": "g3",
            "cap_s": CAP, "max_ii": CASES, "platform": platform.platform(),
            "python": platform.python_version(), "pysat": pysat.__version__,
            "sha11_input_dir": str(args.sha11_dir),
            "sha11_input_sha256": {p.name: sha256(p.read_bytes()).hexdigest()
                                   for p in sorted(args.sha11_dir.glob("sha11_*")) if not p.suffix},
            "results": []}
    for case in CASES:
        for variant in VARIANTS_ALL:
            cmd = [sys.executable, __file__, str(args.sha11_dir), "--worker", case, variant]
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=CAP, check=True)
                row = json.loads(p.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired as e:
                lines = (e.stdout or b"").decode(errors="replace").splitlines()
                row = dict(case=case, variant=variant, status="WALL_TIMEOUT", minimum_ii=None,
                           total_s=CAP, partial=lines[-1] if lines else None)
            data["results"].append(row)
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], row.get("minimum_ii"), flush=True)


if __name__ == "__main__":
    main()
