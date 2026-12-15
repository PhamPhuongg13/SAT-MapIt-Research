"""Benchmark O15/O16 against O0 and O6; each row runs in a fresh process."""
import argparse
from hashlib import sha256
import platform
from functools import partial
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))
from run_o456_bench import CAP, load
import pysat
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_nextwrite_producer_o15_o16 import VARIANTS, iter_o15_o16_c3_clauses
from src.cgra_physical_stage6 import torus_connections


def problem(case, sha11_dir):
    if case != "high_fanout":
        return load(case, sha11_dir)
    n = 12
    edges = [("0", str(i), 0) for i in range(1, n)]
    return tuple(map(str, range(n))), tuple(edges), torus_connections(4, 4)


def run(case, variant, sha11_dir):
    nodes, edges, links = problem(case, sha11_dir)
    if variant == "O0":
        gen = v3.iter_factorized_c3_clauses
    elif variant == "O6":
        gen = partial(iter_compact_c3_clauses, variant="O6")
    else:
        gen = partial(iter_o15_o16_c3_clauses, variant=variant)
    started = __import__("time").perf_counter()
    result = v3.solve_v3_adaptive_min_ii(
        nodes, edges, links, 4, max_ii=12, policy_override="always_eager",
        eager_c3_generator=gen,
    )
    print(json.dumps(dict(case=case, variant=variant, status=result["status"],
                          minimum_ii=result["minimum_ii"], total_s=__import__("time").perf_counter()-started)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        return run(*args.worker, args.sha11_dir)
    cases = ("sha11", "long_pres_16", "scale_24", "high_fanout")
    variants = ("O0", "O6", *VARIANTS)
    out = Path(__file__).with_name("o15_o16_bench.json")
    data = json.loads(out.read_text()) if out.exists() else {
            "baseline_sha": "8e8a005b9eb93600a111c5a691681629beb6fe95",
            "model": "M_abstract A1", "registers": 4, "solver": "g3",
            "cap_s": CAP, "cases": cases, "variants": variants,
            "sha11_input_dir": str(args.sha11_dir), "results": []}
    data.update(platform=platform.platform(), python=platform.python_version(),
                pysat=pysat.__version__, sha11_input_sha256={
                    p.name: sha256(p.read_bytes()).hexdigest()
                    for p in sorted(args.sha11_dir.glob("sha11_*")) if not p.suffix
                })
    results = data["results"]
    done = {(row["case"], row["variant"]) for row in results
            if row.get("status") not in ("WALL_TIMEOUT", "ENVIRONMENT_ERROR")}
    for case in cases:
        for variant in variants:
            if (case, variant) in done:
                continue
            cmd = [sys.executable, __file__, str(args.sha11_dir), "--worker", case, variant]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=CAP, check=True)
                row = json.loads(proc.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired:
                row = dict(case=case, variant=variant, status="WALL_TIMEOUT", total_s=CAP)
            except subprocess.CalledProcessError as exc:
                row = dict(case=case, variant=variant, status="ENVIRONMENT_ERROR",
                           error=exc.stderr[-1000:])
            results.append(row)
            out.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], flush=True)


if __name__ == "__main__":
    main()
