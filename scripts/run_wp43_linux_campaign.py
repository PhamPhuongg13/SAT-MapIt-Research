"""WP43: Linux Development Campaign with per-trial isolated cgroup v2 memory & >=5 reps."""

import hashlib
import argparse
import json
import random
import shutil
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

WALL_TIMEOUT = 12.0
PAR2_PENALTY = 24.0
SEEDS = (20261217, 20261218, 20261219, 20261220, 20261221)
VARIANTS = ("o6", "o6_sb_twin", "dir_g_lite_v2_nostab", "dir_g_lite_v2", "dir_g_bound_sbtwin")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _iqr(vals: list[float]) -> float | None:
    if len(vals) < 2:
        return 0.0 if vals else None
    qs = statistics.quantiles(vals, n=4)
    return round(qs[2] - qs[0], 5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="New directory only; never reuse historical campaign paths.")
    out_root = parser.parse_args().output_dir.resolve()
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    out_root.mkdir(parents=True, exist_ok=False)
    inputs_dir = out_root / "inputs"
    inputs_dir.mkdir(exist_ok=True)

    workload_specs = [
        ("BitCount", WP32_INPUTS / "BitCount.json", "A1", 4, 12),
        ("GSM", WP32_INPUTS / "GSM.json", "A1", 4, 12),
        ("famB_tiny_twin_chains_6", WP32_INPUTS / "famB_tiny_twin_chains_6.json", "A1", 4, 12),
        ("famC_small_random_nontwin_16", WP32_INPUTS / "famC_small_random_nontwin_16.json", "A1", 4, 12),
        ("wp29_connected_near_star_24", WP32_INPUTS / "wp29_connected_near_star_24.json", "A1", 4, 12),
        ("high_fanout-24", OFFICIAL_INPUTS / "high_fanout-24.json", "A1", 4, 12),
        ("famA_med_shared_consumer_24", WP32_INPUTS / "famA_med_shared_consumer_24.json", "A1", 4, 12),
        ("long_preservation-24", OFFICIAL_INPUTS / "long_preservation-24.json", "A1", 4, 12),
        ("scale_24", OFFICIAL_INPUTS / "scale_24.json", "A1", 4, 12),
        ("wp32_mesh_3x3_self_rec_R0", WP32_INPUTS / "wp32_mesh_3x3_self_rec_R0.json", "A1", 0, 12),
        ("wp32_king_3x3_loop_carried_R1", WP32_INPUTS / "wp32_king_3x3_loop_carried_R1.json", "A1", 1, 12),
        ("wp32_directed_asym_2x2_R2", WP32_INPUTS / "wp32_directed_asym_2x2_R2.json", "A1", 2, 12),
    ]

    cases = []
    for cid, src, model, regs, max_ii in workload_specs:
        dst = inputs_dir / f"{cid}.json"
        shutil.copy2(src, dst)
        cases.append({
            "case_id": cid, "path": dst, "model": model,
            "registers": regs, "max_ii": max_ii, "input_sha256": _sha256_file(dst),
        })

    jobs = [(c, var, rep_idx, seed)
            for c in cases
            for var in VARIANTS
            for rep_idx, seed in enumerate(SEEDS, 1)]
    random.Random(20261217).shuffle(jobs)

    has_taskset = shutil.which("taskset") is not None
    trials_dir = out_root / "trials"
    records = []
    for idx, (c, var, rep_idx, seed) in enumerate(jobs, 1):
        tdir = trials_dir / f"{c['case_id']}__{var}__r{rep_idx}"
        tdir.mkdir(parents=True, exist_ok=True)
        base_cmd = [
            sys.executable, "-m", "src.cgra_a1_official_runner",
            "--input-json", str(c["path"]), "--variant", var, "--model", c["model"],
            "--register-count", str(c["registers"]), "--max-ii", str(c["max_ii"]),
            "--wall-timeout", str(WALL_TIMEOUT), "--ra-timeout", "2.0",
            "--seed", str(seed), "--output-dir", str(tdir),
        ]
        cmd = (["taskset", "-c", "0"] + base_cmd) if has_taskset else base_cmd
        t0 = time.monotonic()
        try:
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=WALL_TIMEOUT + 5.0)
            wall = round(time.monotonic() - t0, 5)
            rf = tdir / "trial_record.json"
            rec = json.loads(rf.read_text()) if rf.exists() else {}
            status = classify_trial_status(rec, p.returncode)
            solved_ok = (status == "PROVEN_FEASIBLE" and rec.get("independent_validation") is True)
            records.append({
                "case": c["case_id"], "variant": var, "rep": rep_idx, "seed": seed,
                "solver_seed_applied": rec.get("solver_seed_applied"), "cpu_pinned": has_taskset,
                "input_sha256": c["input_sha256"],
                "canonical_topology_hash": rec.get("canonical_topology_hash"),
                "status": status, "solved_ok": solved_ok,
                "minimum_ii": rec.get("minimum_ii"),
                "verified_feasible_ii": rec.get("verified_feasible_ii"),
                "independently_certified_minimum_ii": rec.get("independently_certified_minimum_ii"),
                "independent_validation": rec.get("independent_validation"),
                "witness_sha256": rec.get("witness_sha256"),
                "inner_time_seconds": rec.get("inner_time_seconds"),
                "outer_wall_s": wall,
                "par2_s": round(wall if solved_ok else PAR2_PENALTY, 5),
                "worker_vmhwm_mib": rec.get("worker_vmhwm_mib"),
                "cgroup_isolated": rec.get("cgroup_isolated"),
                "cgroup_worker_membership_verified": rec.get("cgroup_worker_membership_verified"),
                "cgroup_identity": rec.get("cgroup_identity"),
                "cgroup_memory_peak_mib": rec.get("cgroup_memory_peak_mib"),
                "exit_code": p.returncode,
            })
        except subprocess.TimeoutExpired:
            records.append({
                "case": c["case_id"], "variant": var, "rep": rep_idx, "seed": seed,
                "solver_seed_applied": False, "cpu_pinned": has_taskset,
                "input_sha256": c["input_sha256"], "status": "OUTER_TIMEOUT",
                "solved_ok": False, "minimum_ii": None, "verified_feasible_ii": None,
                "independently_certified_minimum_ii": None, "independent_validation": False,
                "inner_time_seconds": None, "outer_wall_s": round(time.monotonic() - t0, 5),
                "par2_s": PAR2_PENALTY, "exit_code": -1,
            })
        if idx % 30 == 0 or idx == len(jobs):
            print(f"[WP43] {idx}/{len(jobs)}", flush=True)

    by_var = defaultdict(list)
    by_cell = {}
    for r in records:
        by_var[r["variant"]].append(r)
        by_cell[(r["case"], r["variant"], r["rep"])] = r

    summary = {}
    for var in VARIANTS:
        items = by_var[var]
        solved = [x for x in items if x["solved_ok"]]
        inners = [x["inner_time_seconds"] for x in solved if x["inner_time_seconds"] is not None]
        vmhwms = [x["worker_vmhwm_mib"] for x in solved if x["worker_vmhwm_mib"] is not None]
        cgroups = [x["cgroup_memory_peak_mib"] for x in solved if x.get("cgroup_memory_peak_mib") is not None]
        paired = [
            by_cell[(x["case"], "o6", x["rep"])]["inner_time_seconds"] / x["inner_time_seconds"]
            for x in solved
            if by_cell.get((x["case"], "o6", x["rep"]), {}).get("solved_ok")
            and by_cell[(x["case"], "o6", x["rep"])].get("inner_time_seconds")
            and x.get("inner_time_seconds")
        ]
        summary[var] = {
            "solved_count": len(solved), "total_trials": len(items),
            "par2_mean_s": round(statistics.mean(x["par2_s"] for x in items), 5),
            "median_inner_s": round(statistics.median(inners), 5) if inners else None,
            "iqr_inner_s": _iqr(inners),
            "median_vmhwm_mib": round(statistics.median(vmhwms), 3) if vmhwms else None,
            "median_isolated_cgroup_mib": round(statistics.median(cgroups), 3) if cgroups else None,
            "isolated_cgroup_count": sum(1 for x in items if x.get("cgroup_isolated") and x.get("cgroup_worker_membership_verified")),
            "paired_speedup_vs_o6_median": round(statistics.median(paired), 4) if paired else None,
            "status_counts": dict(Counter(x["status"] for x in items)),
            "solver_seed_applied_true": sum(1 for x in items if x.get("solver_seed_applied") is True),
        }

    (out_root / "results_wp43_linux.json").write_text(json.dumps({
        "schema_version": 1, "work_package": "WP43", "git_head": git_head, "platform": sys.platform,
        "cpu_pinned": has_taskset, "wall_timeout_s": WALL_TIMEOUT,
        "par2_penalty_s": PAR2_PENALTY, "reps_per_cell": len(SEEDS),
        "total_trials": len(records), "summary": summary, "trials": records,
    }, indent=2) + "\n")
    print("WP43 COMPLETE")


if __name__ == "__main__":
    main()
