"""WP29: Repaired generalization & multi-architecture/register benchmark driver."""

import hashlib
import json
import random
import shutil
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_bt_wp06_benchmark import author_kernel
from src.cgra_a1_official_runner import classify_trial_status

CAMP = ROOT / "docs/wp26_remediation_campaign/20261217t0932z"
OUT_ROOT = CAMP / "wp29_generalization"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    inputs_dir = OUT_ROOT / "inputs"
    inputs_dir.mkdir(exist_ok=True)

    # 1. Load repaired WP20 suite (excluding 64-node 8s-timeout stress or keeping all 16)
    wp20_manifest = json.loads((ROOT / "docs/master_research/20261217t0736z/wp20_suite/MANIFEST.json").read_text())["cases"]
    cases = []
    for c in wp20_manifest:
        src_p = ROOT / c["path"]
        dst_p = inputs_dir / f"{c['case_id']}.json"
        shutil.copy2(src_p, dst_p)
        max_ii = 24 if "recurrence" in c["case_id"] else 12
        cases.append({
            "case_id": c["case_id"],
            "family": c["family"],
            "provenance": "WP20 seeded suite (seed=20261217)",
            "path": dst_p,
            "model": c["model"],
            "registers": c["registers"] if c["registers"] is not None else 0,
            "max_ii": max_ii,
        })

    # 2. Add connected near-star (hub 0 -> 1..17, plus chain 17->18->..->23) + multi-R on pure_star
    t4 = json.loads((inputs_dir / "famA_small_multi_hub_14.json").read_text())["architecture"]
    conn_ns = {
        "case_id": "wp29_connected_near_star_24",
        "family": "A_fanout_connected",
        "nodes": list(range(24)),
        "edges": [[0, i, 0] for i in range(1, 18)] + [[i, i + 1, 0] for i in range(17, 23)],
        "architecture": t4,
        "model": "A1",
        "register_count": 4,
    }
    conn_p = inputs_dir / "wp29_connected_near_star_24.json"
    conn_p.write_text(json.dumps(conn_ns, indent=2) + "\n")
    cases.append({
        "case_id": "wp29_connected_near_star_24",
        "family": "A_fanout_connected",
        "provenance": "WP29 connected near-star",
        "path": conn_p,
        "model": "A1",
        "registers": 4,
        "max_ii": 12,
    })

    # Multi-register setting check (A1 R=1 vs A0 on famA_tiny_pure_star_6)
    star6_p = inputs_dir / "famA_tiny_pure_star_6.json"
    cases.append({
        "case_id": "famA_tiny_pure_star_6_A0",
        "family": "A_fanout_A0",
        "provenance": "WP20 famA_tiny_pure_star_6 under A0",
        "path": star6_p,
        "model": "A0",
        "registers": 0,
        "max_ii": 12,
    })
    cases.append({
        "case_id": "famA_tiny_pure_star_6_R1",
        "family": "A_fanout_R1",
        "provenance": "WP20 famA_tiny_pure_star_6 under A1 R=1",
        "path": star6_p,
        "model": "A1",
        "registers": 1,
        "max_ii": 12,
    })

    # 3. Add 6 author kernels with provenance
    author_root = Path("/private/tmp/stage6-sat-mapit-original/benchmarks")
    for kname in ("BitCount", "GSM", "ReverseBits", "SHA1", "SHA2", "StringSearch"):
        kp = inputs_dir / f"{kname}.json"
        kp.write_text(json.dumps(author_kernel(kname, author_root), indent=2) + "\n")
        cases.append({
            "case_id": kname,
            "family": "author_kernel",
            "provenance": f"SAT-MapIt original benchmarks/{kname}",
            "path": kp,
            "model": "A1",
            "registers": 4,
            "max_ii": 12,
        })

    variants = ("o6", "o6_sb_twin", "dir_g_lite", "o6_h2_anon")
    jobs = [(c, v) for c in cases for v in variants]
    random.Random(20261217).shuffle(jobs)

    trials_dir = OUT_ROOT / "trials"
    records = []
    for idx, (c, var) in enumerate(jobs, 1):
        tdir = trials_dir / f"{c['case_id']}__{var}"
        tdir.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, "-m", "src.cgra_a1_official_runner",
            "--input-json", str(c["path"]), "--variant", var, "--model", c["model"],
            "--register-count", str(c["registers"]),
            "--max-ii", str(c["max_ii"]), "--wall-timeout", "8",
            "--ra-timeout", "2", "--seed", "20261217", "--output-dir", str(tdir),
        ]
        t0 = time.monotonic()
        try:
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=12)
            wall = round(time.monotonic() - t0, 4)
            rf = tdir / "trial_record.json"
            rec = json.loads(rf.read_text()) if rf.exists() else {}
            status = classify_trial_status(rec, p.returncode)
            records.append({
                "case": c["case_id"],
                "family": c["family"],
                "provenance": c["provenance"],
                "variant": var,
                "model": c["model"],
                "registers": c["registers"],
                "input_path": str(c["path"].relative_to(ROOT)),
                "input_sha256": _sha256_file(c["path"]),
                "canonical_topology_hash": rec.get("canonical_topology_hash"),
                "raw_command": cmd,
                "status": status,
                "minimum_ii": rec.get("minimum_ii"),
                "verified_feasible_ii": rec.get("verified_feasible_ii"),
                "independently_certified_minimum_ii": rec.get("independently_certified_minimum_ii"),
                "independent_validation": rec.get("independent_validation"),
                "witness_artifact": rec.get("witness_artifact"),
                "witness_sha256": rec.get("witness_sha256"),
                "validator_stdout": rec.get("validator_stdout"),
                "outer_wall_s": wall,
                "inner_time_seconds": rec.get("inner_time_seconds"),
                "exit_code": p.returncode,
                "timeout_reason": rec.get("timeout_reason"),
                "stdout": p.stdout,
                "stderr": p.stderr,
            })
        except subprocess.TimeoutExpired:
            records.append({
                "case": c["case_id"],
                "family": c["family"],
                "provenance": c["provenance"],
                "variant": var,
                "model": c["model"],
                "registers": c["registers"],
                "input_path": str(c["path"].relative_to(ROOT)),
                "input_sha256": _sha256_file(c["path"]),
                "raw_command": cmd,
                "status": "OUTER_TIMEOUT",
                "minimum_ii": None,
                "independent_validation": False,
                "outer_wall_s": round(time.monotonic() - t0, 4),
                "inner_time_seconds": None,
                "exit_code": -1,
            })
        if idx % 20 == 0 or idx == len(jobs):
            print(f"[WP29] {idx}/{len(jobs)}", flush=True)

    by_var = defaultdict(list)
    for r in records:
        by_var[r["variant"]].append(r)

    summary = {}
    for var in variants:
        items = by_var[var]
        solved = [x for x in items if x["status"] == "PROVEN_FEASIBLE" and x["independent_validation"] is True]
        inv = sum(1 for x in items if x["status"] == "PROVEN_FEASIBLE" and x["independent_validation"] is not True)
        err = sum(1 for x in items if str(x["status"]).startswith("RUNNER_ERROR_EXIT_"))
        summary[var] = {
            "solved": f"{len(solved)}/{len(items)}",
            "invalid": inv,
            "runner_errors": err,
            "median_inner_s": round(statistics.median(x["inner_time_seconds"] for x in solved if x["inner_time_seconds"] is not None), 4) if solved else None,
        }
        print(f"  {var:12s}: solved={len(solved)}/{len(items)} | inv={inv} | runner_errors={err}")

    (CAMP / "results_wp29_generalization.json").write_text(json.dumps({
        "schema_version": 1,
        "work_package": "WP29",
        "total_cases": len(cases),
        "total_trials": len(records),
        "summary": summary,
        "trials": records,
    }, indent=2) + "\n")
    print("WP29 COMPLETE")


if __name__ == "__main__":
    main()
