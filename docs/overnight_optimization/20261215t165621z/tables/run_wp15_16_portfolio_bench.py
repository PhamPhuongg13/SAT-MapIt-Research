"""Fresh-process WP15/16 comparisons; each solver/case has a 60 s cap."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_o456_bench import load
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_diff_oracle_o28_o29 import challenge_set
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii
from src.cgra_portfolio_marathon import solve_portfolio_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.fixed_ii_reference import validate_mapping

CAP = 60
CHALLENGE_CAP = 12
VARIANTS = (
    "O0", "O6", "O19", "O6-Prog g3 conflict_budget",
    "O6-Prog cd195 conflict_budget", "O6-Prog g3 producer",
    "WP15-16 portfolio",
)


def problem(case, sha11_dir):
    if case.startswith("challenge:"):
        item = next(row for row in challenge_set() if row["id"] == case.split(":", 1)[1])
        links = {int(pe): set(map(int, neighbors)) for pe, neighbors in item["connections"].items()}
        return tuple(item["nodes"]), tuple(map(tuple, item["edges"])), links
    if case == "high_fanout":
        nodes = tuple(map(str, range(12)))
        edges = tuple(("0", str(i), 0) for i in range(1, 12))
        return nodes, edges, torus_connections(4, 4)
    return load(case, sha11_dir)


def run(case, variant, sha11_dir):
    nodes, edges, links = problem(case, sha11_dir)
    kwargs = dict(min_ii=1, max_ii=16)
    if variant == "O0":
        solve = lambda: v3.solve_v3_adaptive_min_ii(
            nodes, edges, links, 4, policy_override="always_eager", **kwargs
        )
    elif variant == "O6":
        solve = lambda: solve_compact_min_ii(nodes, edges, links, 4, variant="O6", **kwargs)
    elif variant == "O19":
        solve = lambda: solve_exact_temporal_min_ii(
            nodes, edges, links, 4, ra_timeout_seconds=25, **kwargs
        )
    elif variant.startswith("O6-Prog"):
        solver_name = "cd195" if "cd195" in variant else "g3"
        policy = "producer" if "producer" in variant else "conflict_budget"
        solve = lambda: solve_o6_progressive_min_ii(
            nodes, edges, links, 4, solver_name=solver_name, policy=policy, **kwargs
        )
    else:
        solve = lambda: solve_portfolio_min_ii(nodes, edges, links, 4, **kwargs)
    started = perf_counter()
    try:
        result = solve()
    except ValueError as error:
        return dict(case=case, variant=variant, status="INVALID_INPUT", minimum_ii=None,
                    validator_ok=False, total_s=perf_counter() - started, error=str(error))
    ok = False
    if result.get("mapping") is not None and result.get("minimum_ii") is not None:
        ok = validate_mapping(nodes, edges, links, result["minimum_ii"], result["mapping"])[0]
        alloc = result.get("register_allocation") or {}
        ok = ok and alloc.get("status") == "PROVEN_FEASIBLE" and alloc.get("proven_feasible") is True
    return dict(case=case, variant=variant, status=result["status"],
                minimum_ii=result.get("minimum_ii"), validator_ok=bool(ok),
                total_s=perf_counter() - started,
                portfolio_trace=result.get("portfolio_trace"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(run(*args.worker, args.sha11_dir)))
        return
    cases = ("sha11", "long_pres_16", "high_fanout", "scale_24",
             *(f"challenge:{row['id']}" for row in challenge_set()))
    output = Path(__file__).with_name("wp15_16_portfolio_bench.json")
    data = dict(pinned_sha="165e9ebfb4fa68ddd67f140829e30af724b9dfe1",
                architecture="A1 4x4 torus; R=4 for all jobs", cap_s=CAP,
                challenge_cap_s=CHALLENGE_CAP, cases=cases, variants=VARIANTS, results=[])
    if output.exists():
        data["results"] = json.loads(output.read_text()).get("results", [])
    done = {(row["case"], row["variant"]) for row in data["results"]}
    for case in cases:
        for variant in VARIANTS:
            if (case, variant) in done:
                continue
            command = [sys.executable, __file__, str(args.sha11_dir), "--worker", case, variant]
            cap = CHALLENGE_CAP if case.startswith("challenge:") else CAP
            try:
                proc = subprocess.run(command, capture_output=True, text=True, timeout=cap, check=True)
                row = json.loads(proc.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired:
                row = dict(case=case, variant=variant, status="WALL_TIMEOUT", minimum_ii=None,
                           validator_ok=False, total_s=cap)
            except subprocess.CalledProcessError as error:
                row = dict(case=case, variant=variant, status="ENVIRONMENT_ERROR",
                           minimum_ii=None, validator_ok=False, total_s=None,
                           error=error.stderr[-1000:])
            data["results"].append(row)
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], row["minimum_ii"], flush=True)


if __name__ == "__main__":
    main()
