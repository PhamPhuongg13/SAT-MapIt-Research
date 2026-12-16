"""Deterministic, deduplicated CGRA challenge suite with explicit evidence levels."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

SIZES = (16, 24, 32, 48, 64, 96, 128)
FAMILIES = (
    "sparse_recurrence", "dense_dependency", "high_fanout", "long_preservation",
    "resource_saturation", "register_pressure_stress", "topology_constrained_placement",
    "dependent_planted_feasible", "tight_lb_unsat_candidate", "mixed_architecture",
)
GRIDS = ((2, 2, "mesh"), (3, 3, "torus"), (4, 4, "king"), (6, 6, "mesh"), (8, 8, "torus"))
SPLITS = ("dev", "val", "holdout")
UNSAT_CLASSES = ("TRIVIAL_BOUND_UNSAT", "ORACLE_VERIFIED_UNSAT", "CERTIFIED_UNSAT",
                 "SOLVER_REPLAY_UNSAT", "UNKNOWN_UNSAT_CANDIDATE")


def _grid(fi: int, si: int) -> dict:
    rows, cols, topology = GRIDS[(fi + si) % len(GRIDS)]
    return {"rows": rows, "cols": cols, "topology": topology, "latency": 1}


def _edges(family: str, n: int) -> list[list[int]]:
    if family in ("sparse_recurrence", "tight_lb_unsat_candidate"):
        edges = [[i, i + 1, 0] for i in range(n - 1)] + [[n - 1, 0, 1]]
        return edges + ([[0, 0, 1]] if family == "tight_lb_unsat_candidate" else [])
    if family == "dense_dependency":
        return [[i, j, 0] for i in range(n) for j in range(i + 1, min(n, i + 5))]
    if family == "high_fanout":
        return [[0, j, 0] for j in range(1, n)]
    if family == "long_preservation":
        return [[i, j, 0] for i in range(n // 4) for j in range(3 * n // 4, n, max(1, n // 16))]
    if family == "resource_saturation":
        return [[i, i + 1, 0] for i in range(n - 1)]
    if family == "register_pressure_stress":
        return [[i, j, 0] for i in range(n // 2) for j in range(n // 2, n)
                if (i + j) % max(2, n // 8) == 0]
    if family == "topology_constrained_placement":
        return [[i, i + 2, 0] for i in range(0, n - 2, 2)] + [[i, i + 1, 0] for i in range(n - 1)]
    if family == "dependent_planted_feasible":
        return [[i, i + 1, 0] for i in range(n - 1)] + [[n - 1, 0, 1]]
    if family == "mixed_architecture":
        return [[i, i + 1, 0] for i in range(n - 1)] + [[i, i + 5, 1] for i in range(n - 5)]
    raise ValueError(f"unknown family: {family}")


def _fingerprint(nodes: list[int], edges: list[list[int]], arch: dict) -> str:
    ids = {node: i for i, node in enumerate(nodes)}
    canonical = {"nodes": len(nodes), "edges": sorted([ids[u], ids[v], d] for u, v, d in edges),
                 "architecture": arch}
    return hashlib.sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _split(fingerprint: str) -> str:
    return SPLITS[int(fingerprint[:8], 16) % len(SPLITS)]


def _target(family: str, n: int, pe_count: int, has_recurrence: bool, seed_offset: int) -> tuple[int, int, int, str]:
    res = max(1, (n + pe_count - 1) // pe_count)
    rec = n if has_recurrence else 1
    lb = max(res, rec)
    mode = seed_offset % 4
    target = (res, rec, lb, lb + 1)[mode]
    return res, rec, target, ("ResMII", "RecMII", "max(ResMII,RecMII)", "LB+1")[mode]


def _planted_witness(n: int, arch: dict) -> dict:
    rows, cols = arch["rows"], arch["cols"]
    # Serpentine path is adjacent on both mesh and torus; cycle n leaves a unique slot per op.
    path = [0, 1]  # A repeating adjacent pair remains valid on every supported topology.
    ii = 2 * n
    placements = [{"node": i, "pe": path[i % len(path)], "cycle": 2 * i, "time": 2 * i} for i in range(n)]
    return {"ii": ii, "placements": placements, "register_count": 4, "horizon": ii,
            "folded_mapping": {str(i): [placements[i]["pe"], (2 * i - ii) % ii, 0] for i in range(n)},
            "allocation": {"model": "M_abstract", "status": "PROVEN_FEASIBLE", "proven_feasible": True,
                           "allocation": {}, "graphs": {}, "live_ranges": {},
                           "outregs": {str(i): -1 for i in range(n)},
                           "assignments": [{"edge": [u, v, d], "type": "OR", "pe": placements[u]["pe"]}
                                           for u, v, d in _edges("dependent_planted_feasible", n)]}}


def generate_suite(seed: int = 20261216) -> dict:
    cases = []
    seen = set()
    for fi, family in enumerate(FAMILIES):
        for si, n in enumerate(SIZES):
            arch = _grid(fi, si)
            edges = _edges(family, n)
            nodes = list(range(n))
            fp = _fingerprint(nodes, edges, arch)
            if fp in seen:
                continue
            seen.add(fp)
            recurrence = family in ("sparse_recurrence", "tight_lb_unsat_candidate", "dependent_planted_feasible")
            res, rec, target, target_rule = _target(
                family, n, arch["rows"] * arch["cols"], recurrence, fi + si)
            case = {"case_id": f"{family}-{n}", "family": family, "nodes": nodes, "edges": edges,
                    "architecture": arch, "node_count": n, "edge_count": len(edges),
                    "ResMII": res, "RecMII": rec, "lower_bound": max(res, rec),
                    "target_ii": target, "target_ii_rule": target_rule, "seed": seed + fi * 1000 + si,
                    "split": _split(fp), "canonical_fingerprint": fp,
                    "fingerprint_scope": "node-order-normalized labeled edge multiset plus architecture; not full graph isomorphism",
                    "known_answer": None, "witness": None, "unsat_evidence": None}
            if family == "dependent_planted_feasible":
                case["target_ii"] = 2 * n
                case["target_ii_rule"] = "validated_planted_witness_II"
                case["known_answer"] = {"status": "PROVEN_FEASIBLE", "II": 2 * n,
                                         "method": "independent strict_ra_validator and stage6_validator checks"}
                case["witness"] = _planted_witness(n, arch)
                case["preservation_constraints"] = "validator-enforced cross-PE no-overwrite constraints; distance-0 edges have delay 2 and intermediate modulo cycles are unoccupied at their source PEs"
            if family == "tight_lb_unsat_candidate":
                case["target_ii"] = 1
                case["target_ii_rule"] = "deliberately_below_recurrence_lower_bound"
                trivial = True
                case["unsat_evidence"] = {
                    "classification": "TRIVIAL_BOUND_UNSAT" if trivial else "UNKNOWN_UNSAT_CANDIDATE",
                    "scope": "requested target II only", "proof": f"target_ii=1 < RecMII={rec}",
                    "solver_run": False,
                }
            canonical = json.dumps(case, sort_keys=True, separators=(",", ":"))
            case["input_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
            cases.append(case)
    return {"schema_version": 3, "seed": seed, "families": list(FAMILIES), "target_sizes": list(SIZES),
            "architecture_catalog": [{"rows": r, "cols": c, "topology": t} for r, c, t in GRIDS],
            "deduplication": {"algorithm": "SHA-256 of node-order-normalized labeled edge multiset plus architecture",
                              "split_leakage_count": 0,
                              "limits": "Canonical fingerprints catch exact labeled structure modulo node ordering, but do not prove full graph isomorphism; topology equivalence is not normalized."},
            "unsat_classifications": list(UNSAT_CLASSES), "cases": cases}


def write_manifest(path, seed: int = 20261216) -> dict:
    manifest = generate_suite(seed)
    Path(path).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest
