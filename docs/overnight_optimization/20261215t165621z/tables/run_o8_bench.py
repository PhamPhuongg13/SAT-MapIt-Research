"""Benchmark O8 on O6 against O0 and O6, with one fresh process per row."""

import argparse
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

import pysat

from run_o456_bench import CAP, CASES, load
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import iter_compact_c3_clauses

from src.cgra_hall_filter_o8 import filter_hall_placements
from tests.minimum_ii.test_overnight_o8 import bottleneck

LOCAL = ("hall_deficient", "hall_tight_unsat")


def run(case, variant, sha11_dir):
    totals = dict(clauses=0, literals=0, encoded_iis=0, primary_vars=0,
                  hall_s=0.0, hall_removed_literals=0)
    generator = (v3.iter_factorized_c3_clauses if variant == "O0"
                 else partial(iter_compact_c3_clauses, variant="O6"))

    def measured_c3(placements, info, *args, **kwargs):
        totals["encoded_iis"] += 1
        totals["primary_vars"] += len(info)
        yield from generator(placements, info, *args, **kwargs)

    def measured_filter(placements, info):
        start = perf_counter()
        kept = filter_hall_placements(placements, info)
        totals["hall_s"] += perf_counter() - start
        if kept is not None:
            totals["hall_removed_literals"] += len(info) - len(kept)
        return kept

    class CountingSolver(v3.Solver):
        def add_clause(self, clause, *args, **kwargs):
            totals["clauses"] += 1
            totals["literals"] += len(clause)
            return super().add_clause(clause, *args, **kwargs)

    start = perf_counter()
    if case in LOCAL:
        placements, info, edges, links = bottleneck(case)
        info, _ = v3.prune_placements(placements, info, edges, links, 1, "combined")
        placements = v3.build_L(info, placements)
        if variant == "O8":
            kept = measured_filter(placements, info)
        else:
            hall_start = perf_counter()
            hall = v3.hall_matching_resource_check(placements, info, placements)
            totals["hall_s"] = perf_counter() - hall_start
            kept = info if hall["feasible"] else None
        unsat_at = "hall"
        if kept is not None:
            placements = v3.build_L(kept, placements)
            stats = {}
            with CountingSolver(name="g3") as solver:
                streams = (
                    lambda n: v3._iter_c1_stream(placements, n, "hybrid", 6, stats),
                    lambda n: v3._iter_c2_stream(placements, kept, n, "hybrid", 6, stats),
                    lambda n: measured_c3(placements, kept, edges, links, 1, n,
                                          mode="adaptive", stats=stats),
                )
                next_var = max(kept) + 1
                for stream in streams:
                    for clause in stream(next_var):
                        solver.add_clause(clause)
                    next_var = stats["next_var"]
                assert solver.solve() is False
            unsat_at = "sat"
        result = dict(status="UNSAT", minimum_ii=None, unsat_at=unsat_at)
    else:
        problem = load(case, sha11_dir)
        hall_check = v3.hall_matching_resource_check

        def measured_check(*args):
            hall_start = perf_counter()
            hall = hall_check(*args)
            totals["hall_s"] += perf_counter() - hall_start
            return hall

        baseline_check = measured_check if variant != "O8" else hall_check
        with patch.object(v3, "Solver", CountingSolver), patch.object(
            v3, "hall_matching_resource_check", baseline_check
        ):
            search = v3.solve_v3_adaptive_min_ii(
                *problem, 4, max_ii=CASES[case], policy_override="always_eager",
                eager_c3_generator=measured_c3,
                hall_filter=measured_filter if variant == "O8" else None,
            )
        result = {key: search[key] for key in ("status", "minimum_ii", "runtime_feature_trace")}
    print(json.dumps(dict(totals, **result, case=case, variant=variant,
                          total_s=perf_counter() - start)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        run(*args.worker, args.sha11_dir)
        return
    output = Path(__file__).with_name("o8_hall_bench.json")
    data = {
        "baseline_sha": "240a007b3b895de0c88496bc9cb834633feca4ff",
        "model": "M_abstract A1", "registers": 4, "solver": "g3",
        "o8_encoder": "O6", "cap_s": CAP, "max_ii": CASES,
        "platform": platform.platform(), "python": platform.python_version(),
        "pysat": pysat.__version__,
        "sha11_input_sha256": {
            path.name: sha256(path.read_bytes()).hexdigest()
            for path in sorted(args.sha11_dir.glob("sha11_*")) if not path.suffix
        },
        "results": [],
    }
    for case in (*LOCAL, *CASES):
        for variant in ("O0", "O6", "O8"):
            cmd = [sys.executable, __file__, str(args.sha11_dir), "--worker", case, variant]
            try:
                worker = subprocess.run(cmd, capture_output=True, timeout=CAP)
                if worker.returncode:
                    raise RuntimeError(worker.stderr.decode())
                row = json.loads(worker.stdout)
            except subprocess.TimeoutExpired:
                row = dict(case=case, variant=variant, status="WALL_TIMEOUT",
                           total_s=CAP, minimum_ii=None)
            data["results"].append(row)
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], row["minimum_ii"], flush=True)


if __name__ == "__main__":
    main()
