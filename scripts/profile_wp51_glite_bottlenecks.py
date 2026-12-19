"""WP51 Conditional Optimization Track: Phase-level profiling of G-Lite v2 / v2 NoStab."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import cgra_a1_official_runner as runner
from src.cgra_bt_direction_b_fanout import solve_fanout_aware_min_ii
from src.cgra_direction_g_selective import (
    certified_fanout_lower_bound_v2,
    structural_features,
)
from src.cgra_symmetry_breaking import detect_structural_twin_groups, solve_o6_sb_min_ii

WP32_INPUTS = ROOT / "docs/wp31_research_campaign/20261217t1025z/wp32_generalization/inputs"
OFFICIAL_INPUTS = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"


def profile_case(cname: str, path: Path, regs: int):
    _, nodes, edges, links, *_ = runner._load_input(path)
    t0 = time.perf_counter()
    feats = structural_features(nodes, edges, links)
    t_feat = time.perf_counter() - t0

    t1 = time.perf_counter()
    star_res = solve_fanout_aware_min_ii(nodes, edges, links, regs, min_ii=1, max_ii=12, ra_timeout_seconds=2.0) if feats["pure_star"] else None
    t_star = time.perf_counter() - t1
    if star_res and star_res.get("minimum_ii") is not None:
        return {
            "case": cname, "pure_star": True, "minimum_ii": star_res["minimum_ii"],
            "features_s": round(t_feat, 5), "pure_star_s": round(t_star, 5),
            "fanout_lb_s": 0.0, "twins_s": 0.0, "o6_sb_s": 0.0,
            "total_s": round(t_feat + t_star, 5),
        }

    t2 = time.perf_counter()
    lb = certified_fanout_lower_bound_v2(nodes, edges, links, 1, 12)
    t_lb = time.perf_counter() - t2

    t3 = time.perf_counter()
    twins = detect_structural_twin_groups(nodes, edges)
    t_twins = time.perf_counter() - t3

    t4 = time.perf_counter()
    res = solve_o6_sb_min_ii(
        nodes, edges, links, regs, min_ii=max(1, lb), max_ii=12,
        ra_timeout_seconds=2.0, enable_twin_sb=True, enable_stab_sb=False, enable_b2=False,
    )
    t_o6 = time.perf_counter() - t4
    tot = t_feat + t_star + t_lb + t_twins + t_o6
    return {
        "case": cname, "pure_star": False, "fanout_lb": lb,
        "minimum_ii": res.get("minimum_ii"),
        "features_s": round(t_feat, 5),
        "fanout_lb_s": round(t_lb, 5),
        "twins_s": round(t_twins, 5),
        "o6_sb_s": round(t_o6, 5),
        "total_s": round(tot, 5),
        "o6_sb_pct": round(100.0 * t_o6 / tot, 2) if tot > 0 else 0.0,
        "fanout_lb_pct": round(100.0 * t_lb / tot, 2) if tot > 0 else 0.0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, required=True,
        help="New directory only; never reuse historical campaign paths.",
    )
    out_root = parser.parse_args().output_dir.resolve()
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    out_root.mkdir(parents=True, exist_ok=False)

    cases = [
        ("BitCount", WP32_INPUTS / "BitCount.json", 4),
        ("GSM", WP32_INPUTS / "GSM.json", 4),
        ("wp29_connected_near_star_24", WP32_INPUTS / "wp29_connected_near_star_24.json", 4),
        ("high_fanout-24", OFFICIAL_INPUTS / "high_fanout-24.json", 4),
        ("famA_med_shared_consumer_24", WP32_INPUTS / "famA_med_shared_consumer_24.json", 4),
        ("long_preservation-24", OFFICIAL_INPUTS / "long_preservation-24.json", 4),
        ("scale_24", OFFICIAL_INPUTS / "scale_24.json", 4),
    ]
    rows = []
    for cname, path, regs in cases:
        r = profile_case(cname, path, regs)
        rows.append(r)
        print(f"{cname:28s} | II={r['minimum_ii']} | total={r['total_s']:.4f}s | lb={r['fanout_lb_s']:.4f}s ({r.get('fanout_lb_pct', 0)}%) | o6_sb={r['o6_sb_s']:.4f}s ({r.get('o6_sb_pct', 0)}%)")
    payload = {
        "schema_version": 1,
        "work_package": "WP51",
        "git_head": git_head,
        "rows": rows,
    }
    (out_root / "results_wp51_profiling.json").write_text(json.dumps(payload, indent=2) + "\n")
    print("WP51 PROFILING COMPLETE")


if __name__ == "__main__":
    main()
