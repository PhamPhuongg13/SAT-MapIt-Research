"""WP36: Linux VM validation with CPU pinning, cgroup isolation, >=5 reps, PAR-2 & dispersion."""

import hashlib
import json
import os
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

CAMP = ROOT / "docs/wp31_research_campaign/20261217t1025z"
OUT_ROOT = CAMP / "wp36_linux_validation"
WP32_INPUTS = CAMP / "wp32_generalization/inputs"
OFFICIAL_INPUTS = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"

WALL_TIMEOUT = 15.0
PAR2_PENALTY = 2.0 * WALL_TIMEOUT
SEEDS = (20261217, 20261218, 20261219, 20261220, 20261221)
VARIANTS = ("o6", "o6_sb_twin", "dir_g_lite", "dir_g_lite_v2", "o6_aut_sb")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _iqr(vals: list[float]) -> float | None:
    if len(vals) < 2:
        return 0.0 if vals else None
    qs = statistics.quantiles(vals, n=4)
    return round(qs[2] - qs[0], 5)


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    inputs_dir = OUT_ROOT / "inputs"
    inputs_dir.mkdir(exist_ok=True)

    workload_specs = [
        ("BitCount", WP32_INPUTS / "BitCount.json", "A1", 4, 12),
        ("GSM", WP32_INPUTS / "GSM.json", "A1", 4, 12),
        ("famB_tiny_twin_chains_6", WP32_INPUTS / "famB_tiny_twin_chains_6.json", "A1", 4, 12),
        ("wp29_connected_near_star_24", WP32_INPUTS / "wp29_connected_near_star_24.json", "A1", 4, 12),
        ("high_fanout-24", WP32_INPUTS / "high_fanout-24.json" if (WP32_INPUTS / "high_fanout-24.json").exists() else OFFICIAL_INPUTS / "high_fanout-24.json", "A1", 4, 12),
        ("famA_med_shared_consumer_24", WP32_INPUTS / "famA_med_shared_consumer_24.json", "A1", 4, 12),
        ("long_preservation-24", OFFICIAL_INPUTS / "long_preservation-24.json", "A1", 4, 12),
        ("scale_24", OFFICIAL_INPUTS / "scale_24.json", "A1", 4, 12),
        ("sha11", OFFICIAL_INPUTS / "sha11.json", "A1", 4, 12),
        ("wp32_mesh_3x3_self_rec_R0", WP32_INPUTS / "wp32_mesh_3x3_self_rec_R0.json", "A1", 0, 12),
    ]

    cases = []
    for cid, src, model, regs, max_ii in workload_specs:
        dst = inputs_dir / f"{cid}.json"
        shutil.copy2(src, dst)
        cases.append({
            "case_id": cid,
            "path": dst,
            "model": model,
            "registers": regs,
            "max_ii": max_ii,
            "input_sha256": _sha256_file(dst),
        })

    jobs = [(c, var, rep_idx, seed)
            for c in cases
            for var in VARIANTS
            for rep_idx, seed in enumerate(SEEDS, 1)]
    random.Random(20261217).shuffle(jobs)

    has_taskset = shutil.which("taskset") is not None
    trials_dir = OUT_ROOT / "trials"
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
            inner_s = rec.get("inner_time_seconds")
            par2 = wall if solved_ok else PAR2_PENALTY
            records.append({
                "case": c["case_id"],
                "variant": var,
                "rep": rep_idx,
                "seed": seed,
                "solver_seed_applied": rec.get("solver_seed_applied"),
                "cpu_pinned": has_taskset,
                "input_sha256": c["input_sha256"],
                "canonical_topology_hash": rec.get("canonical_topology_hash"),
                "status": status,
                "solved_ok": solved_ok,
                "minimum_ii": rec.get("minimum_ii"),
                "verified_feasible_ii": rec.get("verified_feasible_ii"),
                "independently_certified_minimum_ii": rec.get("independently_certified_minimum_ii"),
                "independent_validation": rec.get("independent_validation"),
                "witness_sha256": rec.get("witness_sha256"),
                "inner_time_seconds": inner_s,
                "outer_wall_s": wall,
                "par2_s": round(par2, 5),
                "worker_peak_rss_mib": rec.get("worker_peak_rss_mib"),
                "cgroup_memory_peak_mib": rec.get("cgroup_memory_peak_mib"),
                "runtime_feature_trace": rec.get("runtime_feature_trace"),
                "exit_code": p.returncode,
            })
        except subprocess.TimeoutExpired:
            records.append({
                "case": c["case_id"],
                "variant": var,
                "rep": rep_idx,
                "seed": seed,
                "solver_seed_applied": False,
                "cpu_pinned": has_taskset,
                "input_sha256": c["input_sha256"],
                "status": "OUTER_TIMEOUT",
                "solved_ok": False,
                "minimum_ii": None,
                "verified_feasible_ii": None,
                "independently_certified_minimum_ii": None,
                "independent_validation": False,
                "inner_time_seconds": None,
                "outer_wall_s": round(time.monotonic() - t0, 5),
                "par2_s": PAR2_PENALTY,
                "exit_code": -1,
            })
        if idx % 25 == 0 or idx == len(jobs):
            print(f"[WP36] {idx}/{len(jobs)}", flush=True)

    # Aggregate summary
    by_var = defaultdict(list)
    by_cell = {}
    for r in records:
        by_var[r["variant"]].append(r)
        by_cell[(r["case"], r["variant"], r["rep"])] = r

    summary = {}
    for var in VARIANTS:
        items = by_var[var]
        solved = [x for x in items if x["solved_ok"]]
        walls = [x["outer_wall_s"] for x in solved if x["outer_wall_s"] is not None]
        inners = [x["inner_time_seconds"] for x in solved if x["inner_time_seconds"] is not None]
        cgroups = [x["cgroup_memory_peak_mib"] for x in solved if x["cgroup_memory_peak_mib"] is not None]
        rsss = [x["worker_peak_rss_mib"] for x in solved if x["worker_peak_rss_mib"] is not None]
        paired_speedups = []
        for x in solved:
            base = by_cell.get((x["case"], "o6", x["rep"]))
            if base and base["solved_ok"] and base["inner_time_seconds"] and x["inner_time_seconds"]:
                paired_speedups.append(base["inner_time_seconds"] / x["inner_time_seconds"])
        summary[var] = {
            "solved_count": len(solved),
            "total_trials": len(items),
            "par2_mean_s": round(statistics.mean(x["par2_s"] for x in items), 5),
            "median_inner_s": round(statistics.median(inners), 5) if inners else None,
            "iqr_inner_s": _iqr(inners),
            "median_outer_s": round(statistics.median(walls), 5) if walls else None,
            "median_cgroup_mib": round(statistics.median(cgroups), 3) if cgroups else None,
            "median_rss_mib": round(statistics.median(rsss), 3) if rsss else None,
            "paired_speedup_vs_o6_median": round(statistics.median(paired_speedups), 4) if paired_speedups else None,
            "status_counts": dict(Counter(x["status"] for x in items)),
            "solver_seed_applied_true": sum(1 for x in items if x.get("solver_seed_applied") is True),
        }

    (CAMP / "results_wp36_linux.json").write_text(json.dumps({
        "schema_version": 1,
        "work_package": "WP36",
        "platform": sys.platform,
        "cpu_pinned": has_taskset,
        "wall_timeout_s": WALL_TIMEOUT,
        "par2_penalty_s": PAR2_PENALTY,
        "reps_per_cell": len(SEEDS),
        "total_trials": len(records),
        "summary": summary,
        "trials": records,
    }, indent=2) + "\n")
    print("WP36 COMPLETE")


if __name__ == "__main__":
    main()
