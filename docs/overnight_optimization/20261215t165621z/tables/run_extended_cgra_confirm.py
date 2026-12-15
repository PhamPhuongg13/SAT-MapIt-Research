#!/usr/bin/env python3
"""Extended Linux cgra confirmation comparing O0, O6, O9, O14-D, and O15 with fixed A1 register_allocation validation."""

from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "docs/overnight/independent_review/remediation"))
sys.path.insert(0, str(REPO / "docs/overnight/supervisor"))
sys.path.insert(0, str(REPO / "docs/stage6/20261214t180608z/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from strict_ra_validator import load_problem_from_dir
from fixed_ii_reference import validate_mapping
from cgra_physical_stage6 import torus_connections
from cgra_v3_research import solve_v3_adaptive_min_ii
from cgra_compact_o456 import solve_compact_min_ii
from cgra_progressive_cegar_o9 import solve_progressive_min_ii
from cgra_phase_o14 import solve_o14_min_ii
from cgra_nextwrite_producer_o15_o16 import solve_o15_o16_min_ii
from run_o456_bench import load as load_syn
from run_v3_r8_cgra_compare import BENCH_ROOT

OUT = Path(__file__).resolve().parents[1] / "raw" / "extended_cgra_confirm.json"
if Path("/home/phamvuphuong2008/CGRA-Research/results").exists():
    OUT = Path("/home/phamvuphuong2008/CGRA-Research/results/extended_cgra_confirm.json")


def _peak_rss_mib() -> float:
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2)


def _make_high_fanout():
    nodes = tuple(str(i) for i in range(10))
    edges = tuple([("0", str(i), 0) for i in range(1, 9)] + [("8", "9", 0), ("9", "0", 1)])
    return nodes, edges, torus_connections(4, 4)


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sha_prob = load_problem_from_dir(BENCH_ROOT / "SHA2", "sha11")
    sha11_nodes, sha11_edges, sha11_conn = tuple(sha_prob.nodes), tuple(map(tuple, sha_prob.edges)), sha_prob.neighbors
    lp_nodes, lp_edges, lp_conn = load_syn("long_pres_16", None)
    sc_nodes, sc_edges, sc_conn = load_syn("scale_24", None)
    hf_nodes, hf_edges, hf_conn = _make_high_fanout()

    cases = [
        ("sha11", sha11_nodes, sha11_edges, sha11_conn, "a1", 4),
        ("long_pres_16", lp_nodes, lp_edges, lp_conn, "a1", 4),
        ("high_fanout", hf_nodes, hf_edges, hf_conn, "a1", 4),
        ("scale_24", sc_nodes, sc_edges, sc_conn, "a1", 4),
    ]
    variants = ["o0_v3_eager", "o6_threshold", "o9_threshold_cegar", "o14_d_phase", "o15_nextwrite"]
    results = []

    for cname, nodes, edges, conn, model, regs in cases:
        for var in variants:
            t0 = time.perf_counter()
            reg_arg = regs if model == "a1" else None
            if var == "o0_v3_eager":
                res = solve_v3_adaptive_min_ii(nodes, edges, conn, register_count=reg_arg, max_ii=25, policy_override="always_eager")
            elif var == "o6_threshold":
                res = solve_compact_min_ii(nodes, edges, conn, register_count=reg_arg, max_ii=25, variant="O6")
            elif var == "o9_threshold_cegar":
                res = solve_progressive_min_ii(nodes, edges, conn, register_count=reg_arg, max_ii=25, promotion="threshold")
            elif var == "o14_d_phase":
                res = solve_o14_min_ii(nodes, edges, conn, register_count=reg_arg, max_ii=25, variant="O14-D")
            else:
                res = solve_o15_o16_min_ii(nodes, edges, conn, register_count=reg_arg, max_ii=25, variant="O15")
            wall_s = round(time.perf_counter() - t0, 6)
            ii = res.get("minimum_ii")
            val_ok = False
            if res.get("status") == "PROVEN_FEASIBLE" and ii is not None:
                raw_map = res.get("mapping") or {k: (v[0], v[1]) for k, v in (res.get("folded_mapping") or {}).items()}
                val_ok, _ = validate_mapping(nodes, edges, conn, ii, raw_map)
                if model == "a1":
                    alloc = res.get("register_allocation") or {}
                    val_ok = val_ok and (alloc.get("status") == "PROVEN_FEASIBLE") and (alloc.get("proven_feasible") is True)
            row = {
                "case": cname, "model": model, "registers": regs, "variant": var,
                "status": res.get("status"), "ii": ii, "validator_ok": bool(val_ok),
                "wall_s": wall_s, "rss_mib_cum": _peak_rss_mib(),
            }
            results.append(row)
            OUT.write_text(json.dumps(results, indent=2) + "\n")
            print(f"{cname} {model} R={regs} | {var} | {row['status']} II={ii} | {wall_s:.3f}s | valid={val_ok}", flush=True)


if __name__ == "__main__":
    main()
