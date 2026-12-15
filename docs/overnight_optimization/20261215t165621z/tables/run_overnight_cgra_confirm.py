#!/usr/bin/env python3
"""Fair Linux cgroup v2 confirmation comparing O0 (v3_eager), O6 (threshold preservation), and O9 (progressive threshold CEGAR)."""

from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "docs/overnight/supervisor"))
sys.path.insert(0, str(REPO / "docs/stage6/20261214t180608z/scripts"))

from cgra_v3_research import solve_v3_adaptive_min_ii
from cgra_compact_o456 import solve_compact_o456_min_ii
from cgra_progressive_cegar_o9 import solve_o9_progressive_min_ii
from run_v3_r8_cgra_compare import load_sha11_roles, make_long_pres_16, make_scale_24, _validate_with_stage6_validator

OUT = Path(__file__).resolve().parents[1] / "raw" / "overnight_cgra_confirm.json"
if Path("/home/phamvuphuong2008/CGRA-Research/results").exists():
    OUT = Path("/home/phamvuphuong2008/CGRA-Research/results/overnight_cgra_confirm.json")


def _peak_rss_mib() -> float:
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2)


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sha11_nodes, sha11_edges = load_sha11_roles()
    lp_nodes, lp_edges = make_long_pres_16()
    sc_nodes, sc_edges = make_scale_24()

    cases = [
        ("sha11", sha11_nodes, sha11_edges, "a0", None),
        ("sha11", sha11_nodes, sha11_edges, "a1", 4),
        ("sha11", sha11_nodes, sha11_edges, "a1", 10),
        ("long_pres_16", lp_nodes, lp_edges, "a1", 4),
        ("scale_24", sc_nodes, sc_edges, "a1", 4),
    ]
    variants = ["o0_v3_eager", "o6_threshold", "o9_threshold_cegar"]
    results = []

    for cname, nodes, edges, model, regs in cases:
        for var in variants:
            t0 = time.perf_counter()
            if var == "o0_v3_eager":
                res = solve_v3_adaptive_min_ii(
                    nodes, edges, rows=4, cols=4, model=model,
                    registers=(regs if model == "a1" else 0),
                    max_ii=25, sat_solver="glucose3", policy_override="always_eager",
                )
            elif var == "o6_threshold":
                res = solve_compact_o456_min_ii(
                    nodes, edges, rows=4, cols=4, model=model,
                    registers=(regs if model == "a1" else 0),
                    max_ii=25, sat_solver="glucose3", mode="O6",
                )
            else:
                res = solve_o9_progressive_min_ii(
                    nodes, edges, rows=4, cols=4, model=model,
                    registers=(regs if model == "a1" else 0),
                    max_ii=25, sat_solver="glucose3", promotion_mode="threshold",
                )
            wall_s = round(time.perf_counter() - t0, 6)
            ii = res.get("minimum_ii")
            val_status = "NOT_MAPPED"
            if res.get("status") == "PROVEN_FEASIBLE" and ii is not None:
                val = _validate_with_stage6_validator(
                    cname, nodes, edges, model, regs, ii,
                    res.get("folded_mapping") or {}, res.get("ra_result") or {},
                )
                val_status = val.get("status", "UNKNOWN")
            row = {
                "case": cname,
                "model": model,
                "registers": regs,
                "variant": var,
                "status": res.get("status"),
                "ii": ii,
                "validator_status": val_status,
                "wall_s": wall_s,
                "rss_mib_cum": _peak_rss_mib(),
                "clauses_total": res.get("total_clauses") or res.get("clauses"),
                "literals_total": res.get("total_literals") or res.get("literals"),
            }
            results.append(row)
            OUT.write_text(json.dumps(results, indent=2) + "\n")
            print(f"{cname} {model} R={regs} | {var} | {row['status']} II={ii} | {wall_s:.3f}s | {val_status}", flush=True)


if __name__ == "__main__":
    main()
