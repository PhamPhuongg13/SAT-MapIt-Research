"""WP16 Causal Profiling: separate per-II LB, CNF build, SAT solve, and RA times."""

import argparse
import json
import sys
import tempfile
import threading
import time
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pysat.solvers import Solver
from scripts.run_bt_wp06_benchmark import author_kernel
from src import cgra_a1_official_runner as runner
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_domain_stage6 import (
    build_sparse_placements,
    prune_placements,
    symmetry_anchor_candidates,
    tight_offset_time_domains,
)
from src.cgra_symmetry_breaking import detect_structural_twin_groups, iter_compact_c3_with_twin_sb
from src.cgra_v3_research import _iter_c1_stream, _iter_c2_stream, hall_matching_resource_check
from src.cgra_verified import build_L, inverse_fold
from src.register_allocator_verified import register_allocation


def profile_variant_per_ii(nodes, edges, links, *, max_ii=12, use_twin_sb=False, per_ii_timeout=4.0):
    twin_groups = detect_structural_twin_groups(nodes, edges) if use_twin_sb else []
    rows = []
    for ii in range(1, max_ii + 1):
        t_start = time.monotonic()
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            rows.append({"ii": ii, "stage": "tight_offset_lb", "status": "LB_UNSAT", "total_s": round(time.monotonic() - t_start, 5)})
            continue
        sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
        var_info, anchor = symmetry_anchor_candidates(sparse["placements"], sparse["var_info"], nodes, edges, links)
        placements = build_L(var_info, nodes) if anchor is not None else sparse["placements"]
        var_info, _ = prune_placements(placements, var_info, edges, links, ii, "combined")
        placements = build_L(var_info, nodes)
        if any(not placements[u] for u in nodes):
            rows.append({"ii": ii, "stage": "domain_prune", "status": "PRUNE_UNSAT", "total_s": round(time.monotonic() - t_start, 5)})
            continue
        hall = hall_matching_resource_check(placements, var_info, nodes)
        if not hall["feasible"]:
            rows.append({"ii": ii, "stage": "hall_check", "status": "HALL_UNSAT", "total_s": round(time.monotonic() - t_start, 5)})
            continue
        t_pre = time.monotonic() - t_start

        t_cnf0 = time.monotonic()
        nxt = max(var_info, default=0) + 1
        c1_st, c2_st, stats = {}, {}, {}
        gen = (
            partial(iter_compact_c3_with_twin_sb, variant="O6", twin_groups=twin_groups)
            if use_twin_sb else partial(iter_compact_c3_clauses, variant="O6")
        )
        clauses = list(_iter_c1_stream(placements, nxt, "pairwise", 6, c1_st))
        nxt = c1_st["next_var"]
        clauses.extend(_iter_c2_stream(placements, var_info, nxt, "pairwise", 6, c2_st))
        nxt = c2_st["next_var"]
        clauses.extend(gen(placements, var_info, edges, links, ii, nxt, mode="full", stats=stats))
        t_cnf = time.monotonic() - t_cnf0

        t_sat_total = 0.0
        t_ra_total = 0.0
        sat_calls = 0
        ra_rejects = 0
        status = "UNKNOWN"
        with Solver(name="g3", use_timer=True) as solver:
            for cl in clauses:
                solver.add_clause(cl)
            timer = threading.Timer(per_ii_timeout, solver.interrupt)
            timer.daemon = True
            timer.start()
            try:
                while True:
                    sat_calls += 1
                    ts0 = time.monotonic()
                    sat = solver.solve_limited(expect_interrupt=True)
                    t_sat_total += time.monotonic() - ts0
                    if sat is False:
                        status = "UNSAT"
                        break
                    if sat is None:
                        status = "TIMEOUT"
                        break
                    model = set(solver.get_model())
                    chosen = [lit for lit in var_info if lit in model]
                    raw_map = {var_info[lit][0]: (var_info[lit][1], var_info[lit][2], var_info[lit][3]) for lit in chosen}
                    tr0 = time.monotonic()
                    ra = register_allocation(raw_map, edges, ii, 4, timeout_seconds=2.0)
                    t_ra_total += time.monotonic() - tr0
                    if ra.get("proven_feasible"):
                        status = "SAT_RA_FEASIBLE"
                        break
                    if ra.get("proven_infeasible") is not True:
                        status = "RA_TIMEOUT" if ra.get("status") == "TIMEOUT" else "RA_UNKNOWN"
                        break
                    ra_rejects += 1
                    solver.add_clause([-lit for lit in chosen])
            finally:
                timer.cancel()

        total_s = time.monotonic() - t_start
        rows.append({
            "ii": ii,
            "status": status,
            "vars": stats.get("next_var", nxt) - 1,
            "clauses": len(clauses),
            "twin_sb_clauses": stats.get("twin_sb_clauses", 0),
            "pre_s": round(t_pre, 5),
            "cnf_s": round(t_cnf, 5),
            "sat_s": round(t_sat_total, 5),
            "ra_s": round(t_ra_total, 5),
            "sat_calls": sat_calls,
            "ra_rejects": ra_rejects,
            "total_s": round(total_s, 5),
        })
        if status in ("SAT_RA_FEASIBLE", "TIMEOUT", "RA_TIMEOUT", "RA_UNKNOWN"):
            break
    return rows


def main():
    parser = argparse.ArgumentParser(description="WP16 Causal Profiling")
    parser.add_argument(
        "--out-json",
        type=Path,
        default=ROOT / "docs/wp26_remediation_campaign/20261217t0932z/wp16_causal_profiling_remediated.json",
    )
    args = parser.parse_args()

    inputs_dir = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"
    sha2_payload = author_kernel("SHA2", Path("/private/tmp/stage6-sat-mapit-original/benchmarks"))
    with tempfile.TemporaryDirectory() as tmpdir:
        sha2_path = Path(tmpdir) / "tmp_sha2.json"
        sha2_path.write_text(json.dumps(sha2_payload))

        workloads = [
            ("near_star-24", ROOT / "docs/autonomous_overnight/20261216t1630z/inputs/near_star-24.json", 12),
            ("high_fanout-24", inputs_dir / "high_fanout-24.json", 12),
            ("long_preservation-24", inputs_dir / "long_preservation-24.json", 12),
            ("scale_24", inputs_dir / "scale_24.json", 12),
            ("sha11", inputs_dir / "sha11.json", 12),
            ("SHA2", sha2_path, 12),
            ("sparse_recurrence-24", inputs_dir / "sparse_recurrence-24.json", 12),
        ]
        report = {}
        for name, path, max_ii in workloads:
            _, nodes, edges, links, *_ = runner._load_input(path)
            o6_rows = profile_variant_per_ii(nodes, edges, links, max_ii=max_ii, use_twin_sb=False)
            sb_rows = profile_variant_per_ii(nodes, edges, links, max_ii=max_ii, use_twin_sb=True)
            o6_tot = sum(r["total_s"] for r in o6_rows)
            o6_lower = sum(
                r["total_s"]
                for r in o6_rows
                if r["status"] in ("LB_UNSAT", "PRUNE_UNSAT", "HALL_UNSAT", "UNSAT")
            )
            sb_tot = sum(r["total_s"] for r in sb_rows)
            report[name] = {
                "o6_total_s": round(o6_tot, 4),
                "o6_lower_ii_unsat_s": round(o6_lower, 4),
                "o6_lower_ii_pct": round(100.0 * o6_lower / o6_tot, 2) if o6_tot > 0 else 0.0,
                "o6_sb_twin_total_s": round(sb_tot, 4),
                "o6_end_status": o6_rows[-1]["status"] if o6_rows else None,
                "o6_end_ii": o6_rows[-1]["ii"] if o6_rows else None,
                "sb_end_status": sb_rows[-1]["status"] if sb_rows else None,
                "sb_end_ii": sb_rows[-1]["ii"] if sb_rows else None,
                "o6_per_ii": o6_rows,
                "o6_sb_twin_per_ii": sb_rows,
            }
            print(f"{name:22s} | o6={o6_tot:.3f}s (lower_ii={o6_lower:.3f}s, {report[name]['o6_lower_ii_pct']}%) | o6_sb_twin={sb_tot:.3f}s | o6_end={o6_rows[-1]['status']}@{o6_rows[-1]['ii']} | sb_end={sb_rows[-1]['status']}@{sb_rows[-1]['ii']}")

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
