"""Run O6 RA-cut comparisons on the checked-in genuine RA-stress cohort."""

import csv
import json
import platform
import sys
from time import perf_counter
from pathlib import Path

import pysat

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from src.cgra_o6_ra import solve_o6_ra_min_ii
from tests.minimum_ii.test_marathon_o6_ra import CONNECTIONS, STRESS

OUT = Path(__file__).with_name("wp05_07_ra_bench.json")
CSV = Path(__file__).with_name("INTEGRATED_RA_RESULTS.csv")


def main():
    rows = []
    for name, size, edges, registers, expected_ii in STRESS:
        configurations = [(mode, "O6", False, False) for mode in ("RA-0", "RA-1", "RA-2")]
        if registers == 0:
            configurations.append(("RA-2", "O6+static-R0", True, False))
        if registers in (0, 1, 2):
            configurations.append(("RA-2", "O6+O24", False, True))
        for mode, variant, static_r0, pressure in configurations:
            started = perf_counter()
            result = solve_o6_ra_min_ii(
                range(size), edges, CONNECTIONS, registers, ra_mode=mode,
                max_ii=expected_ii, static_r0=static_r0, pressure=pressure,
                ra_timeout_seconds=1,
            )
            trace = result["runtime_feature_trace"]
            failures = trace["ra_calls"] - int(result["minimum_ii"] is not None)
            rows.append({
                "case": name,
                "register_count": registers,
                "variant": variant,
                "ra_mode": mode,
                "status": result["status"],
                "minimum_ii": result["minimum_ii"],
                "expected_ii": expected_ii,
                "ra_calls": trace["ra_calls"],
                "proven_ra_failures": failures,
                "cut_count": result["ra_cut_stats"]["cut_count"],
                "cut_proof_seconds": result["ra_cut_stats"]["cut_proof_seconds"],
                "static_r0_clauses": result.get("static_r0_clauses", 0),
                "o24_pressure_clauses": result.get("o24_pressure_clauses", 0),
                "total_seconds": perf_counter() - started,
            })
            if variant == "O6" and failures == 0:
                raise AssertionError(f"{name} did not produce a genuine RA failure")
            if result["minimum_ii"] != expected_ii:
                raise AssertionError(f"{name}/{variant}/{mode}: {result}")

    payload = {
        "base_sha": "90045c9b5270158c9afa891e82bba0974b3e9d61",
        "solver": "g3",
        "python": platform.python_version(),
        "pysat": pysat.__version__,
        "platform": platform.platform(),
        "cohort_source": "tests/minimum_ii/test_marathon_o6_ra.py::STRESS",
        "cut_proof_seconds_definition": "wall time inside RA-0/G05/certified-core cut extraction; RA-2 includes repeated induced-graph coloring proofs",
        "results": rows,
    }
    OUT.write_text(json.dumps(payload, indent=2) + "\n")
    with CSV.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} benchmark rows to {OUT.name} and {CSV.name}")


if __name__ == "__main__":
    main()
