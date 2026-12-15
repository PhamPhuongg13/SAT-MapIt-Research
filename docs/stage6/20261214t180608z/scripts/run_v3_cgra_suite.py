"""Run Research V3 (v3_adaptive), Holdout, and Scalability benchmarks on Linux cgra under cgroup v2."""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
from pathlib import Path
from time import perf_counter

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, register_allocation

BENCHMARKS = (
    ("bit-count1", "BitCount/bit_count1"),
    ("reverse-bits1", "ReverseBits/ReverseBits1"),
    ("gsm1", "GSM/gsm1"),
    ("stringsearch1", "StringSearch/stringsearch1"),
    ("sha-transform1", "SHA1/sha_transform1"),
    ("sha11", "SHA2/sha11"),
)


def make_torus_links(rows: int, cols: int) -> dict[int, set[int]]:
    links: dict[int, set[int]] = {}
    for r in range(rows):
        for c in range(cols):
            pe = r * cols + c
            nbrs = {
                ((r - 1) % rows) * cols + c,
                ((r + 1) % rows) * cols + c,
                r * cols + ((c - 1) % cols),
                r * cols + ((c + 1) % cols),
            }
            nbrs.discard(pe)
            links[pe] = nbrs
    return links


def read_cgroup_peak_mib() -> float | None:
    try:
        cg_rel = Path("/proc/self/cgroup").read_text().strip().split(":")[-1].lstrip("/")
        for candidate in (
            Path("/sys/fs/cgroup") / cg_rel / "memory.peak",
            Path("/sys/fs/cgroup") / cg_rel / "memory.max_usage_in_bytes",
        ):
            if candidate.exists():
                return round(int(candidate.read_text().strip()) / (1024 * 1024), 2)
    except Exception:
        pass
    return None


def make_holdout_dfg(kind: str, seed: int = 20261215):
    rng = random.Random(seed)
    if kind == "holdout_sparse_14":
        n = 14
        nodes = tuple(f"h{i}" for i in range(n))
        edges = [(f"h{i}", f"h{i+1}", 0) for i in range(n - 1)]
        edges.append(("h3", "h0", 1))
        edges.append(("h10", "h7", 1))
        return nodes, tuple(edges), make_torus_links(4, 4), 4, 10
    if kind == "holdout_dense_rec_10":
        n = 10
        nodes = tuple(f"h{i}" for i in range(n))
        edges = [(f"h{i}", f"h{i+1}", 0) for i in range(n - 1)]
        edges += [("h2", "h0", 1), ("h5", "h3", 1), ("h8", "h6", 1), ("h0", "h2", 0), ("h3", "h5", 0)]
        return nodes, tuple(edges), make_torus_links(4, 4), 4, 10
    if kind == "holdout_high_ra_8":
        n = 8
        nodes = tuple(f"h{i}" for i in range(n))
        edges = [(f"h{i}", f"h{i+1}", 0) for i in range(n - 1)]
        edges += [("h0", "h3", 0), ("h0", "h4", 0), ("h1", "h4", 0), ("h2", "h5", 0)]
        return nodes, tuple(edges), make_torus_links(2, 2), 1, 10
    if kind == "holdout_long_pres_14":
        n = 14
        nodes = tuple(f"h{i}" for i in range(n))
        edges = [(f"h{i}", f"h{i+1}", 0) for i in range(n - 1)]
        edges += [("h0", "h4", 0), ("h1", "h5", 0), ("h2", "h6", 0), ("h4", "h1", 1)]
        return nodes, tuple(edges), make_torus_links(4, 4), 4, 10
    if kind == "holdout_disconnected_12":
        nodes = tuple(f"h{i}" for i in range(12))
        edges = [(f"h{i}", f"h{i+1}", 0) for i in range(5)] + [(f"h{i}", f"h{i+1}", 0) for i in range(6, 11)]
        edges += [("h2", "h0", 1), ("h9", "h7", 1)]
        return nodes, tuple(edges), make_torus_links(4, 4), 4, 10
    # holdout_bottleneck_unsat_6 on 2x2 with tight recurrence
    nodes = tuple(f"h{i}" for i in range(6))
    edges = [(f"h{i}", f"h{i+1}", 0) for i in range(5)] + [("h5", "h0", 1)]
    return nodes, tuple(edges), make_torus_links(2, 2), 4, 4


def make_scalability_dfg(num_nodes: int, seed: int = 99):
    rng = random.Random(seed + num_nodes)
    nodes = tuple(f"s{i}" for i in range(num_nodes))
    edges = [(f"s{i}", f"s{i+1}", 0) for i in range(num_nodes - 1)]
    seen = set(edges)
    for _ in range(num_nodes):
        u = rng.randrange(0, num_nodes - 2)
        v = rng.randrange(u + 2, min(num_nodes, u + 5))
        e = (f"s{u}", f"s{v}", 0)
        if e not in seen:
            edges.append(e)
            seen.add(e)
    edges.append(("s2", "s0", 1))
    if num_nodes >= 12:
        edges.append(("s8", "s5", 1))
    return nodes, tuple(edges), make_torus_links(4, 4), 4, 12


def run_single(args):
    links = make_torus_links(4, 4)
    if args.suite == "v3_prod":
        prefix = Path(args.benchmarks_root) / dict(BENCHMARKS)[args.bench]
        nodes = tuple(line.split()[0] for line in Path(f"{prefix}_nodes").read_text().splitlines() if line.strip())
        records = [line.split() for line in Path(f"{prefix}_edges").read_text().splitlines() if line.strip()]
        edges = tuple((r[0], r[1], int(r[2])) for r in records)
        reg = args.registers
        max_ii = 12
    elif args.suite == "holdout":
        nodes, edges, links, reg, max_ii = make_holdout_dfg(args.bench)
    else:
        nodes, edges, links, reg, max_ii = make_scalability_dfg(int(args.bench))

    kwargs = {"min_ii": 1, "max_ii": max_ii}
    if args.variant == "v2_all_like":
        kwargs["use_hall_check"] = False
        kwargs["cegar_lit_threshold"] = 10**12
    elif args.variant == "v2_cegar_like":
        kwargs["use_hall_check"] = False
        kwargs["cegar_lit_threshold"] = 0

    t0 = perf_counter()
    res = solve_v3_adaptive_min_ii(nodes, edges, links, register_count=reg, **kwargs)
    wall_s = round(perf_counter() - t0, 6)
    peak_mib = read_cgroup_peak_mib()

    val_ok = None
    if res["status"] == STATUS_PROVEN_FEASIBLE and res["mapping"] is not None:
        ok, _ = validate_mapping(nodes, edges, links, res["minimum_ii"], res["mapping"])
        val_ok = ok
        if reg is not None and ok:
            ra = res.get("register_allocation")
            val_ok = bool(ra and ra.get("status") == STATUS_PROVEN_FEASIBLE)

    payload = {
        "suite": args.suite,
        "bench": args.bench,
        "model": args.model,
        "registers": reg,
        "variant": args.variant,
        "status": res["status"],
        "minimum_ii": res.get("minimum_ii"),
        "certified_lb": res.get("certified_lb"),
        "wall_s": wall_s,
        "cgroup_peak_mib": peak_mib,
        "validator_ok": val_ok,
        "trace": res.get("runtime_feature_trace"),
    }
    print(json.dumps(payload))


def orchestrate(args):
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for bench, _ in BENCHMARKS:
        for model, reg in (("a0", "none"), ("a1", "4"), ("a1", "10")):
            jobs.append(("v3_prod", bench, model, reg, "v3_adaptive"))
    for hkind in (
        "holdout_sparse_14",
        "holdout_dense_rec_10",
        "holdout_high_ra_8",
        "holdout_long_pres_14",
        "holdout_disconnected_12",
        "holdout_bottleneck_unsat_6",
    ):
        for var in ("v3_adaptive", "v2_all_like", "v2_cegar_like"):
            jobs.append(("holdout", hkind, "a1", "auto", var))
    for sz in (8, 12, 16, 20, 24):
        for var in ("v3_adaptive", "v2_all_like", "v2_cegar_like"):
            jobs.append(("scalability", str(sz), "a1", "4", var))

    results = []
    for suite, bench, model, reg, var in jobs:
        cmd = [
            "systemd-run", "--user", "--scope", "-q",
            "-p", "MemoryMax=8192M", "-p", "MemorySwapMax=0",
            "taskset", "-c", "0",
            args.python, "-B", __file__,
            "--single", "--suite", suite, "--bench", bench,
            "--model", model, "--variant", var,
            "--benchmarks-root", args.benchmarks_root,
        ]
        if reg not in ("none", "auto"):
            cmd += ["--registers", reg]
        env = dict(os.environ)
        env["PYTHONPATH"] = f"{REPO_ROOT}:{args.extra_python_root}"
        t_lim = 120 if suite == "v3_prod" else 60
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=t_lim)
            if proc.returncode != 0:
                results.append({"suite": suite, "bench": bench, "model": model, "registers": reg, "variant": var, "status": "ERROR", "stderr": proc.stderr[-300:]})
            else:
                last_line = [ln for ln in proc.stdout.strip().splitlines() if ln.startswith("{")][-1]
                results.append(json.loads(last_line))
        except subprocess.TimeoutExpired:
            results.append({"suite": suite, "bench": bench, "model": model, "registers": reg, "variant": var, "status": "TIMEOUT", "wall_s": float(t_lim)})
        (out_dir / "v3_cgra_suite_results.json").write_text(json.dumps(results, indent=2) + "\n")

    out_json = out_dir / "v3_cgra_suite_results.json"
    out_json.write_text(json.dumps(results, indent=2) + "\n")
    print(f"Completed {len(results)} V3 cgroup v2 runs -> {out_json}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--single", action="store_true")
    p.add_argument("--suite", default="v3_prod")
    p.add_argument("--bench", default="bit-count1")
    p.add_argument("--model", default="a0")
    p.add_argument("--registers", type=int, default=None)
    p.add_argument("--variant", default="v3_adaptive")
    p.add_argument("--benchmarks-root", default="/home/phamvuphuong2008/CGRA-Research/references/stage6-original-pin/benchmarks")
    p.add_argument("--extra-python-root", default="/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages")
    p.add_argument("--python", default="/usr/bin/python3.10")
    p.add_argument("--out-dir", default="/home/phamvuphuong2008/CGRA-Research/results/v3-suite")
    args = p.parse_args()
    if args.single:
        run_single(args)
    else:
        orchestrate(args)


if __name__ == "__main__":
    main()
