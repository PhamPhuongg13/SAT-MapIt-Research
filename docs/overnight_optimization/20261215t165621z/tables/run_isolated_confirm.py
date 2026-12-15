#!/usr/bin/env python3
"""Run each SHA11 A0/A1 confirmation trial in its own process."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
from time import perf_counter
import tracemalloc

ROOT = Path(__file__).resolve().parents[4]
SUPERVISOR = ROOT / "docs/overnight/supervisor"
REMEDIATION = ROOT / "docs/overnight/independent_review/remediation"
TABLES = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(REMEDIATION)]


def _current_git_sha():
    return subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
    ).strip()


def _cgroup_peak_bytes():
    # Only report memory.peak if the current process is in a dedicated per-trial cgroup.
    try:
        rel = next(
            line.split(":", 2)[2]
            for line in Path("/proc/self/cgroup").read_text().splitlines()
            if line.startswith("0::")
        )
        if "isolated_trial_" not in rel:
            return None
        peak = Path("/sys/fs/cgroup", rel.lstrip("/"), "memory.peak")
        return int(peak.read_text()) if peak.is_file() else None
    except (OSError, StopIteration, ValueError):
        return None


def _run_worker(input_dir, variant, model, registers, output_dir):
    import pysat
    from src import cgra_v3_research as v3
    from src.cgra_compact_o456 import solve_compact_min_ii
    from src.cgra_o6_progressive import solve_o6_progressive_min_ii
    from src.cgra_portfolio_marathon import solve_portfolio_min_ii
    from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
    from run_o456_bench import load

    nodes, edges, links = load("sha11", input_dir)
    reg_count = registers if model == "a1" else None
    tracemalloc.start()
    start = perf_counter()
    if variant == "o0":
        solve = lambda: v3.solve_v3_adaptive_min_ii(
            nodes, edges, links, reg_count, max_ii=12, policy_override="always_eager")
    elif variant == "o6":
        solve = lambda: solve_compact_min_ii(nodes, edges, links, reg_count, max_ii=12, variant="O6")
    elif variant == "o6_prog":
        solve = lambda: solve_o6_progressive_min_ii(
            nodes, edges, links, reg_count, max_ii=12, policy="conflict_budget")
    elif variant == "o19_o6prog":
        solve = lambda: solve_portfolio_min_ii(
            nodes, edges, links, reg_count, max_ii=12, max_temporal_checks=4, fallback="o6_prog")
    else:
        solve = lambda: solve_progressive_min_ii(nodes, edges, links, reg_count, max_ii=12,
                                                  promotion="threshold")
    inner_start = perf_counter()
    result = solve()
    inner_s = perf_counter() - inner_start
    output_dir.mkdir(parents=True, exist_ok=True)
    validation_inputs = output_dir / "inputs"
    validation_inputs.mkdir(exist_ok=True)
    for source in input_dir.glob("sha11_*"):
        if source.is_file():
            shutil.copy2(source, validation_inputs / source.name)
    (validation_inputs / "architecture.json").write_text(json.dumps({
        "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
        "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1,
        "edge_latency_cycles": 1, "same_pe_storage": "abstract_unbounded",
        "read_before_write": True,
    }, indent=2) + "\n")
    witness_path = output_dir / "witness.json"
    validation = None
    if result.get("status") == "PROVEN_FEASIBLE":
        ii = result["minimum_ii"]
        mapping = result["mapping"]
        witness = {
            "ii": ii,
            "placements": [{"node": int(node), "pe": int(pe), "cycle": int(time % ii), "time": int(time)}
                           for node, (pe, time) in mapping.items()],
        }
        if model == "a1":
            sys.path.insert(0, str(SUPERVISOR))
            from stage6_v2_adapter import _format_a1_witness

            horizon = result.get("horizon") or (max(time for _, time in mapping.values()) + 1)
            folded = result.get("folded_mapping") if result.get("horizon") else {
                node: [pe, (time - horizon) % ii, (horizon - 1 - time) // ii]
                for node, (pe, time) in mapping.items()
            }
            witness = _format_a1_witness(
                ii, reg_count, horizon, mapping, folded, result["register_allocation"]
            )
        witness_path.write_text(json.dumps(witness, indent=2) + "\n")
        roles = ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants")
        command = [sys.executable, str(SUPERVISOR / "stage6_validator.py"),
                   "--architecture", str(validation_inputs / "architecture.json"),
                   "--oracle-root", str(REMEDIATION), "--model", model, "--max-ii", "12",
                   "--witness", str(witness_path)]
        for role in roles:
            command.extend(("--" + role.replace("_", "-"), str(validation_inputs / f"sha11_{role}")))
        if model == "a1":
            command.extend(("--registers", str(reg_count)))
        checked = subprocess.run(command, capture_output=True, text=True)
        if checked.returncode:
            raise RuntimeError(f"stage6_validator rejected witness: {checked.stderr.strip()}")
        validation = json.loads(checked.stdout)
        (output_dir / "validator.json").write_text(json.dumps(validation, indent=2) + "\n")
    _, trace_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rss_mib = rss / (2**20 if sys.platform == "darwin" else 1024)
    inputs = {p.name: sha256(p.read_bytes()).hexdigest()
              for p in sorted(input_dir.glob("sha11_*")) if p.is_file()}
    row = {
        "case": "sha11", "variant": variant, "model": model, "registers": reg_count,
        "status": result.get("status"), "ii": result.get("minimum_ii"),
        "inner_s": round(inner_s, 6), "wall_s": round(perf_counter() - start, 6),
        "ru_maxrss_raw": rss, "peak_rss_mib": round(rss_mib, 3),
        "tracemalloc_peak_mib": round(trace_peak / 2**20, 3),
        "cgroup_memory_peak_bytes": _cgroup_peak_bytes(),
        "validator": validation, "witness": str(witness_path) if validation else None,
        "input_sha256": inputs, "pinned_sha": _current_git_sha(), "git_sha": _current_git_sha(),
        "python": platform.python_version(), "platform": platform.platform(),
        "pysat": pysat.__version__, "solver_backend": "Glucose3",
    }
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--out", type=Path, default=TABLES / "isolated_trials")
    parser.add_argument("--worker", nargs=3, metavar=("VARIANT", "MODEL", "REGISTERS"))
    args = parser.parse_args()
    if args.worker:
        variant, model, registers = args.worker
        print(json.dumps(_run_worker(args.sha11_dir, variant, model,
                                     int(registers) if model == "a1" else None, args.out)))
        return

    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for model, registers in (("a0", 0), ("a1", 4)):
        for variant in ("o0", "o6", "o6_prog", "o9", "o19_o6prog"):
            trial_dir = args.out / f"sha11_{model}_{variant}"
            command = [sys.executable, str(Path(__file__).resolve()), str(args.sha11_dir),
                       "--out", str(trial_dir), "--worker", variant, model, str(registers)]
            started = perf_counter()
            completed = subprocess.run(command, capture_output=True, text=True)
            if completed.returncode:
                row = {"case": "sha11", "variant": variant, "model": model,
                       "status": "WORKER_ERROR", "error": completed.stderr[-2000:],
                       "wall_s": round(perf_counter() - started, 6)}
            else:
                row = json.loads(completed.stdout.splitlines()[-1])
                row["process_wall_s"] = round(perf_counter() - started, 6)
            rows.append(row)
            (args.out / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
            print(model, variant, row["status"], row.get("ii"), flush=True)


if __name__ == "__main__":
    main()
