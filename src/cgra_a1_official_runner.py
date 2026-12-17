"""Reproducible A1/A0 minimum-II runner with independent Stage6 validation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import tracemalloc

from src import cgra_repro_runner


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "docs/overnight/supervisor/stage6_validator.py"
ORACLE_ROOT = ROOT / "docs/overnight/independent_review/remediation"
ARCHITECTURE = {
    "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
    "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1,
    "edge_latency_cycles": 1, "same_pe_storage": "abstract_unbounded",
    "read_before_write": True,
}
VARIANTS = ("o0", "o6", "o6_prog", "o9", "exact_temporal_o6", "adaptive",
            "exact_temporal_only", "exact_temporal_o6_prog", "skip_aware",
            "o6_b3p", "o6_b3p_b2", "o6_b3p_a2", "night_unified", "direction_e",
            "o6_sb_twin", "o6_sb_stab", "o6_sb", "o6_b2_sb", "dir_i",
            "dir_g", "dir_g_bbound_sbtwin", "dir_g_selb_sbtwin",
            "o6_h2_anon", "o6_h3_quotient", "o6_h4a", "o6_h4b", "o6_h4ab",
            "o6_aut_sb", "o6_b_pure_star", "dir_g_lite", "dir_g_lite_v2",
            "dir_g_lite_v2_nostab", "dir_g_bound_sbtwin")
CUSTOM_VARIANTS = {}


def register_variant(name, solver):
    """Register a WP-specific handler using the _solve argument signature."""
    if not name or name in VARIANTS:
        raise ValueError(f"invalid or existing variant: {name!r}")
    CUSTOM_VARIANTS[name] = solver


def canonical_topology_hash(rows, cols, links):
    topology = {"rows": int(rows), "cols": int(cols), "connections": {
        str(pe): sorted(map(int, neighbors)) for pe, neighbors in sorted(links.items())}}
    encoded = json.dumps(topology, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _jsonable(value):
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, set):
        return [_jsonable(item) for item in sorted(value, key=str)]
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    return value


def _allocation_witness(allocation):
    if allocation is None:
        return None
    return {
        **{key: _jsonable(value) for key, value in allocation.items()
           if key not in {"graphs", "assignments", "kernel"}},
        "graphs": {str(pe): {str(node): sorted(neighbors, key=lambda n: (0, n) if isinstance(n, int) else (1, str(n))) for node, neighbors in graph.items()}
                   for pe, graph in allocation["graphs"].items()},
        "assignments": [{"edge": list(edge), **_jsonable(data)}
                        for edge, data in allocation["assignments"].items()],
        "allocation": {str(pe): _jsonable(colors) for pe, colors in allocation["allocation"].items()},
        "outregs": _jsonable(allocation["outregs"]),
        "live_ranges": _jsonable(allocation["live_ranges"]),
    }


def _minimum_ii_claims(result, independently_validated):
    reported = result.get("minimum_ii")
    verified = reported if independently_validated else None
    certified = verified if type(verified) is int and verified == 1 else None
    return {
        "minimum_ii": reported,
        "solver_reported_minimum_ii": reported,
        "verified_feasible_ii": verified,
        "independently_certified_minimum_ii": certified,
        "independent_minimum_ii_proof": (
            "validated feasible II=1 and positive-II domain lower bound"
            if certified == 1 else None),
    }


def _validator_accepts(stdout, returncode, model, expected_ii):
    try:
        validation = json.loads(stdout)
    except (json.JSONDecodeError, TypeError):
        return False
    status = "VALID_M_ABSTRACT_RA_WITNESS" if model == "A1" else "VALID_PRE_RA_WITNESS"
    validated_ii = validation.get("ii")
    return (returncode == 0 and type(expected_ii) is int and type(validated_ii) is int
            and validation.get("status") == status and validated_ii == expected_ii)


def _canonical_int_graph(raw_nodes, raw_edges):
    """Ensure integer node IDs for strict_ra_validator while preserving order."""
    if all(isinstance(n, int) or (isinstance(n, str) and n.lstrip("-").isdigit()) for n in raw_nodes):
        nodes = [int(n) for n in raw_nodes]
        edges = [(int(u), int(v), int(d)) for u, v, d in raw_edges]
        return nodes, edges
    id_map = {node: idx for idx, node in enumerate(raw_nodes)}
    nodes = [id_map[node] for node in raw_nodes]
    edges = [(id_map[u], id_map[v], int(d)) for u, v, d in raw_edges]
    return nodes, edges


def _load_input(path):
    payload = json.loads(path.read_text())
    raw_nodes = payload["nodes"]
    raw_nodes = [node.get("id") if isinstance(node, dict) else node for node in raw_nodes]
    raw_edges = [tuple(edge) for edge in payload["edges"]]
    nodes, edges = _canonical_int_graph(raw_nodes, raw_edges)
    architecture = payload.get("architecture", payload.get("arch", {}))
    if not architecture and "dimensions" in payload:
        dimensions = payload["dimensions"]
        architecture = {"rows": dimensions["rows"], "cols": dimensions["cols"]}
    for key, value in ARCHITECTURE.items():
        if key not in ("rows", "cols") and key in architecture and architecture[key] != value:
            raise ValueError(f"Unsupported architecture field {key}={architecture[key]!r} for Stage6 validator")
    raw_links = next((value for value in (
        payload.get("connections"), payload.get("adjacency"),
        architecture.get("connections"), architecture.get("adjacency"),
    ) if value is not None), None)
    if raw_links is None:
        rows, cols = int(architecture.get("rows", 4)), int(architecture.get("cols", 4))
        from src.cgra_physical_stage6 import torus_connections
        links = torus_connections(rows, cols)
    elif isinstance(raw_links, dict):
        links = {int(pe): {int(item) for item in values} for pe, values in raw_links.items()}
        pe_count = len(links)
        side = math.isqrt(pe_count)
        rows = int(architecture.get("rows", side if side * side == pe_count else 4))
        cols = int(architecture.get("cols", side if side * side == pe_count else 4))
    else:
        rows, cols = int(architecture.get("rows", 4)), int(architecture.get("cols", 4))
        links = {pe: set() for pe in range(rows * cols)}
        for left, right in raw_links:
            links[int(left)].add(int(right))
    return payload, nodes, edges, links, rows, cols


def _solve_temporal_only(nodes, edges, links, registers, max_ii, ra_timeout,
                         temporal_checks, temporal_seconds):
    """Enumerate exact time vectors with one fixed PE per node."""
    from src.cgra_domain_stage6 import tight_offset_time_domains
    from src.cgra_exact_search_marathon import _context, _master_assignments
    from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED, compute_res_ii
    from src.cgra_search_stage6 import _fold_absolute_mapping
    from src.fixed_ii_reference import validate_mapping
    from src.register_allocator_verified import register_allocation

    context = _context(nodes, edges, links)
    nodes, edges, links = context.nodes, context.edges, context.connections
    pes = sorted(links)
    fixed_pes = {node: pes[index % len(pes)] for index, node in enumerate(nodes)}
    start_ii = max(1, context.recurrence_lb, compute_res_ii(len(nodes), len(pes)))
    for ii in range(start_ii, max_ii + 1):
        started = time.perf_counter()
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            continue
        horizon = max(1, horizon)
        master, time_lits = _master_assignments(context, domains, ii)
        checks = 0
        unresolved = {"status": "UNKNOWN", "minimum_ii": None, "unresolved_ii": ii}
        with master:
            while True:
                if ((temporal_checks is not None and checks >= temporal_checks)
                        or (temporal_seconds is not None
                            and time.perf_counter() - started >= temporal_seconds)):
                    return {**unresolved, "reason": "TEMPORAL_BUDGET"}
                sat = master.solve()
                if sat is False:
                    if checks:
                        # Rejected vectors may be feasible with a different PE assignment.
                        return {**unresolved, "reason": "FIXED_PLACEMENT_EXHAUSTED"}
                    break
                if sat is None:
                    return {**unresolved, "reason": "TEMPORAL_SOLVER_UNKNOWN"}
                checks += 1
                model = set(master.get_model())
                times = {node: next(t for t, lit in lits.items() if lit in model)
                         for node, lits in time_lits.items()}
                mapping = {node: (fixed_pes[node], t) for node, t in times.items()}
                if validate_mapping(nodes, edges, links, ii, mapping)[0]:
                    folded = _fold_absolute_mapping(mapping, ii, horizon)
                    allocation = None
                    if registers is not None and nodes:
                        allocation = register_allocation(
                            folded, edges, ii, registers, nodes=nodes, connections=links,
                            timeout_seconds=ra_timeout,
                        )
                        if allocation.get("proven_infeasible") is True:
                            master.add_clause([-time_lits[node][t] for node, t in times.items()])
                            continue
                        if allocation.get("proven_feasible") is not True:
                            return {**unresolved, "reason": "REGISTER_ALLOCATION_UNRESOLVED"}
                    return {"status": "PROVEN_FEASIBLE", "minimum_ii": ii, "mapping": mapping,
                            "horizon": horizon, "folded_mapping": folded,
                            "register_allocation": allocation}
                master.add_clause([-time_lits[node][t] for node, t in times.items()])
    return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None}


def _solve(variant, nodes, edges, links, model, registers, max_ii, ra_timeout,
           temporal_checks, temporal_seconds, seed, wall_timeout=30.0):
    registers = registers if model == "A1" else None
    kwargs = {"min_ii": 1, "max_ii": max_ii, "ra_timeout_seconds": ra_timeout}
    if variant in CUSTOM_VARIANTS:
        return CUSTOM_VARIANTS[variant](nodes, edges, links, registers, model, max_ii,
                                        ra_timeout, temporal_checks, temporal_seconds, seed)
    if variant in ("o6_h4a", "o6_h4b", "o6_h4ab"):
        from src.cgra_direction_h4_quotient import (
            solve_direction_h4a_min_ii,
            solve_direction_h4ab_min_ii,
            solve_direction_h4b_min_ii,
        )
        fn = {"o6_h4a": solve_direction_h4a_min_ii,
              "o6_h4b": solve_direction_h4b_min_ii,
              "o6_h4ab": solve_direction_h4ab_min_ii}[variant]
        return fn(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            wall_timeout=wall_timeout, ra_timeout_seconds=ra_timeout,
        )
    if variant == "o6_b_pure_star":
        from src.cgra_bt_direction_b_fanout import solve_fanout_aware_min_ii
        return solve_fanout_aware_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout,
        )
    if variant in ("dir_g_lite_v2", "dir_g_lite_v2_nostab"):
        from src.cgra_direction_g_selective import solve_direction_g_lite_v2_min_ii
        return solve_direction_g_lite_v2_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout,
            enable_stab_sb=None if variant == "dir_g_lite_v2" else False,
        )
    if variant == "o6_h3_quotient":
        from src.cgra_direction_h3_quotient import solve_direction_h3_min_ii
        return solve_direction_h3_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            wall_timeout=wall_timeout, ra_timeout_seconds=ra_timeout,
        )
    if variant == "o6_aut_sb":
        from src.cgra_direction_aut_sb import solve_direction_aut_sb_min_ii
        return solve_direction_aut_sb_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            wall_timeout=wall_timeout, ra_timeout_seconds=ra_timeout,
        )
    if variant == "o6_h2_anon":
        from src.cgra_direction_h2_anonymous import solve_h2_anonymous_min_ii
        return solve_h2_anonymous_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout,
        )
    if variant in ("o6_sb_twin", "o6_sb_stab", "o6_sb", "o6_b2_sb"):
        from src.cgra_symmetry_breaking import solve_o6_sb_min_ii
        return solve_o6_sb_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout,
            enable_twin_sb=variant in ("o6_sb_twin", "o6_sb", "o6_b2_sb"),
            enable_stab_sb=variant in ("o6_sb_stab", "o6_sb", "o6_b2_sb"),
            enable_b2=(variant == "o6_b2_sb"),
        )
    if variant in ("dir_g", "dir_g_bbound_sbtwin", "dir_g_selb_sbtwin",
                   "dir_g_lite", "dir_g_bound_sbtwin"):
        from src.cgra_direction_g_selective import solve_direction_g_min_ii
        mode = {"dir_g": "full", "dir_g_bbound_sbtwin": "bbound",
                "dir_g_selb_sbtwin": "selb", "dir_g_lite": "lite",
                "dir_g_bound_sbtwin": "bound_sbtwin"}[variant]
        return solve_direction_g_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout, mode=mode,
        )
    if variant == "direction_e":
        from src.cgra_direction_e import solve_direction_e_min_ii
        return solve_direction_e_min_ii(nodes, edges, links, registers,
                                        min_ii=1, max_ii=max_ii,
                                        ra_timeout_seconds=ra_timeout)
    if variant == "dir_i":
        from src.cgra_direction_i_decomp import solve_direction_i_min_ii
        return solve_direction_i_min_ii(nodes, edges, links, registers,
                                        min_ii=1, max_ii=max_ii,
                                        ra_timeout_seconds=ra_timeout,
                                        wall_timeout=wall_timeout)
    if variant in ("o6_b3p", "o6_b3p_b2", "o6_b3p_a2", "night_unified"):
        from src.cgra_night_unified import solve_night_unified_min_ii
        return solve_night_unified_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=max_ii,
            ra_timeout_seconds=ra_timeout, wall_timeout=wall_timeout,
            fallback="a2" if variant == "o6_b3p_a2" else "o6",
            use_b2=variant in ("o6_b3p_b2", "night_unified"))
    from src.cgra_bt6_unified import FACTORIAL_MODES, MODES, solve_unified_min_ii
    if variant in (*MODES, *FACTORIAL_MODES):
        return solve_unified_min_ii(nodes, edges, links, registers, mode=variant,
                                    min_ii=1, max_ii=max_ii,
                                    ra_timeout_seconds=ra_timeout,
                                    wall_timeout=wall_timeout)
    if variant.startswith("o6_"):
        from src.cgra_bt_unified import solve_unified_min_ii
        directions = variant.removeprefix("o6_").upper()
        return solve_unified_min_ii(nodes, edges, links, registers, directions=directions,
                                    min_ii=1, max_ii=max_ii,
                                    ra_timeout_seconds=ra_timeout)
    if variant == "o0":
        from src.cgra_v3_research import solve_v3_adaptive_min_ii
        return solve_v3_adaptive_min_ii(nodes, edges, links, registers,
                                        policy_override="always_eager", **kwargs)
    if variant == "o6":
        from src.cgra_compact_o456 import solve_compact_min_ii
        return solve_compact_min_ii(nodes, edges, links, registers,
                                    variant=variant.upper(), **kwargs)
    if variant in ("o6_prog", "o9"):
        if variant == "o9":
            from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
            return solve_progressive_min_ii(nodes, edges, links, registers, **kwargs)
        from src.cgra_o6_progressive import solve_o6_progressive_min_ii
        return solve_o6_progressive_min_ii(nodes, edges, links, registers, **kwargs)
    if variant == "exact_temporal_only":
        return _solve_temporal_only(nodes, edges, links, registers, max_ii, ra_timeout,
                                    temporal_checks, temporal_seconds)
    if variant == "exact_temporal_o6":
        from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii
        return solve_exact_temporal_min_ii(
            nodes, edges, links, registers, max_temporal_checks=temporal_checks,
            temporal_timeout_seconds=temporal_seconds, **kwargs,
        )
    from src.cgra_portfolio_marathon import solve_portfolio_min_ii
    fallback = "o6_prog" if variant == "exact_temporal_o6_prog" else variant
    return solve_portfolio_min_ii(
        nodes, edges, links, registers, fallback=fallback,
        max_temporal_checks=temporal_checks, temporal_timeout_seconds=temporal_seconds,
        **{k: v for k, v in kwargs.items() if k != "ra_timeout_seconds"},
        ra_timeout_seconds=ra_timeout,
    )


def _write_architecture(output_dir, links, rows, cols):
    directory = output_dir / "stage6_input"
    directory.mkdir(parents=True, exist_ok=True)
    from src.cgra_physical_stage6 import torus_connections
    arch = {**ARCHITECTURE, "rows": rows, "cols": cols,
            "four_neighbor_wraparound": links == torus_connections(rows, cols),
            "connections": {str(pe): sorted(neighbors) for pe, neighbors in sorted(links.items())}}
    (directory / "architecture.json").write_text(json.dumps(arch, sort_keys=True))
    return directory


def _native_inputs(output_dir, nodes, edges, links, rows=4, cols=4):
    directory = _write_architecture(output_dir, links, rows, cols)
    prefix = "input"
    (directory / f"{prefix}_nodes").write_text("".join(f"{node} add\n" for node in nodes))
    (directory / f"{prefix}_edges").write_text("".join(f"{u} {v} {d} 1\n" for u, v, d in edges))
    for role in ("liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants"):
        (directory / f"{prefix}_{role}").write_text("")
    return directory, prefix


def _worker(args):
    input_path, output_dir = args.input_json.resolve(), args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    payload, nodes, edges, links, rows, cols = _load_input(input_path)
    if args.model == "A1" and (args.register_count is None or args.register_count < 0):
        raise ValueError("A1 register-count must be a non-negative integer for the Stage6 validator")
    tracemalloc.start()
    started = time.perf_counter()
    result = _solve(args.variant, nodes, edges, links, args.model, args.register_count,
                    args.max_ii, args.ra_timeout, args.temporal_budget_assignments,
                    args.temporal_budget_seconds, args.seed, args.wall_timeout)
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    proven = result.get("status") == "PROVEN_FEASIBLE" and result.get("mapping") is not None
    validator_code, validator_stdout, validator_stderr = None, "", ""
    witness_path = output_dir / "witness.json"
    if proven:
        ii, horizon = result["minimum_ii"], result["horizon"]
        mapping, folded, allocation = result["mapping"], result["folded_mapping"], result.get("register_allocation")
        placements = [{"node": node, "pe": pe, "cycle": cycle % ii, "time": cycle}
                      for node, (pe, cycle) in sorted(mapping.items())]
        allocation_witness = _allocation_witness(allocation)
        witness = {
            "ii": ii, "register_count": args.register_count if args.model == "A1" else None,
            "horizon": horizon, "original_horizon": horizon,
            "placements": placements,
            "absolute_time_mapping": _jsonable(mapping),
            "folded_mapping": _jsonable(folded),
            "allocation": allocation_witness,
            "register_allocation": allocation_witness,
            "metadata": {"model": args.model, "variant": args.variant,
                         "solver_status": result.get("status"), "seed": args.seed},
        }
        witness_path.write_text(json.dumps(witness, sort_keys=True, indent=2) + "\n")
        from src.cgra_physical_stage6 import torus_connections
        if rows == 4 and cols == 4 and links == torus_connections(4, 4):
            directory, prefix = _native_inputs(output_dir, nodes, edges, links, rows=rows, cols=cols)
            command = [sys.executable, str(VALIDATOR), "--architecture", str(directory / "architecture.json"),
                       "--oracle-root", str(ORACLE_ROOT), "--model", args.model.lower(),
                       "--max-ii", str(args.max_ii), "--witness", str(witness_path)]
            if args.model == "A1":
                command.extend(("--registers", str(args.register_count)))
            for role in ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants"):
                command.extend(("--" + role.replace("_", "-"), str(directory / f"{prefix}_{role}")))
        else:
            # Non-4x4 or custom topology: invoke independent strict_ra_validator + stage6_validator functions directly.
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
            spec_path.write_text(json.dumps({"nodes": nodes, "edges": [list(e) for e in edges],
                                             "links": {str(k): sorted(v) for k, v in links.items()},
                                             "architecture": json.loads((directory / "architecture.json").read_text())}))
            command = [sys.executable, "-c", val_script, str(ORACLE_ROOT), str(VALIDATOR.parent),
                       "--architecture", str(directory / "architecture.json"), str(spec_path),
                       str(witness_path), str(args.max_ii), args.model, str(args.register_count)]
        checked = subprocess.run(command, capture_output=True, text=True)
        validator_code, validator_stdout, validator_stderr = checked.returncode, checked.stdout, checked.stderr
        valid = _validator_accepts(checked.stdout, checked.returncode, args.model,
                                   result.get("minimum_ii"))
    else:
        valid = False
    details = {
        "search_status": result.get("status"),
        **_minimum_ii_claims(result, valid),
        "unresolved_ii": result.get("unresolved_ii"), "search_reason": result.get("reason"),
        "runtime_feature_trace": result.get("runtime_feature_trace"),
        "canonical_topology_hash": canonical_topology_hash(rows, cols, links),
        "inner_time_seconds": elapsed, "solver_seed_applied": False,
        "solver_config": {"variant": args.variant, "model": args.model,
                          "register_count": args.register_count if args.model == "A1" else None,
                          "max_ii": args.max_ii, "ra_timeout_seconds": args.ra_timeout,
                          "temporal_budget_assignments": args.temporal_budget_assignments,
                          "temporal_budget_seconds": args.temporal_budget_seconds,
                          "portfolio_trace": result.get("portfolio_trace")},
        "witness_artifact": str(witness_path) if proven else None,
        "validator_exit_code": validator_code, "validator_stdout": validator_stdout,
        "validator_stderr": validator_stderr, "independent_validation": valid,
        "python_tracemalloc_peak_bytes": peak,
    }
    (output_dir / "_worker_result.json").write_text(json.dumps(details, sort_keys=True, indent=2))
    print(json.dumps(details, sort_keys=True))
    return 0 if valid else 2


def _parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-json", type=Path, required=True)
    parser.add_argument("--variant", choices=(*VARIANTS, *CUSTOM_VARIANTS,
                        "o6_b", "o6_a", "o6_c", "o6_ab", "o6_ac", "o6_bc", "o6_abc",
                        "o6_a2", "o6_b2", "o6_c2", "o6_b_b2", "o6_b2_c2",
                        "o6_a2_b", "o6_bound_only",
                        "o6_b3p", "o6_b3p_b2", "o6_b3p_a2", "night_unified",
                        *(f"o6_factorial_{index:04b}" for index in range(16))), required=True)
    parser.add_argument("--model", choices=("A1", "A0"), default="A1")
    parser.add_argument("--register-count", type=int, default=4)
    parser.add_argument("--max-ii", type=int, default=30)
    parser.add_argument("--wall-timeout", type=float, default=30)
    parser.add_argument("--ra-timeout", type=float, default=5)
    parser.add_argument("--temporal-budget-assignments", type=int, default=4)
    parser.add_argument("--temporal-budget-seconds", type=float, default=2.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--_worker", action="store_true", help=argparse.SUPPRESS)
    return parser


def main():
    parser = _parser()
    args = parser.parse_args()
    if args._worker:
        return _worker(args)
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", "src.cgra_a1_official_runner", "--_worker",
               "--input-json", str(args.input_json.resolve()), "--variant", args.variant,
               "--model", args.model, "--register-count", str(args.register_count),
               "--max-ii", str(args.max_ii), "--wall-timeout", str(args.wall_timeout),
               "--ra-timeout", str(args.ra_timeout),
               "--temporal-budget-assignments", str(args.temporal_budget_assignments),
               "--temporal-budget-seconds", str(args.temporal_budget_seconds),
               "--seed", str(args.seed), "--output-dir", str(output_dir)]
    tracked = cgra_repro_runner.run(
        command, input_path=args.input_json, architecture="input-json-architecture",
        register_count=args.register_count if args.model == "A1" else None,
        max_ii=args.max_ii, seed=args.seed, timeout_seconds=args.wall_timeout,
    )
    details_path = output_dir / "_worker_result.json"
    details = json.loads(details_path.read_text()) if details_path.exists() else {}
    witness = output_dir / "witness.json"
    validator_bytes = VALIDATOR.read_bytes()
    execution = {"command": command, "input_sha256": tracked["input_sha256"],
                 "config": {k: v for k, v in vars(args).items() if k not in ("input_json", "output_dir", "_worker")}}
    _, _, _, links, rows, cols = _load_input(args.input_json.resolve())
    record = {
        "schema_version": 1, **details,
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
        "exit_status": tracked["exit_status"], "timeout_reason": tracked["timeout_reason"],
        "full_timeout_failure_reason": (
            f"timeout={tracked['timeout_reason']}" if tracked["timeout_reason"] else
            f"search={details.get('search_status')} reason={details.get('search_reason')} "
            f"exit={tracked['exit_status']} validator={details.get('validator_stderr', '')}"),
        "command": command,
        "raw_config": execution["config"],
    }
    (output_dir / "trial_record.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    print(json.dumps(record, sort_keys=True))
    return 0 if details.get("independent_validation") is True and tracked["exit_status"] == 0 else 2


def classify_trial_status(rec: dict | None, returncode: int) -> str:
    """Classify trial outcome from timeout_reason and search_status before wrapper exit code."""
    rec = rec or {}
    timeout_reason = rec.get("timeout_reason")
    if timeout_reason:
        return "WALL_TIMEOUT" if "WALL" in str(timeout_reason).upper() else str(timeout_reason)
    search_status = rec.get("search_status")
    if search_status:
        return str(search_status)
    if returncode != 0:
        return f"RUNNER_ERROR_EXIT_{returncode}"
    return "UNKNOWN"


def _mib(value):
    return None if value is None else value / (1024 * 1024)


if __name__ == "__main__":
    raise SystemExit(main())
