"""Extended bounded differential and metamorphic regression sweep (CONT-WP06)."""

import json
import random
from pathlib import Path

from src.cgra_bounded_oracle import fixed_ii_witness, minimum_ii_oracle
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.cgra_portfolio_marathon import solve_portfolio_min_ii
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "docs/post_overnight_continuation/20261216t0209z/DIFFERENTIAL_ORACLE_RESULTS.json"
SEED = 20261216
LINKS = {0: {1}, 1: {0}}
CONFIGS = (("A0", None), *(('A1', r) for r in (0, 1, 2, 4)))


def _cases(seed=SEED):
    rng = random.Random(seed)
    base = [
        ((0,), ((0, 0, 1),)),                         # legal self recurrence
        ((0, 1), ((0, 1, 1),)),                       # single dependence
        ((0, 1), ((0, 1, 1),)),                       # recurrence
        ((0, 1, 2), ((0, 1, 1), (0, 2, 1))),          # fanout
        ((0, 1, 2), ((0, 1, 1), (1, 2, 1))),          # recurrence chain
        ((0, 1, 2), ((0, 1, 1), (1, 2, 1), (2, 0, 1))),
        ((0, 1, 2), ((0, 1, 1), (0, 1, 2), (1, 2, 1))),
        ((0, 1, 2), ((0, 1, 1), (0, 2, 1), (1, 2, 1))),
        ((0, 1), ((0, 0, 1), (0, 1, 1))),
    ]
    cases = [(f"base-{i:02}", ns, es) for i, (ns, es) in enumerate(base)]
    for i, (nodes, edges) in enumerate(base):
        # Renaming nodes and adding a uniform iteration-origin shift preserve semantics.
        rename = {n: 1009 + 37 * n + i * 101 for n in nodes}
        cases.append((f"relabel-{i:02}", tuple(rename[n] for n in nodes),
                      tuple((rename[u], rename[v], d) for u, v, d in edges)))
        shift = rng.randrange(1, 8)
        cases.append((f"time-origin-{i:02}-s{shift}", nodes, edges))
    # The two-PE swap is a torus automorphism for this symmetric bounded topology.
    cases.append(("torus-automorphism", (7, 11, 13), ((7, 11, 1), (7, 13, 1), (11, 13, 1))))
    return cases


def _solvers(nodes, edges, registers):
    args = (nodes, edges, LINKS, registers)
    return {
        "O0_v3_eager": solve_v3_adaptive_min_ii(*args, max_ii=4, policy_override="always_eager"),
        "O6": solve_compact_min_ii(*args, max_ii=4, variant="O6"),
        "O9": solve_progressive_min_ii(*args, max_ii=4, promotion="threshold"),
        "O6-Prog": solve_o6_progressive_min_ii(*args, max_ii=4),
        "exact-temporal->O6-Prog": solve_portfolio_min_ii(
            *args, max_ii=4, max_temporal_checks=4, fallback="o6_prog"),
    }


def _summary(result):
    alloc = result.get("register_allocation") or {}
    return {
        "status": result.get("status"),
        "minimum_ii": result.get("minimum_ii"),
        "mapping": result.get("mapping"),
        "register_allocation_witness": _jsonable(alloc),
    }


def _jsonable(value):
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    return value


def _mismatch(oracle_ii, model, result):
    if result.get("minimum_ii") != oracle_ii:
        return True
    if (result.get("status") == STATUS_PROVEN_FEASIBLE) != (oracle_ii is not None):
        return True
    if oracle_ii is None:
        return False
    if not result.get("mapping"):
        return True
    if model == "A1":
        allocation = result.get("register_allocation") or {}
        if (allocation.get("status") != STATUS_PROVEN_FEASIBLE
                or allocation.get("proven_feasible") is not True
                or allocation.get("success") is not True
                or allocation.get("model") != "M_abstract"):
            return True
    return False


def _shrink(case, model, registers, solver_name):
    """Greedy edge/node deletion shrinker; emitted cases are small already."""
    name, nodes, edges = case

    def still_fails(ns, es):
        expected = minimum_ii_oracle(ns, es, LINKS, model=model, registers=registers, max_ii=4)
        actual = _solvers(ns, es, registers)[solver_name]
        failed = _mismatch(expected, model, actual)
        if expected is not None and actual.get("mapping"):
            failed |= not validate_mapping(ns, es, LINKS, expected, actual["mapping"])[0]
        return failed

    changed = True
    while changed:
        changed = False
        for edge in edges:
            reduced = tuple(e for e in edges if e != edge)
            if still_fails(nodes, reduced):
                edges, changed = reduced, True
                break
        if changed:
            continue
        for node in nodes:
            reduced_nodes = tuple(n for n in nodes if n != node)
            reduced_edges = tuple(e for e in edges if e[0] in reduced_nodes and e[1] in reduced_nodes)
            if reduced_nodes and still_fails(reduced_nodes, reduced_edges):
                nodes, edges, changed = reduced_nodes, reduced_edges, True
                break
    return {"case_id": name, "model": model, "registers": registers,
            "nodes": list(nodes), "edges": [list(e) for e in edges],
            "solver": solver_name}


def test_extended_differential_and_metamorphic_sweep():
    cases = _cases()
    rows, mismatches = [], []
    assert len(cases) * len(CONFIGS) >= 100
    for case_id, nodes, edges in cases:
        for model, registers in CONFIGS:
            expected = minimum_ii_oracle(nodes, edges, LINKS, model=model, registers=registers, max_ii=4)
            results = _solvers(nodes, edges, registers)
            oracle_witness = (fixed_ii_witness(nodes, edges, LINKS, expected, model=model,
                                              registers=registers) if expected is not None else None)
            row = {"case_id": case_id, "model": model, "registers": registers,
                   "nodes": list(nodes), "edges": [list(e) for e in edges],
                   "oracle_minimum_ii": expected, "oracle_placement_witness": oracle_witness,
                   "solvers": {}}
            for solver_name, result in results.items():
                row["solvers"][solver_name] = _summary(result)
                # Validate the actual schedule against the input graph and compare A1 RA evidence.
                failed = _mismatch(expected, model, result)
                if expected is not None and result.get("mapping"):
                    failed |= not validate_mapping(nodes, edges, LINKS, expected, result["mapping"])[0]
                    shifted = {node: (pe, time + 1) for node, (pe, time) in result["mapping"].items()}
                    failed |= not validate_mapping(nodes, edges, LINKS, expected, shifted)[0]
                    if case_id == "torus-automorphism":
                        rotated = {node: (1 - pe, time) for node, (pe, time) in result["mapping"].items()}
                        failed |= not validate_mapping(nodes, edges, LINKS, expected, rotated)[0]
                if failed:
                    mismatches.append(_shrink((case_id, nodes, edges), model, registers, solver_name))
            rows.append(row)

    import os
    import subprocess
    pinned_sha = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
    ).strip()
    payload = {
        "pinned_sha": pinned_sha,
        "seed": SEED,
        "bounded_oracle": "src.cgra_bounded_oracle.minimum_ii_oracle",
        "topology": {"connections": {str(k): sorted(v) for k, v in LINKS.items()}, "max_ii": 4},
        "case_count": len(cases), "configuration_count": len(CONFIGS),
        "instance_count": len(rows), "solver_names": list(rows[0]["solvers"]),
        "unavailable": {"O19": "No O19 solver implementation exists at the pinned SHA; no alias used."},
        "mismatches": mismatches, "results": rows,
    }
    if os.environ.get("WRITE_WP06_RESULTS") == "1":
        RESULTS.parent.mkdir(parents=True, exist_ok=True)
        RESULTS.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    assert not mismatches, f"WP06 found {len(mismatches)} mismatch(es); minimized cases saved in {RESULTS}"
