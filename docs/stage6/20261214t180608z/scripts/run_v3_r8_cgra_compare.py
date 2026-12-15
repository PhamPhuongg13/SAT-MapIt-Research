"""Run targeted R8 (v3_interval) vs v3_eager vs v3_lazy vs v3_adaptive on cgra using stage6_v3_adapter + stage6_validator."""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

REPO_ROOT = Path(__file__).resolve().parents[4]
SUP_DIR = REPO_ROOT / "docs/overnight/supervisor"
ORACLE_ROOT = REPO_ROOT / "docs/overnight/independent_review/remediation"
ARCH_PATH = Path("/home/phamvuphuong2008/CGRA-Research/staging/agy-overnight-20261214/docs/overnight/g3/architecture.json")
BENCH_ROOT = Path("/home/phamvuphuong2008/CGRA-Research/references/stage6-original-pin/benchmarks")
EXTRA_PY = "/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages"


def _write_synthetic_files(d: Path, prefix: str, nodes: tuple[str, ...], edges: tuple[tuple[str, str, int], ...]):
    (d / f"{prefix}_nodes").write_text("".join(f"{n} add 0 0 -1 0\n" for n in nodes))
    (d / f"{prefix}_edges").write_text("".join(f"{u} {v} {dist} 1\n" for u, v, dist in edges))
    for role in ("liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants"):
        (d / f"{prefix}_{role}").write_text("")


def _run_one(work: Path, case_name: str, model: str, regs: int | None, variant: str, prefix_dir: Path, prefix: str, max_ii: int, timeout_s: int):
    trial_dir = work / f"{case_name}-{model}-r{regs or 0}-{variant}"
    trial_dir.mkdir(parents=True, exist_ok=True)
    roles = ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants")
    common = [
        "--architecture", str(ARCH_PATH),
        "--oracle-root", str(ORACLE_ROOT),
        "--model", model,
        "--max-ii", str(max_ii),
    ]
    if regs is not None:
        common += ["--registers", str(regs)]
    for role in roles:
        common += ["--" + role.replace("_", "-"), str(prefix_dir / f"{prefix}_{role}")]

    adapter_cmd = [
        "systemd-run", "--user", "--scope", "-q",
        "-p", "MemoryMax=8192M", "-p", "MemorySwapMax=0",
        "taskset", "-c", "0",
        "/usr/bin/python3.10", "-B", str(SUP_DIR / "stage6_v3_adapter.py"),
        *common,
        "--mapper-root", str(REPO_ROOT),
        "--dependency-root", EXTRA_PY,
        "--trial-id", trial_dir.name,
        "--variant", variant,
    ]
    if regs is not None:
        adapter_cmd += ["--ra-timeout", "25.0"]

    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO_ROOT}:{SUP_DIR}:{EXTRA_PY}"
    t0 = perf_counter()
    try:
        proc = subprocess.run(adapter_cmd, cwd=trial_dir, env=env, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return {"case": case_name, "model": model, "registers": regs, "variant": variant, "status": "TIMEOUT", "wall_s": float(timeout_s), "validator_status": "NOT_EVALUATED"}
    wall_s = round(perf_counter() - t0, 6)
    if proc.returncode != 0:
        return {"case": case_name, "model": model, "registers": regs, "variant": variant, "status": "ERROR", "wall_s": wall_s, "stderr": proc.stderr[-300:], "validator_status": "NOT_EVALUATED"}

    rep = json.loads((trial_dir / "adapter-result.json").read_text())
    val_status = "NOT_EVALUATED"
    val_ii = None
    wit_path = trial_dir / "placement-witness.json"
    if rep.get("status") == "MAPPED" and wit_path.exists():
        vproc = subprocess.run(
            ["/usr/bin/python3.10", "-B", str(SUP_DIR / "stage6_validator.py"), *common, "--witness", str(wit_path)],
            env=env, capture_output=True, text=True, timeout=30,
        )
        if vproc.returncode == 0:
            vjson = json.loads(vproc.stdout)
            val_status = vjson.get("status", "UNKNOWN")
            val_ii = vjson.get("ii")
        else:
            val_status = "INVALID_WITNESS"

    return {
        "case": case_name,
        "model": model,
        "registers": regs,
        "variant": variant,
        "status": rep.get("status"),
        "ii": rep.get("ii"),
        "validated_ii": val_ii,
        "validator_status": val_status,
        "wall_s": wall_s,
        "inner_elapsed_s": rep.get("inner_elapsed_s"),
        "measurement_scope": rep.get("measurement_scope"),
        "runtime_feature_trace": rep.get("runtime_feature_trace"),
    }


def main():
    out_dir = Path("/home/phamvuphuong2008/CGRA-Research/results/v3-r8-compare")
    out_dir.mkdir(parents=True, exist_ok=True)
    variants = ("v3_eager", "v3_interval", "v3_lazy", "v3_adaptive")
    results = []

    with tempfile.TemporaryDirectory() as td:
        syn_dir = Path(td)
        # long_preservation_16 (numeric node IDs for strict_ra_validator)
        n_lp = tuple(str(i) for i in range(16))
        e_lp = tuple([(str(i), str(i + 1), 0) for i in range(15)] + [("0", "5", 0), ("1", "6", 0), ("2", "7", 0), ("5", "0", 1), ("10", "6", 1)])
        _write_synthetic_files(syn_dir, "long_pres16", n_lp, e_lp)

        # scalability_24
        rng = random.Random(99 + 24)
        n24 = tuple(str(i) for i in range(24))
        e24 = [(str(i), str(i + 1), 0) for i in range(23)]
        seen = set(e24)
        for _ in range(24):
            u = rng.randrange(0, 22)
            v = rng.randrange(u + 2, min(24, u + 5))
            e = (str(u), str(v), 0)
            if e not in seen:
                e24.append(e)
                seen.add(e)
        e24.extend([("2", "0", 1), ("8", "5", 1)])
        _write_synthetic_files(syn_dir, "scale24", n24, tuple(e24))

        jobs = []
        for model, regs in (("a0", None), ("a1", 4), ("a1", 10)):
            for var in variants:
                jobs.append(("sha11", model, regs, var, BENCH_ROOT / "SHA2", "sha11", 12, 60))
        for var in variants:
            jobs.append(("long_pres_16", "a1", 4, var, syn_dir, "long_pres16", 10, 60))
        for var in variants:
            jobs.append(("scale_24", "a1", 4, var, syn_dir, "scale24", 12, 90))

        for case_name, model, regs, var, pdir, pfx, max_ii, to_s in jobs:
            res = _run_one(out_dir, case_name, model, regs, var, pdir, pfx, max_ii, to_s)
            results.append(res)
            (out_dir / "v3_r8_cgra_results.json").write_text(json.dumps(results, indent=2) + "\n")

    print(f"Completed {len(results)} R8/V3 cgroup v2 comparison runs.")


if __name__ == "__main__":
    main()
