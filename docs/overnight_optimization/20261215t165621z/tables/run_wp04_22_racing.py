"""WP04/WP22 A1/R4 variant race; each benchmark runs in its own process."""

import csv
from functools import partial
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "docs/overnight_optimization/20261215t165621z/tables"),
                str(ROOT / "docs/overnight/independent_review/remediation")]
from run_o456_bench import CASES, load
from strict_ra_validator import load_problem_from_dir
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_diff_oracle_o28_o29 import challenge_set
from src.cgra_o6_plus import solve_o6_plus_min_ii
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.cgra_o6_selective import solve_o6_selective_min_ii, SELECTION_PROOF
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.fixed_ii_reference import validate_mapping

VARIANTS = (
    "O0", "O6", "O6-B", "O6-C", "O6-E", "O6-F", "O6-G", "O6-H",
    "O6-Prog conflict_budget", "O6-Prog edge", "O9 threshold",
)
CAP = 15
CHALLENGES = {row["id"]: row for row in challenge_set()
              if row["id"] == "hard_unsat"}


def problem(case, sha11_dir):
    if case == "sha11":
        if not sha11_dir or not (Path(sha11_dir) / "sha11_nodes").is_file():
            raise FileNotFoundError("sha11_nodes/sha11_edges benchmark inputs are unavailable")
        p = load_problem_from_dir(Path(sha11_dir), "sha11")
        return tuple(p.nodes), tuple(map(tuple, p.edges)), p.neighbors, 12
    if case in CHALLENGES:
        row = CHALLENGES[case]
        links = {int(k): set(map(int, values)) for k, values in row["connections"].items()}
        return tuple(row["nodes"]), tuple(map(tuple, row["edges"])), links, row["max_ii"]
    if case == "high_fanout":
        nodes = tuple(str(i) for i in range(10))
        edges = tuple([("0", str(i), 0) for i in range(1, 9)] + [("8", "9", 0), ("9", "0", 1)])
        return nodes, edges, torus_connections(4, 4), 12
    nodes, edges, links = load(case, sha11_dir)
    return nodes, edges, links, CASES[case]


def execute(case, variant, sha11_dir):
    nodes, edges, links, max_ii = problem(case, sha11_dir)
    args = (nodes, edges, links, 4 if case not in CHALLENGES else CHALLENGES[case]["register_count"])
    started = perf_counter()
    if variant == "O0":
        result = v3.solve_v3_adaptive_min_ii(*args, max_ii=max_ii, policy_override="always_eager")
    elif variant == "O6":
        result = solve_compact_min_ii(*args, max_ii=max_ii, variant="O6")
    elif variant in ("O6-B", "O6-C"):
        result = solve_o6_plus_min_ii(*args, max_ii=max_ii, variant=variant)
    elif variant in ("O6-E", "O6-F", "O6-G", "O6-H"):
        result = solve_o6_selective_min_ii(*args, max_ii=max_ii, variant=variant)
    elif variant == "O6-Prog conflict_budget":
        result = solve_o6_progressive_min_ii(*args, max_ii=max_ii, policy="conflict_budget")
    elif variant == "O6-Prog edge":
        result = solve_o6_progressive_min_ii(*args, max_ii=max_ii, policy="edge")
    else:
        result = solve_progressive_min_ii(*args, max_ii=max_ii, promotion="threshold")
    ii = result.get("minimum_ii")
    valid = None
    if result.get("status") == "PROVEN_FEASIBLE" and ii is not None:
        valid = validate_mapping(nodes, edges, links, ii, result.get("mapping", {}))[0]
        if args[3] is not None:
            ra = result.get("register_allocation") or {}
            valid = valid and ra.get("status") == "PROVEN_FEASIBLE" and ra.get("proven_feasible") is True
    return {"case": case, "variant": variant, "status": result.get("status"),
            "minimum_ii": ii, "validator_ok": valid,
            "total_s": round(perf_counter() - started, 6),
            "selection_status": SELECTION_PROOF.get(variant, "PROVED by existing encoder")}


def worker(case, variant, sha11_dir):
    try:
        row = execute(case, variant, sha11_dir)
    except FileNotFoundError as exc:
        row = {"case": case, "variant": variant, "status": "INPUT_UNAVAILABLE",
               "minimum_ii": None, "validator_ok": None, "total_s": 0,
               "selection_status": str(exc)}
    except Exception as exc:
        row = {"case": case, "variant": variant, "status": "INPUT_REJECTED",
               "minimum_ii": None, "validator_ok": None, "total_s": 0,
               "selection_status": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(row))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
        return
    sha11_dir = sys.argv[1] if len(sys.argv) > 1 else ""
    cases = ("sha11", "long_pres_16", "high_fanout", "scale_24", *CHALLENGES)
    rows = []
    root = Path(__file__).resolve().parents[1]
    tables = root / "tables"
    fields = ("case", "variant", "status", "minimum_ii", "validator_ok", "total_s", "selection_status")
    for case in cases:
        for variant in VARIANTS:
            try:
                proc = subprocess.run(
                    [sys.executable, __file__, "--worker", case, variant, sha11_dir],
                    capture_output=True, text=True, timeout=CAP, check=True,
                )
                row = json.loads(proc.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired:
                row = {"case": case, "variant": variant, "status": "WALL_TIMEOUT",
                       "minimum_ii": None, "validator_ok": None, "total_s": CAP,
                       "selection_status": "No conclusion; wall cap reached"}
            except subprocess.CalledProcessError as exc:
                try:
                    row = json.loads(exc.stdout.splitlines()[-1])
                except (AttributeError, IndexError, json.JSONDecodeError):
                    row = {"case": case, "variant": variant, "status": "WORKER_ERROR",
                           "minimum_ii": None, "validator_ok": None, "total_s": 0,
                           "selection_status": (exc.stderr or "worker exited without a result")[-300:]}
            rows.append(row)
            with (tables / "O6_VARIANT_COMPARISON.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n"); writer.writeheader(); writer.writerows(rows)
            with (tables / "CONFIGURATION_RACING.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n"); writer.writeheader(); writer.writerows(rows)
            print(case, variant, row["status"], row["minimum_ii"], flush=True)
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    main()
