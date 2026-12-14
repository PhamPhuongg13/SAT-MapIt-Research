"""Single-case Stage 6 A1 diagnostic with atomic result and full RA witness."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import tempfile
from time import perf_counter

from b05_pilot import BENCHMARKS, PIN, official_graphs
from src.cgra_min_ii_verified import solve_minimum_ii
from src.fixed_ii_reference import validate_mapping


VARIANTS = {
    "v1": ("v1", "v1"),
    "c03": ("offset", "v1"),
    "d12": ("v1", "support"),
    "combined": ("offset", "support"),
    "legacy": ("legacy", "v1"),
    "adaptive": ("adaptive", "adaptive"),
}


def torus_links():
    return {
        4 * row + col: {4 * ((row + dr) % 4) + (col + dc) % 4
                        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        for row in range(4) for col in range(4)
    }


def atomic_json(path, value):
    """Publish one terminal JSON result and fsync the destination directory."""
    descriptor, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as output:
            json.dump(value, output, indent=2, allow_nan=False)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(tmp, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(tmp).unlink(missing_ok=True)


def serialize_witness(result, register_count):
    """Preserve every A1 allocator evidence field with reversible edge keys."""
    assignment = result["register_allocation"]
    return {
        "ii": result["minimum_ii"],
        "register_count": register_count,
        "placements": result["mapping"],
        "folded_placements": result["folded_mapping"],
        "allocation": {
            **{key: value for key, value in assignment.items() if key not in ("graphs", "assignments")},
            "graphs": {pe: {node: sorted(neighbors) for node, neighbors in graph.items()}
                       for pe, graph in assignment["graphs"].items()},
            "assignments": [{"edge": edge, **data} for edge, data in assignment["assignments"].items()],
        },
    }


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("graph", choices=tuple(dict(BENCHMARKS)))
    parser.add_argument("variant", choices=tuple(VARIANTS))
    parser.add_argument("--registers", type=int, default=4)
    parser.add_argument("--max-ii", type=int, default=4)
    parser.add_argument("--ra-timeout", type=float, default=15.0)
    parser.add_argument("--propagation", default="none", choices=("none", "occupancy", "arc_once", "arc", "combined"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("result already exists; use a new run ID/output")
    nodes, edges = {name: (nodes, edges) for name, nodes, edges in official_graphs(args.original)}[args.graph]
    links = torus_links()
    domain, c3 = VARIANTS[args.variant]
    repo = Path(__file__).resolve().parents[4]
    git_sha = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
    prefix = args.original / "benchmarks" / dict(BENCHMARKS)[args.graph]
    raw_hashes = {role: hashlib.sha256(Path(f"{prefix}_{role}").read_bytes()).hexdigest()
                  for role in ("nodes", "edges")}
    started = utc_now()
    start = perf_counter()
    result = solve_minimum_ii(
        nodes, edges, links, args.registers, max_II=args.max_ii, ra_timeout_seconds=args.ra_timeout,
        domain_policy=domain, c3_encoding=c3, propagation=args.propagation,
    )
    elapsed = perf_counter() - start
    witness = None
    if result["mapping"] is not None:
        if not validate_mapping(nodes, edges, links, result["minimum_ii"], result["mapping"])[0]:
            raise AssertionError("returned mapping rejected by absolute-time oracle")
        witness = serialize_witness(result, args.registers)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    platform_type = platform.system()
    result = {
        **{key: value for key, value in result.items()
           if key not in ("mapping", "folded_mapping", "register_allocation", "per_ii_results")},
        "per_ii_results": {
            ii: {key: value for key, value in fixed.items()
                 if key not in ("mapping", "folded_mapping", "register_allocation")}
            for ii, fixed in result["per_ii_results"].items()
        },
        "witness": witness,
        "graph": args.graph,
        "raw_input_sha256": raw_hashes,
        "original_revision": PIN,
        "candidate_revision": git_sha,
        "variant": args.variant,
        "domain_policy": domain,
        "c3_encoding": c3,
        "propagation": args.propagation,
        "solver": "g3",
        "architecture": "4x4_torus",
        "contract": "A1_M_abstract",
        "measurement_scope": "diagnostic_end_to_end_solve_minimum_ii",
        "start_utc": started,
        "end_utc": utc_now(),
        "observed_wall_s": elapsed,
        "peak_rss_bytes": rss * (1024 if platform_type == "Linux" else 1),
        "platform": platform_type,
        "cpu_affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
    }
    atomic_json(args.output, result)
    print(f"{result['status']} {args.output}")


if __name__ == "__main__":
    main()
