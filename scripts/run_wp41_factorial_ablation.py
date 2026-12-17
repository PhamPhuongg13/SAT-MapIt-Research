"""WP41: Controlled factorial ablation across O6, SB, G-Lite v1/v2, Aut-SB, H3, and H4."""

import argparse
import json
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cgra_a1_official_runner import classify_trial_status

WP32_INPUTS = ROOT / "docs/wp31_research_campaign/20261217t1025z/wp32_generalization/inputs"
OFFICIAL_INPUTS = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"

WALL_TIMEOUT = 8.0
PAR2_PENALTY = 16.0
VARIANTS = (
    "o6",
    "o6_b_pure_star",
    "o6_sb_twin",
    "o6_sb",
    "dir_g_lite",
    "dir_g_lite_v2",
    "dir_g_lite_v2_nostab",
    "dir_g_bound_sbtwin",
    "o6_aut_sb",
    "o6_h3_quotient",
    "o6_h4a",
    "o6_h4b",
    "o6_h4ab",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="New directory only; never reuse historical campaign paths.")
    out_root = parser.parse_args().output_dir.resolve()
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    out_root.mkdir(parents=True, exist_ok=False)
    trials_dir = out_root / "trials"
    cases = [
        ("BitCount", WP32_INPUTS / "BitCount.json", 4),
        ("GSM", WP32_INPUTS / "GSM.json", 4),
        ("famB_tiny_twin_chains_6", WP32_INPUTS / "famB_tiny_twin_chains_6.json", 4),
        ("wp29_connected_near_star_24", WP32_INPUTS / "wp29_connected_near_star_24.json", 4),
        ("high_fanout-24", OFFICIAL_INPUTS / "high_fanout-24.json", 4),
        ("famA_med_shared_consumer_24", WP32_INPUTS / "famA_med_shared_consumer_24.json", 4),
        ("long_preservation-24", OFFICIAL_INPUTS / "long_preservation-24.json", 4),
        ("scale_24", OFFICIAL_INPUTS / "scale_24.json", 4),
    ]
    records = []
    total = len(cases) * len(VARIANTS)
    idx = 0
    for cname, path, regs in cases:
        for var in VARIANTS:
            idx += 1
            tdir = trials_dir / f"{cname}__{var}"
            tdir.mkdir(parents=True, exist_ok=True)
            cmd = [
                sys.executable, "-m", "src.cgra_a1_official_runner",
                "--input-json", str(path), "--variant", var, "--model", "A1",
                "--register-count", str(regs), "--max-ii", "12",
                "--wall-timeout", str(WALL_TIMEOUT), "--ra-timeout", "2.0",
                "--seed", "20261217", "--output-dir", str(tdir),
            ]
            t0 = time.monotonic()
            try:
                p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=WALL_TIMEOUT + 3.0)
                wall = round(time.monotonic() - t0, 5)
                rf = tdir / "trial_record.json"
                rec = json.loads(rf.read_text()) if rf.exists() else {}
                status = classify_trial_status(rec, p.returncode)
                solved_ok = (status == "PROVEN_FEASIBLE" and rec.get("independent_validation") is True)
                records.append({
                    "case": cname,
                    "variant": var,
                    "status": status,
                    "solved_ok": solved_ok,
                    "minimum_ii": rec.get("minimum_ii"),
                    "verified_feasible_ii": rec.get("verified_feasible_ii"),
                    "independently_certified_minimum_ii": rec.get("independently_certified_minimum_ii"),
                    "independent_validation": rec.get("independent_validation"),
                    "inner_time_seconds": rec.get("inner_time_seconds"),
                    "outer_wall_s": wall,
                    "par2_s": wall if solved_ok else PAR2_PENALTY,
                    "worker_vmhwm_mib": rec.get("worker_vmhwm_mib"),
                    "runtime_feature_trace": rec.get("runtime_feature_trace"),
                })
            except subprocess.TimeoutExpired:
                records.append({
                    "case": cname,
                    "variant": var,
                    "status": "OUTER_TIMEOUT",
                    "solved_ok": False,
                    "minimum_ii": None,
                    "verified_feasible_ii": None,
                    "independently_certified_minimum_ii": None,
                    "independent_validation": False,
                    "inner_time_seconds": None,
                    "outer_wall_s": round(time.monotonic() - t0, 5),
                    "par2_s": PAR2_PENALTY,
                    "worker_vmhwm_mib": None,
                })
            if idx % 13 == 0 or idx == total:
                print(f"[WP41] {idx}/{total}", flush=True)

    by_var = defaultdict(list)
    for r in records:
        by_var[r["variant"]].append(r)

    summary = {}
    for var in VARIANTS:
        items = by_var[var]
        solved = [x for x in items if x["solved_ok"]]
        inners = [x["inner_time_seconds"] for x in solved if x["inner_time_seconds"] is not None]
        mems = [x["worker_vmhwm_mib"] for x in solved if x["worker_vmhwm_mib"] is not None]
        summary[var] = {
            "solved_count": len(solved),
            "total": len(items),
            "par2_mean_s": round(statistics.mean(x["par2_s"] for x in items), 5),
            "median_inner_s": round(statistics.median(inners), 5) if inners else None,
            "median_vmhwm_mib": round(statistics.median(mems), 3) if mems else None,
            "status_counts": dict(Counter(x["status"] for x in items)),
        }
        print(f"  {var:22s}: solved={len(solved)}/{len(items)} | par2={summary[var]['par2_mean_s']:.4f}s | med_inner={summary[var]['median_inner_s']}")

    (out_root / "results_wp41_ablation.json").write_text(json.dumps({
        "schema_version": 1,
        "work_package": "WP41",
        "git_head": git_head,
        "wall_timeout_s": WALL_TIMEOUT,
        "par2_penalty_s": PAR2_PENALTY,
        "summary": summary,
        "trials": records,
    }, indent=2) + "\n")
    print("WP41 COMPLETE")


if __name__ == "__main__":
    main()
