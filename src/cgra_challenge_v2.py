"""Deterministic challenge instances for scalable CGRA mapping experiments."""

from __future__ import annotations

import hashlib
import json

SIZES = (16, 24, 32, 48, 64, 96, 128)
CATEGORIES = (
    "small_correctness", "sparse_recurrence", "dense_dependency", "high_fanout",
    "register_pressure_stress", "architecture_stress", "planted_feasible",
    "nontrivial_unsat",
)
ARCH = {"rows": 16, "cols": 16, "topology": "four_neighbor_torus", "latency": 1}
SPLITS = ("dev", "val", "holdout")


def _edges(category: str, n: int) -> list[list[int]]:
    if category == "small_correctness":
        return [[i, i + 1, 0] for i in range(n - 1)]
    if category == "sparse_recurrence":
        return [[i, i + 1, 0] for i in range(n - 1)] + [[n - 1, 0, 1]]
    if category == "dense_dependency":
        return [[i, j, 0] for i in range(n) for j in range(i + 1, min(n, i + 5))]
    if category == "high_fanout":
        return [[0, j, 0] for j in range(1, n)]
    if category == "register_pressure_stress":
        return [[i, j, 0] for i in range(n // 2) for j in range(n // 2, n)
                if (j - n // 2) % max(1, n // 8) == i % max(1, n // 8)]
    if category == "architecture_stress":
        return [[i, i + 1, 0] for i in range(n - 1)] + [[i, i + 8, 0] for i in range(n - 8)]
    if category == "planted_feasible":
        return []
    if category == "nontrivial_unsat":
        return [[i, i + 1, 0] for i in range(n - 1)] + [[n - 1, 0, 1]]
    raise ValueError(f"unknown category: {category}")


def _split(category_index: int, size_index: int) -> str:
    return SPLITS[(category_index * 7 + size_index) % len(SPLITS)]


def generate_suite(seed: int = 20261216) -> dict:
    """Return a stable manifest with unique cases, hashes, and explicit claims."""
    cases = []
    for ci, category in enumerate(CATEGORIES):
        for si, n in enumerate(SIZES):
            edges = _edges(category, n)
            record = {
                "case_id": f"{category}-{n}", "category": category, "nodes": list(range(n)),
                "edges": edges, "architecture": dict(ARCH), "node_count": n,
                "edge_count": len(edges), "ResMII": (n + 255) // 256,
                "RecMII": n if category in ("sparse_recurrence", "nontrivial_unsat") else 0,
                "seed": seed + ci * 1000 + si, "split": _split(ci, si),
                "target_ii": 1,
                "known_answer": None,
                "certificate_reasoning": None,
                "witness": None,
            }
            if category == "planted_feasible":
                record["known_answer"] = {"status": "PROVEN_FEASIBLE", "II": 1,
                                           "method": "distinct-PE placement, no dependence edges"}
                placements = [{"node": i, "pe": i, "cycle": 0, "time": 0} for i in range(n)]
                record["witness"] = {
                    "ii": 1, "placements": placements, "register_count": 4, "horizon": 1,
                    "folded_mapping": {str(i): [i, 0, 0] for i in range(n)},
                    "allocation": {
                        "model": "M_abstract", "status": "PROVEN_FEASIBLE", "proven_feasible": True,
                        "allocation": {}, "graphs": {}, "live_ranges": {},
                        "outregs": {str(i): -1 for i in range(n)}, "assignments": [],
                    },
                }
                record["ResMII"] = 1
            elif category == "nontrivial_unsat":
                record["known_answer"] = {"status": "PROVEN_INFEASIBLE", "target_ii": 1,
                                           "scope": "mapping at target II"}
                record["certificate_reasoning"] = {
                    "kind": "recurrence_cycle_lower_bound", "bound": n,
                    "target_ii": 1,
                    "cycle": list(range(n)) + [0],
                    "distance_sum": 1, "latency_sum": n,
                    "reason": "The directed cycle has n unit-latency operations and total iteration distance 1, so every schedule needs II >= n > 1.",
                }
            canonical = json.dumps({k: v for k, v in record.items() if k != "input_sha256"},
                                   sort_keys=True, separators=(",", ":"))
            record["input_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
            cases.append(record)
    return {"schema_version": 2, "seed": seed, "categories": list(CATEGORIES),
            "target_sizes": list(SIZES), "architecture": dict(ARCH), "cases": cases}


def write_manifest(path, seed: int = 20261216) -> dict:
    manifest = generate_suite(seed)
    from pathlib import Path
    Path(path).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest
