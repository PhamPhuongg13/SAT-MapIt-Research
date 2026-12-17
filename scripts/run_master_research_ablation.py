"""WP22-23: Executable reproducibility, generalization, H1 CNF probe, and ablation driver."""

import json
import math
import random
import statistics
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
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
from src.cgra_v3_research import _iter_c1_stream, _iter_c2_stream
from src.cgra_verified import build_L

CAMP = ROOT / "docs/master_research/20261217t0736z"


def _run_trial(cpath, var, model, regs, max_ii, wall_timeout, ra_timeout, rep, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "src.cgra_a1_official_runner",
        "--input-json", str(cpath), "--variant", var, "--model", model,
        "--register-count", str(regs if regs is not None else 0),
        "--max-ii", str(max_ii), "--wall-timeout", str(wall_timeout),
        "--ra-timeout", str(ra_timeout), "--seed", str(20261217 + rep),
        "--output-dir", str(out_dir),
    ]
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=wall_timeout + 4)
        wall = round(time.monotonic() - t0, 4)
        rf = out_dir / "trial_record.json"
        rec = json.loads(rf.read_text()) if rf.exists() else {}
        status = (f"RUNNER_ERROR_EXIT_{p.returncode}" if p.returncode != 0
                  else rec.get("search_status") or "UNKNOWN")
        return {
            "status": status,
            "minimum_ii": rec.get("minimum_ii"),
            "verified_feasible_ii": rec.get("verified_feasible_ii"),
            "independent_validation": rec.get("independent_validation"),
            "outer_wall_s": wall,
            "inner_time_seconds": rec.get("inner_time_seconds"),
            "worker_rss_mib": rec.get("worker_rss_mib"),
            "exit_code": p.returncode,
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "OUTER_TIMEOUT",
            "minimum_ii": None,
            "verified_feasible_ii": None,
            "independent_validation": False,
            "outer_wall_s": round(time.monotonic() - t0, 4),
            "inner_time_seconds": None,
            "worker_rss_mib": None,
            "exit_code": -1,
        }


def run_h1_probe():
    inputs_dir = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"
    probes = [
        ("near_star-24", ROOT / "docs/autonomous_overnight/20261216t1630z/inputs/near_star-24.json", 5),
        ("high_fanout-24", inputs_dir / "high_fanout-24.json", 6),
        ("long_preservation-24", inputs_dir / "long_preservation-24.json", 8),
        ("sha11", inputs_dir / "sha11.json", 8),
    ]
    out = []
    for name, path, ii in probes:
        _, nodes, edges, links, *_ = runner._load_input(path)
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
        var_info, anchor = symmetry_anchor_candidates(sparse["placements"], sparse["var_info"], nodes, edges, links)
        placements = build_L(var_info, nodes) if anchor is not None else sparse["placements"]
        var_info, _ = prune_placements(placements, var_info, edges, links, ii, "combined")
        placements = build_L(var_info, nodes)
        twins = detect_structural_twin_groups(nodes, edges)

        for mode_name, gen_fn in [
            ("o6_baseline", partial(iter_compact_c3_clauses, variant="O6")),
            ("sb_twin_ladder", partial(iter_compact_c3_with_twin_sb, variant="O6", twin_groups=twins)),
            ("dir_h_pairwise", partial(iter_compact_c3_with_twin_sb, variant="O6", twin_groups=twins, twin_encoding="pairwise")),
        ]:
            nxt = max(var_info, default=0) + 1
            c1_st, c2_st, st = {}, {}, {}
            clauses = list(_iter_c1_stream(placements, nxt, "pairwise", 6, c1_st))
            nxt = c1_st["next_var"]
            clauses.extend(_iter_c2_stream(placements, var_info, nxt, "pairwise", 6, c2_st))
            nxt = c2_st["next_var"]
            clauses.extend(gen_fn(placements, var_info, edges, links, ii, nxt, mode="full", stats=st))
            lits = sum(len(c) for c in clauses)
            nvars = st.get("next_var", nxt) - 1
            with Solver(name="g3") as solver:
                for cl in clauses:
                    solver.add_clause(cl)
                t0 = time.monotonic()
                sat = solver.solve()
                dt = round(time.monotonic() - t0, 5)
                acc = solver.accum_stats()
            out.append({
                "case": name,
                "ii": ii,
                "encoding": mode_name,
                "vars": nvars,
                "clauses": len(clauses),
                "literals": lits,
                "sat": sat,
                "solve_s": dt,
                "conflicts": acc.get("conflicts"),
                "propagations": acc.get("propagations"),
            })
    return out


def main():
    inputs_dir = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"
    author_root = Path("/private/tmp/stage6-sat-mapit-original/benchmarks")

    with tempfile.TemporaryDirectory() as tmp_dir:
        td = Path(tmp_dir)
        # Cohort 1: Matched ablation (13 workloads x 4 core variants x 3 reps + dir_i on 3 workloads)
        cases = [
            ("near_star-24", ROOT / "docs/autonomous_overnight/20261216t1630z/inputs/near_star-24.json", 12),
            ("high_fanout-24", inputs_dir / "high_fanout-24.json", 12),
            ("long_preservation-24", inputs_dir / "long_preservation-24.json", 12),
            ("scale_24", inputs_dir / "scale_24.json", 12),
            ("sha11", inputs_dir / "sha11.json", 12),
            ("long_pres_16", inputs_dir / "long_pres_16.json", 12),
            ("sparse_recurrence-24", inputs_dir / "sparse_recurrence-24.json", 26),
        ]
        for kname in ("BitCount", "GSM", "ReverseBits", "SHA1", "SHA2", "StringSearch"):
            kp = td / f"{kname}.json"
            kp.write_text(json.dumps(author_kernel(kname, author_root)))
            cases.append((kname, kp, 12))

        variants = ("o6", "o6_b", "o6_sb_twin", "dir_g")
        jobs = [(cname, cpath, max_ii, var, rep)
                for cname, cpath, max_ii in cases
                for var in variants
                for rep in range(1, 4)]
        for cname in ("sparse_recurrence-24", "scale_24", "near_star-24"):
            cpath, max_ii = next((p, m) for n, p, m in cases if n == cname)
            for rep in range(1, 4):
                jobs.append((cname, cpath, max_ii, "dir_i", rep))

        random.Random(20261217).shuffle(jobs)
        ablation_trials = []
        out_trials = td / "ablation"
        for idx, (cname, cpath, max_ii, var, rep) in enumerate(jobs, 1):
            r = _run_trial(cpath, var, "A1", 4, max_ii, 10.0, 2.0, rep, out_trials / f"{cname}__{var}__r{rep}")
            r.update({"case": cname, "variant": var, "rep": rep})
            ablation_trials.append(r)
            if idx % 20 == 0 or idx == len(jobs):
                print(f"[Ablation] {idx}/{len(jobs)}", flush=True)

        # Cohort 2: WP20 Generalization Suite (16 cases x 4 variants, 1 rep each)
        manifest = json.loads((CAMP / "wp20_suite/MANIFEST.json").read_text())["cases"]
        gen_trials = []
        gen_vars = ("o6", "o6_sb_twin", "dir_g", "dir_i")
        gen_jobs = [(c, var) for c in manifest for var in gen_vars]
        random.Random(20261218).shuffle(gen_jobs)
        out_gen = td / "gen"
        for idx, (c, var) in enumerate(gen_jobs, 1):
            max_ii = 24 if "recurrence" in c["case_id"] else 12
            r = _run_trial(ROOT / c["path"], var, c["model"], c["registers"] if c["registers"] is not None else 0, max_ii, 8.0, 2.0, 1,
                           out_gen / f"{c['case_id']}__{var}")
            r.update({"case": c["case_id"], "family": c["family"], "size_tier": c["size_tier"], "arch": c["arch"], "variant": var})
            gen_trials.append(r)
            if idx % 16 == 0 or idx == len(gen_jobs):
                print(f"[Gen] {idx}/{len(gen_jobs)}", flush=True)

    # Summarize Ablation
    grouped = defaultdict(list)
    for r in ablation_trials:
        grouped[(r["case"], r["variant"])].append(r)
    summary = []
    for (cname, var), items in sorted(grouped.items()):
        solved = [x for x in items if x["status"] == "PROVEN_FEASIBLE" and x["independent_validation"] is True]
        ow = [x["outer_wall_s"] for x in items if x["outer_wall_s"] is not None]
        it = [x["inner_time_seconds"] for x in items if x["inner_time_seconds"] is not None]
        par2 = [x["outer_wall_s"] if (x["status"] == "PROVEN_FEASIBLE" and x["independent_validation"]) else 20.0 for x in items]
        rss = [x["worker_rss_mib"] for x in items if x["worker_rss_mib"] is not None]
        summary.append({
            "case": cname,
            "variant": var,
            "solved": f"{len(solved)}/{len(items)}",
            "invalid": sum(1 for x in items if x["status"] == "PROVEN_FEASIBLE" and x["independent_validation"] is not True),
            "iis": sorted({x["minimum_ii"] for x in solved}),
            "median_inner_s": round(statistics.median(it), 4) if it else None,
            "median_outer_s": round(statistics.median(ow), 4) if ow else None,
            "par2_s": round(statistics.mean(par2), 4),
            "median_rss_mib": round(statistics.median(rss), 2) if rss else None,
        })

    h1_probe = run_h1_probe()

    (CAMP / "results_wp22_23_ablation.json").write_text(json.dumps({
        "summary": summary,
        "h1_cnf_probe": h1_probe,
        "trials": ablation_trials,
    }, indent=2) + "\n")
    (CAMP / "results_wp22_23_generalization.json").write_text(json.dumps({
        "trials": gen_trials,
    }, indent=2) + "\n")
    print("WP22-23 COMPLETE")


if __name__ == "__main__":
    main()
