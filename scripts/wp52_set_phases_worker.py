"""Independent child-process worker for the WP52 separated set_phases track.

Invokes G-Lite v2 variants (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`) while
subclassing `pysat.solvers.Solver` inside the isolated `_worker` stage to
apply deterministic per-call `Solver.set_phases(...)` without modifying `src/`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import cgra_repro_runner  # noqa: E402
from src.cgra_a1_official_runner import (  # noqa: E402
    ORACLE_ROOT,
    VALIDATOR,
    _allocation_witness,
    _jsonable,
    _load_input,
    _mib,
    _minimum_ii_claims,
    _native_inputs,
    _validator_accepts,
    _write_architecture,
    canonical_topology_hash,
)

PHASE_SEEDING_MODE = "pysat_set_phases"
SET_PHASES_VARIANTS = ("dir_g_lite_v2", "dir_g_lite_v2_nostab")


def _build_seeded_phase_solver_class(base_solver_cls, seed: int, stats: dict):
    """Create a deterministic Solver subclass calling set_phases on every solve()."""

    class SeededPhaseSolver(base_solver_cls):
        def solve(self, *args, **kwargs):
            stats["sat_calls"] += 1
            call_idx = stats["sat_calls"]
            nvars = self.nof_vars()
            if nvars > 0:
                rng = random.Random(seed * 1_000_003 + call_idx)
                phases = [v if rng.random() < 0.5 else -v for v in range(1, nvars + 1)]
                self.set_phases(phases)
                stats["set_phases_invocations"] += 1
                stats["last_nvars"] = nvars
            before = self.accum_stats() or {}
            before_conflicts = int(before.get("conflicts", 0) or 0)
            before_decisions = int(before.get("decisions", 0) or 0)
            sat = super().solve(*args, **kwargs)
            after = self.accum_stats() or {}
            after_conflicts = int(after.get("conflicts", 0) or 0)
            after_decisions = int(after.get("decisions", 0) or 0)
            stats["total_conflicts"] += max(0, after_conflicts - before_conflicts)
            stats["total_decisions"] += max(0, after_decisions - before_decisions)
            return sat

    return SeededPhaseSolver


def _validate_witness(output_dir: Path, nodes, edges, links, rows, cols, args, result):
    ii = result["minimum_ii"]
    horizon = result["horizon"]
    mapping = result["mapping"]
    folded = result["folded_mapping"]
    allocation = result.get("register_allocation")
    placements = [
        {"node": node, "pe": pe, "cycle": cycle % ii, "time": cycle}
        for node, (pe, cycle) in sorted(mapping.items())
    ]
    allocation_witness = _allocation_witness(allocation)
    witness = {
        "ii": ii,
        "register_count": args.register_count if args.model == "A1" else None,
        "horizon": horizon,
        "original_horizon": horizon,
        "placements": placements,
        "absolute_time_mapping": _jsonable(mapping),
        "folded_mapping": _jsonable(folded),
        "allocation": allocation_witness,
        "register_allocation": allocation_witness,
        "metadata": {
            "model": args.model,
            "variant": args.variant,
            "solver_status": result.get("status"),
            "seed": args.seed,
            "phase_seeding_mode": PHASE_SEEDING_MODE,
        },
    }
    witness_path = output_dir / "witness.json"
    witness_path.write_text(json.dumps(witness, sort_keys=True, indent=2) + "\n")

    from src.cgra_physical_stage6 import torus_connections

    if rows == 4 and cols == 4 and links == torus_connections(4, 4):
        directory, prefix = _native_inputs(output_dir, nodes, edges, links, rows=rows, cols=cols)
        command = [
            sys.executable,
            str(VALIDATOR),
            "--architecture",
            str(directory / "architecture.json"),
            "--oracle-root",
            str(ORACLE_ROOT),
            "--model",
            args.model.lower(),
            "--max-ii",
            str(args.max_ii),
            "--witness",
            str(witness_path),
        ]
        if args.model == "A1":
            command.extend(("--registers", str(args.register_count)))
        for role in ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants"):
            command.extend(("--" + role.replace("_", "-"), str(directory / f"{prefix}_{role}")))
    else:
        val_script = (
            "import json, sys; from pathlib import Path\n"
            "sys.path.insert(0, str(Path(sys.argv[1]))); sys.path.insert(0, str(Path(sys.argv[2])))\n"
            "import strict_ra_validator as srv, stage6_validator as s6v\n"
            "assert sys.argv[3] == '--architecture'\n"
            "architecture = json.loads(Path(sys.argv[4]).read_text())\n"
            "spec = json.loads(Path(sys.argv[5]).read_text())\n"
            "assert architecture == spec['architecture']\n"
            "links = {int(k): set(v) for k, v in spec['links'].items()}\n"
            "prob = srv.ProblemSpec(nodes=list(spec['nodes']), opcodes={n: 'add' for n in spec['nodes']}, branch_nodes=[], "
            "edges=[tuple(e) for e in spec['edges']], livein_nodes=set(), liveout_nodes=set(), "
            "livein_edges=[], liveout_edges=[], constants_by_dst={}, neighbors=links)\n"
            "wit = json.loads(Path(sys.argv[6]).read_text())\n"
            "ii, mapping = srv.validate_abstract_placement(prob, wit, max_ii=int(sys.argv[7]))\n"
            "res = {'status': 'VALID_PRE_RA_WITNESS', 'ii': ii}\n"
            "if sys.argv[8] == 'A1':\n"
            "    res = {'status': 'VALID_M_ABSTRACT_RA_WITNESS', 'ii': ii, **s6v.check_allocation(prob, wit, mapping, ii, int(sys.argv[9]))}\n"
            "print(json.dumps(res, sort_keys=True))\n"
        )
        directory = _write_architecture(output_dir, links, rows, cols)
        spec_path = output_dir / "stage6_problem.json"
        spec_path.write_text(
            json.dumps(
                {
                    "nodes": nodes,
                    "edges": [list(e) for e in edges],
                    "links": {str(k): sorted(v) for k, v in links.items()},
                    "architecture": json.loads((directory / "architecture.json").read_text()),
                }
            )
        )
        command = [
            sys.executable,
            "-c",
            val_script,
            str(ORACLE_ROOT),
            str(VALIDATOR.parent),
            "--architecture",
            str(directory / "architecture.json"),
            str(spec_path),
            str(witness_path),
            str(args.max_ii),
            args.model,
            str(args.register_count),
        ]

    checked = subprocess.run(command, capture_output=True, text=True)
    valid = _validator_accepts(checked.stdout, checked.returncode, args.model, result.get("minimum_ii"))
    return witness_path, checked.returncode, checked.stdout, checked.stderr, valid


def _worker(args) -> int:
    from pysat.solvers import Solver as BaseSolver
    import src.cgra_direction_g_selective as dir_g_sel
    import src.cgra_v3_research as cgra_v3_research

    input_path = args.input_json.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    _, nodes, edges, links, rows, cols = _load_input(input_path)
    if args.model == "A1" and (args.register_count is None or args.register_count < 0):
        raise ValueError("A1 register-count must be a non-negative integer for the Stage6 validator")

    registers = args.register_count if args.model == "A1" else None
    enable_stab = None if args.variant == "dir_g_lite_v2" else False
    stats = {
        "sat_calls": 0,
        "set_phases_invocations": 0,
        "total_conflicts": 0,
        "total_decisions": 0,
        "last_nvars": 0,
    }
    seeded_solver_cls = _build_seeded_phase_solver_class(BaseSolver, args.seed, stats)

    original_solver = cgra_v3_research.Solver
    tracemalloc.start()
    started = time.perf_counter()
    try:
        cgra_v3_research.Solver = seeded_solver_cls
        result = dir_g_sel.solve_direction_g_lite_v2_min_ii(
            nodes,
            edges,
            links,
            registers,
            min_ii=1,
            max_ii=args.max_ii,
            ra_timeout_seconds=args.ra_timeout,
            enable_stab_sb=enable_stab,
        )
    finally:
        cgra_v3_research.Solver = original_solver
        elapsed = time.perf_counter() - started
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    proven = result.get("status") == "PROVEN_FEASIBLE" and result.get("mapping") is not None
    witness_path = None
    validator_code, validator_stdout, validator_stderr = None, "", ""
    valid = False
    if proven:
        witness_path, validator_code, validator_stdout, validator_stderr, valid = _validate_witness(
            output_dir, nodes, edges, links, rows, cols, args, result
        )

    solver_config = {
        "variant": args.variant,
        "model": args.model,
        "register_count": registers,
        "max_ii": args.max_ii,
        "ra_timeout_seconds": args.ra_timeout,
        "seed": args.seed,
        "phase_seeding_mode": PHASE_SEEDING_MODE,
    }
    details = {
        "search_status": result.get("status"),
        **_minimum_ii_claims(result, valid),
        "unresolved_ii": result.get("unresolved_ii"),
        "search_reason": result.get("reason"),
        "runtime_feature_trace": result.get("runtime_feature_trace"),
        "canonical_topology_hash": canonical_topology_hash(rows, cols, links),
        "inner_time_seconds": elapsed,
        "solver_seed_applied": True,
        "phase_seeding_mode": PHASE_SEEDING_MODE,
        "seed": args.seed,
        "sat_calls": stats["sat_calls"],
        "set_phases_invocations": stats["set_phases_invocations"],
        "total_conflicts": stats["total_conflicts"],
        "total_decisions": stats["total_decisions"],
        "solver_config": solver_config,
        "witness_artifact": str(witness_path) if proven else None,
        "validator_exit_code": validator_code,
        "validator_stdout": validator_stdout,
        "validator_stderr": validator_stderr,
        "independent_validation": valid,
        "python_tracemalloc_peak_bytes": peak,
    }
    (output_dir / "_worker_result.json").write_text(json.dumps(details, sort_keys=True, indent=2))
    print(json.dumps(details, sort_keys=True))
    return 0 if valid else 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-json", type=Path, required=True)
    parser.add_argument("--variant", choices=SET_PHASES_VARIANTS, required=True)
    parser.add_argument("--model", choices=("A1", "A0"), default="A1")
    parser.add_argument("--register-count", type=int, default=4)
    parser.add_argument("--max-ii", type=int, default=30)
    parser.add_argument("--wall-timeout", type=float, default=30.0)
    parser.add_argument("--ra-timeout", type=float, default=2.0)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--_worker", action="store_true", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args._worker:
        return _worker(args)

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    input_path = args.input_json.resolve()
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--_worker",
        "--input-json",
        str(input_path),
        "--variant",
        args.variant,
        "--model",
        args.model,
        "--register-count",
        str(args.register_count),
        "--max-ii",
        str(args.max_ii),
        "--wall-timeout",
        str(args.wall_timeout),
        "--ra-timeout",
        str(args.ra_timeout),
        "--seed",
        str(args.seed),
        "--output-dir",
        str(output_dir),
    ]
    tracked = cgra_repro_runner.run(
        command,
        input_path=input_path,
        architecture="input-json-architecture",
        register_count=args.register_count if args.model == "A1" else None,
        max_ii=args.max_ii,
        seed=args.seed,
        timeout_seconds=args.wall_timeout,
    )
    details_path = output_dir / "_worker_result.json"
    details = json.loads(details_path.read_text()) if details_path.exists() else {}
    witness = output_dir / "witness.json"
    validator_bytes = VALIDATOR.read_bytes()
    raw_config = {
        k: v
        for k, v in vars(args).items()
        if k not in ("input_json", "output_dir", "_worker")
    }
    execution = {
        "command": command,
        "input_sha256": tracked["input_sha256"],
        "config": raw_config,
    }
    _, _, _, links, rows, cols = _load_input(input_path)
    default_solver_config = {
        "variant": args.variant,
        "model": args.model,
        "register_count": args.register_count if args.model == "A1" else None,
        "max_ii": args.max_ii,
        "ra_timeout_seconds": args.ra_timeout,
        "seed": args.seed,
        "phase_seeding_mode": PHASE_SEEDING_MODE,
    }
    record = {
        "schema_version": 1,
        **details,
        "input_sha256": tracked["input_sha256"],
        "witness_sha256": hashlib.sha256(witness.read_bytes()).hexdigest() if witness.exists() else None,
        "execution_sha": hashlib.sha256(json.dumps(execution, sort_keys=True).encode()).hexdigest(),
        "validator_sha": hashlib.sha256(validator_bytes).hexdigest(),
        "validator_exit_code": details.get("validator_exit_code"),
        "validator_stdout": details.get("validator_stdout", ""),
        "validator_stderr": details.get("validator_stderr", ""),
        "wall_time_seconds": tracked["wall_time_seconds"],
        "canonical_topology_hash": canonical_topology_hash(rows, cols, links),
        "worker_rss_mib": _mib(tracked["worker_last_rss_bytes"]),
        "worker_peak_rss_mib": _mib(tracked["worker_peak_rss_bytes"]),
        "worker_vmhwm_mib": _mib(tracked.get("worker_vmhwm_bytes")),
        "process_tree_peak_mib": _mib(tracked["process_tree_peak_bytes"]),
        "cgroup_isolated": tracked.get("cgroup_isolated"),
        "cgroup_path": tracked.get("cgroup_path"),
        "cgroup_identity": tracked.get("cgroup_identity"),
        "cgroup_memory_max_bytes": tracked.get("cgroup_memory_max_bytes"),
        "cgroup_worker_membership_verified": tracked.get("cgroup_worker_membership_verified"),
        "cgroup_memory_peak_mib": _mib(tracked["cgroup_peak_bytes"]),
        "cgroup_peak_timestamp_utc": tracked.get("cgroup_peak_timestamp_utc"),
        "python_tracemalloc_peak_mib": _mib(details.get("python_tracemalloc_peak_bytes")),
        "exit_status": tracked["exit_status"],
        "timeout_reason": tracked["timeout_reason"],
        "full_timeout_failure_reason": (
            f"timeout={tracked['timeout_reason']}"
            if tracked["timeout_reason"]
            else f"search={details.get('search_status')} reason={details.get('search_reason')} "
            f"exit={tracked['exit_status']} validator={details.get('validator_stderr', '')}"
        ),
        "command": command,
        "raw_config": raw_config,
        # Enforced even when _worker_result.json is absent (e.g., timeout or OOM kill).
        "seed": args.seed,
        "solver_seed_applied": True,
        "phase_seeding_mode": PHASE_SEEDING_MODE,
        "sat_calls": details.get("sat_calls"),
        "set_phases_invocations": details.get("set_phases_invocations"),
        "total_conflicts": details.get("total_conflicts"),
        "total_decisions": details.get("total_decisions"),
        "solver_config": details.get("solver_config") or default_solver_config,
        "independently_certified_minimum_ii": details.get("independently_certified_minimum_ii"),
    }
    (output_dir / "trial_record.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    print(json.dumps(record, sort_keys=True))
    return 0 if details.get("independent_validation") is True and tracked["exit_status"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
