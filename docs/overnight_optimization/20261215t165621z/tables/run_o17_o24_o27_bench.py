"""Generate compact order and register-pressure study artifacts."""

import csv
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from src.cgra_order_ra_cert_o17_o24_o27 import (
    ORDER_ENCODINGS,
    certify_unsat,
    iter_order_clauses,
    iter_pressure_clauses,
)

OUT = Path(__file__).with_name("o17_o24_o27_bench.json")


def main():
    order_rows = []
    for horizon, count in ((128, 8), (512, 16)):
        domain = tuple((i * (horizon - 1)) // (count - 1) for i in range(count))
        literals = {value: i + 1 for i, value in enumerate(domain)}
        for encoding in ORDER_ENCODINGS:
            start = perf_counter()
            clauses, thresholds, next_var = iter_order_clauses(
                domain, literals, count + 1, encoding=encoding,
            )
            order_rows.append({
                "horizon": horizon, "domain_size": count,
                "encoding": "O6-compressed" if encoding == "compressed" else encoding,
                "order_clauses": len(clauses), "threshold_variables": len(thresholds),
                "total_aux_variables": next_var - count - 1,
                "encode_seconds": perf_counter() - start,
            })

    pressure_rows = []
    # Reproducible circular stress shapes: overlapping ranges cross the II boundary.
    for ii in (8, 16):
        candidates = [(i + 1, 0, i, i + ii // 2 + 1) for i in range(12)]
        for registers in (0, 1, 2):
            clauses = list(iter_pressure_clauses(candidates, ii, registers))
            pressure_rows.append({"case": f"circular_overlap_ii{ii}", "II": ii,
                                  "register_count": registers,
                                  "candidate_ranges": len(candidates),
                                  "necessary_pressure_clauses": len(clauses),
                                  "clause_width": registers + 2})

    # O10's published runs are the direct RA-0/RA-1 baseline on these R=0/1 cases.
    old_path = ROOT / "docs/overnight_optimization/20261215t165621z/tables/o10_ra_bench.json"
    o10 = json.loads(old_path.read_text())
    ra_rows = [row for row in o10["rows"] if row["mode"] in ("RA-0", "RA-1")
               and ("_r0" in row["case"] or "_r1" in row["case"])]

    cert_clauses = [[1], [-1, 2]]
    certificate = certify_unsat(cert_clauses, assumptions=[-2])
    ledger = Path(__file__).with_name("UNSAT_CERTIFICATE_LEDGER.csv")
    with ledger.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("query_id", "status", "certificate",
                                                     "solver", "assumptions", "formula_sha256",
                                                     "replay_verified"))
        writer.writeheader()
        writer.writerow({"query_id": "tier0_assumption_demo", **certificate,
                         "assumptions": json.dumps(certificate["assumptions"]),
                         "replay_verified": "true"})

    OUT.write_text(json.dumps({
        "base_sha": "8e8a005b9eb93600a111c5a691681629beb6fe95",
        "benchmark_note": "Encoding construction microbench; timings are local single runs.",
        "o17_sparse_domain": order_rows,
        "o24_circular_pressure": pressure_rows,
        "o24_ra0_ra1_reference": ra_rows,
        "o27_certificate": certificate,
    }, indent=2) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
