"""WP32: Generalization recovery across 30 cases (120 trials) with WP31 fixed runner."""

import hashlib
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

from scripts.run_bt_wp06_benchmark import author_kernel
from src.cgra_a1_official_runner import classify_trial_status
from src.cgra_physical_stage6 import torus_connections


def _mesh_connections(rows: int, cols: int) -> dict[int, set[int]]:
    links = {r * cols + c: set() for r in range(rows) for c in range(cols)}
    for r in range(rows):
        for c in range(cols):
            pe = r * cols + c
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    links[pe].add(nr * cols + nc)
    return links


def _king_connections(rows: int, cols: int) -> dict[int, set[int]]:
    links = {r * cols + c: set() for r in range(rows) for c in range(cols)}
    for r in range(rows):
        for c in range(cols):
            pe = r * cols + c
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols:
                        links[pe].add(nr * cols + nc)
    return links

CAMP = ROOT / "docs/wp31_research_campaign/20261217t1025z"
OUT_ROOT = CAMP / "wp32_generalization"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _arch_payload(name: str, rows: int, cols: int, links: dict[int, set[int]]):
    return {
        "name": name,
        "rows": rows,
        "cols": cols,
        "connections": {str(pe): sorted(ns) for pe, ns in sorted(links.items())},
    }


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    inputs_dir = OUT_ROOT / "inputs"
    inputs_dir.mkdir(exist_ok=True)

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

    # WP32 additional adversarial cases covering directed asymmetric topology, mesh/king/torus, R=0/1/2/10, loop-carried & relabeled
    extra_specs = [
        (
            "wp32_directed_asym_2x2_R2",
            "WP32_directed_asymmetric",
            "WP32 directed asymmetric 2x2 topology with R=2",
            list(range(6)),
            [[0, 1, 0], [1, 2, 0], [2, 3, 0], [3, 4, 0], [4, 5, 0], [0, 3, 0], [5, 0, 1]],
            _arch_payload("dir_asym_2x2", 2, 2, {0: {1, 2}, 1: {2}, 2: {3}, 3: {0}}),
            "A1",
            2,
            12,
        ),
        (
            "wp32_mesh_3x3_self_rec_R0",
            "WP32_mesh_self_recurrence",
            "WP32 3x3 mesh with self-recurrence and loop-carried edges under R=0",
            list(range(8)),
            [[0, 0, 1], [0, 1, 0], [1, 2, 0], [2, 3, 1], [3, 4, 0], [4, 5, 0], [5, 6, 0], [6, 7, 0], [7, 0, 1]],
            _arch_payload("mesh_3x3", 3, 3, _mesh_connections(3, 3)),
            "A1",
            0,
            12,
        ),
        (
            "wp32_king_3x3_loop_carried_R1",
            "WP32_king_loop_carried",
            "WP32 3x3 king with loop-carried dependencies under R=1",
            list(range(10)),
            [[0, 1, 0], [1, 2, 0], [2, 0, 1], [0, 3, 0], [3, 4, 0], [4, 5, 1], [5, 3, 0], [0, 6, 0], [6, 7, 0], [7, 8, 0], [8, 9, 0]],
            _arch_payload("king_3x3", 3, 3, _king_connections(3, 3)),
            "A1",
            1,
            12,
        ),
        (
            "wp32_torus_4x4_shared_R10",
            "WP32_shared_consumer_R10",
            "WP32 shared consumer 14-node on 4x4 torus under R=10",
            list(range(14)),
            [[0, i, 0] for i in range(1, 7)] + [[i, 13, 0] for i in range(1, 7)] + [[7, i, 0] for i in range(8, 13)],
            _arch_payload("torus_4x4", 4, 4, torus_connections(4, 4)),
            "A1",
            10,
            12,
        ),
        (
            "wp32_relabeled_star_R2",
            "WP32_relabeled_star_R2",
            "WP32 relabeled pure star on 2x2 torus under R=2",
            [10, 20, 30, 40, 50, 60],
            [[40, 10, 0], [40, 20, 0], [40, 30, 0], [40, 50, 0], [40, 60, 0]],
            _arch_payload("torus_2x2", 2, 2, torus_connections(2, 2)),
            "A1",
            2,
            12,
        ),
    ]
    for cid, fam, prov, nodes, edges, arch, model, regs, max_ii in extra_specs:
        ep = inputs_dir / f"{cid}.json"
        ep.write_text(json.dumps({
            "case_id": cid,
            "family": fam,
            "nodes": nodes,
            "edges": edges,
            "architecture": arch,
            "model": model,
            "register_count": regs,
        }, indent=2) + "\n")
        cases.append({
            "case_id": cid,
            "family": fam,
            "provenance": prov,
            "path": ep,
            "model": model,
            "registers": regs,
            "max_ii": max_ii,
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
            (tdir / "runner_stdout.log").write_text(p.stdout)
            (tdir / "runner_stderr.log").write_text(p.stderr)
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
                "timeout_reason": rec.get("timeout_reason"),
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
                "timeout_reason": "SUBPROCESS_TIMEOUT",
                "minimum_ii": None,
                "verified_feasible_ii": None,
                "independently_certified_minimum_ii": None,
                "independent_validation": False,
                "outer_wall_s": round(time.monotonic() - t0, 4),
                "inner_time_seconds": None,
                "exit_code": -1,
            })
        if idx % 20 == 0 or idx == len(jobs):
            print(f"[WP32] {idx}/{len(jobs)}", flush=True)

    by_var = defaultdict(list)
    for r in records:
        by_var[r["variant"]].append(r)

    summary = {}
    status_counts = Counter(r["status"] for r in records)
    for var in variants:
        items = by_var[var]
        solved = [x for x in items if x["status"] == "PROVEN_FEASIBLE" and x["independent_validation"] is True]
        inv = sum(1 for x in items if x["status"] == "PROVEN_FEASIBLE" and x["independent_validation"] is not True)
        err = sum(1 for x in items if str(x["status"]).startswith("RUNNER_ERROR_EXIT_"))
        summary[var] = {
            "solved": f"{len(solved)}/{len(items)}",
            "invalid": inv,
            "runner_errors": err,
            "status_counts": dict(Counter(x["status"] for x in items)),
            "median_inner_s": round(statistics.median(x["inner_time_seconds"] for x in solved if x["inner_time_seconds"] is not None), 4) if solved else None,
        }
        print(f"  {var:12s}: solved={len(solved)}/{len(items)} | inv={inv} | runner_errors={err}")

    (CAMP / "results_wp32_generalization.json").write_text(json.dumps({
        "schema_version": 1,
        "work_package": "WP32",
        "total_cases": len(cases),
        "total_trials": len(records),
        "status_counts": dict(status_counts),
        "summary": summary,
        "trials": records,
    }, indent=2) + "\n")
    print("WP32 COMPLETE:", dict(status_counts))


if __name__ == "__main__":
    main()
