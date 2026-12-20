"""Read-only independent witness & evidence re-verifier for WP52 holdout campaigns.

Hard invariants:
- NEVER invokes or imports any solver (`src.cgra_*` solver entrypoints).
- Resolves all campaign artifacts (`inputs/`, `trials/`, `set_phases_track/trials/`)
  strictly relative to `--campaign-dir` (never trusts raw VM absolute paths inside
  `trial_record.json["witness_artifact"]` or `command`).
- Re-validates 100% of `PROVEN_FEASIBLE` witnesses (`witness.json`) directly from disk
  using `strict_ra_validator.validate_abstract_placement` and
  `stage6_validator.check_allocation`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FREEZE_MANIFEST = ROOT / "docs/correctness_recovery/20261216t0254z/HOLDOUT_FREEZE_MANIFEST.json"
V3_MANIFEST = ROOT / "docs/correctness_recovery/20261216t0254z/CHALLENGE_SET_MANIFEST_V3.json"
VALIDATOR_DIR = ROOT / "docs/overnight/supervisor"
ORACLE_ROOT = ROOT / "docs/overnight/independent_review/remediation"

EXPECTED_FREEZE_MANIFEST_SHA256 = "132ccb5edcd9356d8a2a7c8a44414c79eca0add8944962c76f4e5beb90af3d7d"
EXPECTED_HOLDOUT_SHA256 = "ff8346e8b7edd6be483d6cb0ace5362d619fa5f8a22e51a97bde856ff12d0592"
EXPECTED_HOLDOUT_COUNT = 23
MEMORY_MAX_BYTES = 8 * 1024 * 1024 * 1024  # 8589934592
MIN_PREFLIGHT_PEAK_DROP_BYTES = 30 * 1024 * 1024

PRIMARY_VARIANTS = ("o6", "o6_sb_twin", "dir_g_lite_v2", "dir_g_lite_v2_nostab")
REP_SEEDS = (20261217, 20261218, 20261219, 20261220, 20261221)

SET_PHASES_CASES = (
    "dense_dependency-64",
    "long_preservation-64",
    "register_pressure_stress-64",
    "resource_saturation-64",
    "topology_constrained_placement-48",
    "mixed_architecture-96",
)
SET_PHASES_VARIANTS = ("dir_g_lite_v2", "dir_g_lite_v2_nostab")
SET_PHASES_SEEDS = (101, 202, 303, 404, 505)

SMOKE_DEV_CASES = ("high_fanout-24", "long_preservation-24")
SMOKE_SET_PHASES_CASES = ("long_preservation-24",)
SMOKE_REP_SEEDS = (20261217,)
SMOKE_SET_PHASES_SEEDS = (101,)

HISTORICAL_DEC16_CASES = frozenset(
    {
        "sparse_recurrence-64",
        "sparse_recurrence-128",
        "dense_dependency-64",
        "dense_dependency-96",
        "dense_dependency-128",
    }
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text())


def _canonical_topology_hash(rows: int, cols: int, links: dict[int, set[int]] | dict[str, list[int]]) -> str:
    topology = {
        "rows": int(rows),
        "cols": int(cols),
        "connections": {str(pe): sorted(map(int, neighbors)) for pe, neighbors in sorted(links.items())},
    }
    return _sha256_bytes(_canonical_json_bytes(topology))


def _build_connections(arch: dict[str, Any]) -> dict[str, list[int]]:
    rows, cols, topology = int(arch["rows"]), int(arch["cols"]), str(arch["topology"])
    offsets = ((0, 1), (0, -1), (1, 0), (-1, 0))
    if topology == "king":
        offsets = offsets + ((1, 1), (1, -1), (-1, 1), (-1, -1))
    elif topology not in ("mesh", "torus"):
        raise ValueError(f"unsupported topology: {topology!r}")
    result: dict[str, list[int]] = {}
    for y in range(rows):
        for x in range(cols):
            i = y * cols + x
            linked: set[int] = set()
            for dy, dx in offsets:
                yy, xx = y + dy, x + dx
                if topology == "torus":
                    yy, xx = yy % rows, xx % cols
                if 0 <= yy < rows and 0 <= xx < cols and yy * cols + xx != i:
                    linked.add(yy * cols + xx)
            result[str(i)] = sorted(linked)
    return result


def _canonical_int_graph(raw_nodes: list[Any], raw_edges: list[Any]) -> tuple[list[int], list[tuple[int, int, int]]]:
    nodes_raw = [node.get("id") if isinstance(node, dict) else node for node in raw_nodes]
    edges_raw = [tuple(edge) for edge in raw_edges]
    if all(isinstance(n, int) or (isinstance(n, str) and n.lstrip("-").isdigit()) for n in nodes_raw):
        nodes = [int(n) for n in nodes_raw]
        edges = [(int(u), int(v), int(d)) for u, v, d in edges_raw]
        return nodes, edges
    id_map = {node: idx for idx, node in enumerate(nodes_raw)}
    nodes = [id_map[node] for node in nodes_raw]
    edges = [(id_map[u], id_map[v], int(d)) for u, v, d in edges_raw]
    return nodes, edges


def _model_canonical_sha256(witness_obj: dict[str, Any]) -> str:
    canonical = {
        "ii": witness_obj.get("ii"),
        "folded_mapping": witness_obj.get("folded_mapping"),
        "absolute_time_mapping": witness_obj.get("absolute_time_mapping"),
        "allocation": witness_obj.get("allocation"),
    }
    return _sha256_bytes(_canonical_json_bytes(canonical))


def _iqr(vals: list[float]) -> float | None:
    if not vals:
        return None
    if len(vals) < 2:
        return 0.0
    qs = statistics.quantiles(vals, n=4)
    return round(qs[2] - qs[0], 6)


def _summarize_primary_group(items: list[dict[str, Any]], variants: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    by_var: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in items:
        by_var[row["variant"]].append(row)

    summary: dict[str, dict[str, Any]] = {}
    for var in variants:
        rows = by_var.get(var, [])
        solved = [r for r in rows if r["solved_ok"]]
        inners = [r["inner_time_seconds"] for r in solved if r["inner_time_seconds"] is not None]
        walls = [r["wall_time_seconds"] for r in solved if r["wall_time_seconds"] is not None]
        cgroups = [r["cgroup_memory_peak_mib"] for r in rows if r.get("cgroup_memory_peak_mib") is not None]

        by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            by_case[r["case_id"]].append(r)
        unique_cases_solved = sum(1 for c_rows in by_case.values() if any(r["solved_ok"] for r in c_rows))
        solved_cases_majority = sum(
            1 for c_rows in by_case.values() if sum(1 for r in c_rows if r["solved_ok"]) > len(c_rows) / 2.0
        )

        summary[var] = {
            "solved_count": len(solved),
            "solved_cases_majority": solved_cases_majority,
            "unique_cases_solved": unique_cases_solved,
            "total_trials": len(rows),
            "total_cases": len(by_case),
            "par2_mean_s": round(statistics.mean(r["par2_s"] for r in rows), 6) if rows else None,
            "median_inner_s": round(statistics.median(inners), 6) if inners else None,
            "iqr_inner_s": _iqr(inners),
            "median_wall_s": round(statistics.median(walls), 6) if walls else None,
            "iqr_wall_s": _iqr(walls),
            "median_cgroup_mib": round(statistics.median(cgroups), 4) if cgroups else None,
            "max_cgroup_mib": round(max(cgroups), 4) if cgroups else None,
            "isolated_cgroup_count": sum(
                1
                for r in rows
                if r.get("cgroup_isolated") is True and r.get("cgroup_worker_membership_verified") is True
            ),
            "memory_max_8g_verified_count": sum(
                1 for r in rows if r.get("cgroup_memory_max_bytes") == MEMORY_MAX_BYTES
            ),
            "invalid_witness_count": sum(
                1
                for r in rows
                if r.get("search_status") == "PROVEN_FEASIBLE" and r.get("independent_validation") is not True
            ),
            "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
            "solver_seed_applied_true": sum(1 for r in rows if r.get("solver_seed_applied") is True),
        }
    return summary


def _compute_hypotheses_metrics(primary_rows: list[dict[str, Any]], summary_overall: dict[str, dict[str, Any]]) -> dict[str, Any]:
    by_cell = {(r["case_id"], r["variant"], r["rep"]): r for r in primary_rows}
    h1: dict[str, dict[str, Any]] = {}
    o6_summary = summary_overall.get("o6", {})
    for var in ("dir_g_lite_v2", "dir_g_lite_v2_nostab"):
        vs = summary_overall.get(var, {})
        paired_speedups: list[float] = []
        paired_par2_diffs: list[float] = []
        for (cid, v, rep), r in by_cell.items():
            if v != var:
                continue
            base = by_cell.get((cid, "o6", rep))
            if base is None:
                continue
            paired_par2_diffs.append(r["par2_s"] - base["par2_s"])
            if (
                r["solved_ok"]
                and base["solved_ok"]
                and r.get("inner_time_seconds")
                and base.get("inner_time_seconds")
            ):
                paired_speedups.append(base["inner_time_seconds"] / r["inner_time_seconds"])
        h1[var] = {
            "solved_count_delta_vs_o6": (
                (vs["solved_count"] - o6_summary["solved_count"])
                if vs.get("solved_count") is not None and o6_summary.get("solved_count") is not None
                else None
            ),
            "unique_cases_solved_delta_vs_o6": (
                (vs["unique_cases_solved"] - o6_summary["unique_cases_solved"])
                if vs.get("unique_cases_solved") is not None and o6_summary.get("unique_cases_solved") is not None
                else None
            ),
            "par2_mean_delta_vs_o6_s": (
                round(vs["par2_mean_s"] - o6_summary["par2_mean_s"], 6)
                if vs.get("par2_mean_s") is not None and o6_summary.get("par2_mean_s") is not None
                else None
            ),
            "paired_par2_diff_mean_s": (
                round(statistics.mean(paired_par2_diffs), 6) if paired_par2_diffs else None
            ),
            "paired_inner_speedup_median": (
                round(statistics.median(paired_speedups), 6) if paired_speedups else None
            ),
            "paired_both_solved_count": len(paired_speedups),
            "invalid_witness_count": vs.get("invalid_witness_count", 0),
        }

    v2_par2 = summary_overall.get("dir_g_lite_v2", {}).get("par2_mean_s")
    ns_par2 = summary_overall.get("dir_g_lite_v2_nostab", {}).get("par2_mean_s")
    twin_par2 = summary_overall.get("o6_sb_twin", {}).get("par2_mean_s")
    h2 = {
        "variants_compared": ["dir_g_lite_v2", "dir_g_lite_v2_nostab", "o6_sb_twin"],
        "solved_count_by_variant": {
            v: summary_overall.get(v, {}).get("solved_count")
            for v in ("dir_g_lite_v2", "dir_g_lite_v2_nostab", "o6_sb_twin")
        },
        "par2_mean_s_by_variant": {
            v: summary_overall.get(v, {}).get("par2_mean_s")
            for v in ("dir_g_lite_v2", "dir_g_lite_v2_nostab", "o6_sb_twin")
        },
        "dir_g_lite_v2_minus_nostab_par2_s": (
            round(v2_par2 - ns_par2, 6) if v2_par2 is not None and ns_par2 is not None else None
        ),
        "dir_g_lite_v2_minus_o6_sb_twin_par2_s": (
            round(v2_par2 - twin_par2, 6) if v2_par2 is not None and twin_par2 is not None else None
        ),
    }
    return {"H_primary_1": h1, "H_primary_2": h2}


def _recompute_primary_summaries(primary_rows: list[dict[str, Any]]) -> dict[str, Any]:
    summary_overall = _summarize_primary_group(primary_rows, PRIMARY_VARIANTS)
    fresh_rows = [r for r in primary_rows if not r["previously_touched_dec16"]]
    hist_rows = [r for r in primary_rows if r["previously_touched_dec16"]]
    summary_fresh = _summarize_primary_group(fresh_rows, PRIMARY_VARIANTS)
    summary_hist = _summarize_primary_group(hist_rows, PRIMARY_VARIANTS)

    by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in primary_rows:
        by_family[r["family"]].append(r)
    summary_by_family = {
        fam: _summarize_primary_group(rows, PRIMARY_VARIANTS)
        for fam, rows in sorted(by_family.items())
    }
    return {
        "summary_overall": summary_overall,
        "summary_stratified_18_fresh": summary_fresh,
        "summary_stratified_5_historical": summary_hist,
        "summary_by_family": summary_by_family,
        "hypotheses_metrics": _compute_hypotheses_metrics(primary_rows, summary_overall),
    }


def _recompute_set_phases_summaries(sp_rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_cell: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_var: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in sp_rows:
        by_cell[(r["case_id"], r["variant"])].append(r)
        by_var[r["variant"]].append(r)

    summary_by_case_variant: dict[str, dict[str, Any]] = {}
    for (cid, var), rows in sorted(by_cell.items()):
        solved = [r for r in rows if r["solved_ok"]]
        walls = [r["wall_time_seconds"] for r in rows if r.get("wall_time_seconds") is not None]
        conflicts = [r.get("total_conflicts") for r in rows]
        decisions = [r.get("total_decisions") for r in rows]
        sat_calls = [r.get("sat_calls") for r in rows]
        distinct_stats = len(
            {
                (r.get("total_conflicts"), r.get("total_decisions"))
                for r in rows
                if r.get("total_conflicts") is not None and r.get("total_decisions") is not None
            }
        )
        distinct_models = len(
            {r["model_canonical_sha256"] for r in solved if r.get("model_canonical_sha256") is not None}
        )
        summary_by_case_variant[f"{cid}__{var}"] = {
            "case_id": cid,
            "variant": var,
            "total_trials": len(rows),
            "solved_count": len(solved),
            "distinct_stats": distinct_stats,
            "distinct_models": distinct_models,
            "min_wall_s": round(min(walls), 6) if walls else None,
            "median_wall_s": round(statistics.median(walls), 6) if walls else None,
            "max_wall_s": round(max(walls), 6) if walls else None,
            "conflicts_list": conflicts,
            "decisions_list": decisions,
            "sat_calls_list": sat_calls,
            "invalid_witness_count": sum(
                1
                for r in rows
                if r.get("search_status") == "PROVEN_FEASIBLE" and r.get("independent_validation") is not True
            ),
            "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        }

    summary_by_variant: dict[str, dict[str, Any]] = {}
    for var in SET_PHASES_VARIANTS:
        rows = by_var.get(var, [])
        solved = [r for r in rows if r["solved_ok"]]
        walls = [r["wall_time_seconds"] for r in rows if r.get("wall_time_seconds") is not None]
        cgroups = [r["cgroup_memory_peak_mib"] for r in rows if r.get("cgroup_memory_peak_mib") is not None]
        summary_by_variant[var] = {
            "total_trials": len(rows),
            "solved_count": len(solved),
            "median_wall_s": round(statistics.median(walls), 6) if walls else None,
            "iqr_wall_s": _iqr(walls),
            "median_cgroup_mib": round(statistics.median(cgroups), 4) if cgroups else None,
            "max_cgroup_mib": round(max(cgroups), 4) if cgroups else None,
            "isolated_cgroup_count": sum(
                1
                for r in rows
                if r.get("cgroup_isolated") is True and r.get("cgroup_worker_membership_verified") is True
            ),
            "memory_max_8g_verified_count": sum(
                1 for r in rows if r.get("cgroup_memory_max_bytes") == MEMORY_MAX_BYTES
            ),
            "invalid_witness_count": sum(
                1
                for r in rows
                if r.get("search_status") == "PROVEN_FEASIBLE" and r.get("independent_validation") is not True
            ),
            "solver_seed_applied_true": sum(1 for r in rows if r.get("solver_seed_applied") is True),
            "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        }

    return {
        "summary_by_case_variant": summary_by_case_variant,
        "summary_by_variant": summary_by_variant,
    }


def _relative_trial_dir(campaign_dir: Path, row: dict[str, Any]) -> Path:
    """Resolve trial directory strictly relative to campaign_dir (never raw VM paths)."""
    if row["track"] == "primary":
        return campaign_dir / "trials" / f"{row['case_id']}__{row['variant']}__r{row['rep']}"
    return campaign_dir / "set_phases_track" / "trials" / f"{row['case_id']}__{row['variant']}__s{row['seed']}"


def _load_independent_validators():
    oracle_str = str(ORACLE_ROOT)
    val_str = str(VALIDATOR_DIR)
    if oracle_str not in sys.path:
        sys.path.insert(0, oracle_str)
    if val_str not in sys.path:
        sys.path.insert(0, val_str)
    import stage6_validator as s6v  # type: ignore[import-not-found]
    import strict_ra_validator as srv  # type: ignore[import-not-found]

    return srv, s6v


def _verify_manifests(errors: list[str]) -> dict[str, Any]:
    freeze_bytes = FREEZE_MANIFEST.read_bytes()
    freeze_sha = _sha256_bytes(freeze_bytes)
    if freeze_sha != EXPECTED_FREEZE_MANIFEST_SHA256:
        errors.append(
            f"HOLDOUT_FREEZE_MANIFEST.json sha256 mismatch: {freeze_sha} != {EXPECTED_FREEZE_MANIFEST_SHA256}"
        )
    freeze = json.loads(freeze_bytes.decode())
    if freeze.get("holdout_sha256") != EXPECTED_HOLDOUT_SHA256:
        errors.append(
            f"freeze.holdout_sha256 mismatch: {freeze.get('holdout_sha256')} != {EXPECTED_HOLDOUT_SHA256}"
        )

    v3_bytes = V3_MANIFEST.read_bytes()
    v3_sha = _sha256_bytes(v3_bytes)
    v3 = json.loads(v3_bytes.decode())
    all_cases = v3.get("cases", [])
    holdout_cases = [c for c in all_cases if c.get("split") == "holdout"]
    if len(holdout_cases) != EXPECTED_HOLDOUT_COUNT:
        errors.append(f"expected {EXPECTED_HOLDOUT_COUNT} holdout cases in V3 manifest, got {len(holdout_cases)}")

    holdout_sha = _sha256_bytes(_canonical_json_bytes(holdout_cases))
    if holdout_sha != EXPECTED_HOLDOUT_SHA256:
        errors.append(f"holdout_cases sha256 mismatch: {holdout_sha} != {EXPECTED_HOLDOUT_SHA256}")

    freeze_by_id = {entry["case_id"]: entry for entry in freeze.get("cases", [])}
    holdout_by_id = {c["case_id"]: c for c in holdout_cases}
    if set(freeze_by_id) != set(holdout_by_id):
        errors.append("case_id set differs between HOLDOUT_FREEZE_MANIFEST and CHALLENGE_SET_MANIFEST_V3")

    verified_holdout_sha_count = 0
    for cid, case in holdout_by_id.items():
        freeze_entry = freeze_by_id.get(cid)
        if freeze_entry is None:
            continue
        case_copy = {k: v for k, v in case.items() if k != "input_sha256"}
        computed_sha = _sha256_bytes(_canonical_json_bytes(case_copy))
        if computed_sha != case.get("input_sha256"):
            errors.append(f"manifest case {cid}: computed input_sha256 {computed_sha} != {case.get('input_sha256')}")
            continue
        if computed_sha != freeze_entry.get("input_sha256"):
            errors.append(
                f"manifest case {cid}: computed input_sha256 {computed_sha} != freeze {freeze_entry.get('input_sha256')}"
            )
            continue
        if case.get("canonical_fingerprint") != freeze_entry.get("canonical_fingerprint"):
            errors.append(
                f"manifest case {cid}: canonical_fingerprint mismatch vs freeze manifest"
            )
            continue
        verified_holdout_sha_count += 1

    dev_by_id = {c["case_id"]: c for c in all_cases if c.get("split") == "dev"}
    return {
        "freeze_manifest_sha256": freeze_sha,
        "v3_manifest_sha256": v3_sha,
        "holdout_sha256": holdout_sha,
        "holdout_cases_by_id": holdout_by_id,
        "dev_cases_by_id": dev_by_id,
        "verified_holdout_sha_count": verified_holdout_sha_count,
    }


def _verify_cgroup_proof(
    campaign_dir: Path, *, is_smoke_dev: bool, errors: list[str]
) -> dict[str, Any]:
    proof_path = campaign_dir / "wp52_linux_cgroup_proof.json"
    if not proof_path.exists():
        if is_smoke_dev:
            return {"present": False, "status": "SKIPPED_SMOKE_DEV"}
        errors.append("missing wp52_linux_cgroup_proof.json")
        return {"present": False, "status": "MISSING"}

    try:
        proof = _load_json(proof_path)
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"failed to read wp52_linux_cgroup_proof.json: {exc}")
        return {"present": True, "status": "PARSE_ERROR"}

    if not isinstance(proof, dict):
        errors.append("wp52_linux_cgroup_proof.json must be a JSON object")
        return {"present": True, "status": "INVALID"}

    if proof.get("preflight_passed") is not True:
        errors.append(f"wp52_linux_cgroup_proof.json preflight_passed={proof.get('preflight_passed')!r} != True")
    if proof.get("memory_max_bytes") != MEMORY_MAX_BYTES:
        errors.append(
            f"wp52_linux_cgroup_proof.json memory_max_bytes={proof.get('memory_max_bytes')!r} != {MEMORY_MAX_BYTES}"
        )

    outer = proof.get("outer_scope_check")
    if not isinstance(outer, dict):
        errors.append("wp52_linux_cgroup_proof.json missing outer_scope_check")
    else:
        if outer.get("memory_max_bytes") != MEMORY_MAX_BYTES:
            errors.append(
                f"cgroup proof outer_scope_check memory_max_bytes={outer.get('memory_max_bytes')!r} != {MEMORY_MAX_BYTES}"
            )
        if outer.get("cpus_allowed_list") != "0":
            errors.append(
                f"cgroup proof outer_scope_check cpus_allowed_list={outer.get('cpus_allowed_list')!r} != '0'"
            )

    high = proof.get("high_trial")
    low = proof.get("low_trial")
    if not isinstance(high, dict) or not isinstance(low, dict):
        errors.append("wp52_linux_cgroup_proof.json missing high_trial or low_trial")
        return {"present": True, "status": "INVALID"}

    for label, entry in (("high_trial", high), ("low_trial", low)):
        if entry.get("cgroup_isolated") is not True:
            errors.append(f"cgroup proof {label}.cgroup_isolated={entry.get('cgroup_isolated')!r} != True")
        if entry.get("cgroup_worker_membership_verified") is not True:
            errors.append(
                f"cgroup proof {label}.cgroup_worker_membership_verified={entry.get('cgroup_worker_membership_verified')!r} != True"
            )
        if entry.get("cgroup_memory_max_bytes") != MEMORY_MAX_BYTES:
            errors.append(
                f"cgroup proof {label}.cgroup_memory_max_bytes={entry.get('cgroup_memory_max_bytes')!r} != {MEMORY_MAX_BYTES}"
            )
        if not entry.get("cgroup_identity"):
            errors.append(f"cgroup proof {label}.cgroup_identity is empty/missing")

    if high.get("cgroup_identity") and low.get("cgroup_identity") and high.get("cgroup_identity") == low.get("cgroup_identity"):
        errors.append("cgroup proof high_trial and low_trial have identical cgroup_identity")

    high_peak = high.get("cgroup_peak_bytes")
    low_peak = low.get("cgroup_peak_bytes")
    if not isinstance(high_peak, (int, float)) or not isinstance(low_peak, (int, float)):
        errors.append("cgroup proof high_trial/low_trial cgroup_peak_bytes missing or non-numeric")
    elif not (high_peak > low_peak + MIN_PREFLIGHT_PEAK_DROP_BYTES):
        errors.append(
            f"cgroup proof peak drop check failed: high={high_peak}, low={low_peak}, min_delta={MIN_PREFLIGHT_PEAK_DROP_BYTES}"
        )

    return {
        "present": True,
        "preflight_passed": proof.get("preflight_passed"),
        "memory_max_bytes": proof.get("memory_max_bytes"),
        "high_peak_bytes": high_peak,
        "low_peak_bytes": low_peak,
    }


def verify_campaign(
    campaign_dir: Path,
    *,
    allow_smoke_dev: bool = False,
) -> dict[str, Any]:
    campaign_dir = campaign_dir.resolve()
    errors: list[str] = []

    if not campaign_dir.is_dir():
        return {
            "passed": False,
            "campaign_dir": str(campaign_dir),
            "allow_smoke_dev": allow_smoke_dev,
            "errors": [f"campaign_dir does not exist or is not a directory: {campaign_dir}"],
        }

    meta_path = campaign_dir / "campaign_meta.json"
    if not meta_path.exists():
        errors.append("missing campaign_meta.json")
        meta: dict[str, Any] = {}
    else:
        try:
            meta = _load_json(meta_path)
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"failed to parse campaign_meta.json: {exc}")
            meta = {}

    is_smoke_dev = bool(meta.get("smoke_dev") is True)
    if is_smoke_dev and not allow_smoke_dev:
        errors.append("campaign_meta.json has smoke_dev=True but --allow-smoke-dev was not passed")

    if meta:
        if meta.get("work_package") != "WP52":
            errors.append(f"campaign_meta.work_package={meta.get('work_package')!r} != 'WP52'")
        if not is_smoke_dev:
            if meta.get("track") != "all":
                errors.append(f"campaign_meta.track={meta.get('track')!r} != 'all'")
            if meta.get("register_count") != 4:
                errors.append(f"campaign_meta.register_count={meta.get('register_count')!r} != 4")
            if meta.get("wall_timeout_s") != 30.0:
                errors.append(f"campaign_meta.wall_timeout_s={meta.get('wall_timeout_s')!r} != 30.0")
            if meta.get("ra_timeout_s") != 2.0:
                errors.append(f"campaign_meta.ra_timeout_s={meta.get('ra_timeout_s')!r} != 2.0")

    manifest_info = _verify_manifests(errors)
    if meta:
        if is_smoke_dev:
            if meta.get("manifest_sha256") != manifest_info["v3_manifest_sha256"]:
                errors.append("campaign_meta.manifest_sha256 does not match V3 manifest sha256")
            if meta.get("holdout_sha256") is not None:
                errors.append(f"smoke_dev campaign_meta.holdout_sha256 must be None, got {meta.get('holdout_sha256')!r}")
        else:
            if meta.get("manifest_sha256") != EXPECTED_FREEZE_MANIFEST_SHA256:
                errors.append("campaign_meta.manifest_sha256 does not match HOLDOUT_FREEZE_MANIFEST sha256")
            if meta.get("holdout_sha256") != EXPECTED_HOLDOUT_SHA256:
                errors.append("campaign_meta.holdout_sha256 does not match EXPECTED_HOLDOUT_SHA256")

    cgroup_summary = _verify_cgroup_proof(campaign_dir, is_smoke_dev=is_smoke_dev, errors=errors)
    enforce_cgroup_trials = (not is_smoke_dev) or cgroup_summary.get("present") is True

    # Verify inputs/<case_id>.json strictly relative to campaign_dir
    inputs_dir = campaign_dir / "inputs"
    if is_smoke_dev:
        expected_cases_by_id = {
            cid: manifest_info["dev_cases_by_id"][cid]
            for cid in SMOKE_DEV_CASES
            if cid in manifest_info["dev_cases_by_id"]
        }
        expected_min_ii_cap = 12
    else:
        expected_cases_by_id = manifest_info["holdout_cases_by_id"]
        expected_min_ii_cap = 30

    loaded_inputs: dict[str, dict[str, Any]] = {}
    if not inputs_dir.is_dir():
        errors.append("missing inputs/ directory")
    else:
        actual_input_stems = {p.stem for p in inputs_dir.glob("*.json")}
        if actual_input_stems != set(expected_cases_by_id):
            errors.append(
                f"inputs/ case set mismatch: missing={sorted(set(expected_cases_by_id) - actual_input_stems)}, "
                f"extra={sorted(actual_input_stems - set(expected_cases_by_id))}"
            )
        reg_count_expected = meta.get("register_count", 4)
        for cid, mcase in expected_cases_by_id.items():
            in_path = inputs_dir / f"{cid}.json"
            if not in_path.exists():
                continue
            try:
                raw_bytes = in_path.read_bytes()
                in_sha = _sha256_bytes(raw_bytes)
                payload = json.loads(raw_bytes.decode())
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"inputs/{cid}.json parse error: {exc}")
                continue
            arch = mcase["architecture"]
            expected_arch = {
                "rows": int(arch["rows"]),
                "cols": int(arch["cols"]),
                "topology": arch["topology"],
                "latency": int(arch.get("latency", 1)),
            }
            expected_conns = _build_connections(arch)
            expected_max_ii = max(expected_min_ii_cap, int(mcase.get("target_ii", 1)))
            if payload.get("case_id") != cid:
                errors.append(f"inputs/{cid}.json case_id mismatch")
            if payload.get("family") != mcase["family"]:
                errors.append(f"inputs/{cid}.json family mismatch")
            if payload.get("split") != mcase["split"]:
                errors.append(f"inputs/{cid}.json split mismatch")
            if payload.get("nodes") != mcase["nodes"]:
                errors.append(f"inputs/{cid}.json nodes mismatch vs V3 manifest")
            if payload.get("edges") != mcase["edges"]:
                errors.append(f"inputs/{cid}.json edges mismatch vs V3 manifest")
            if payload.get("architecture") != expected_arch:
                errors.append(f"inputs/{cid}.json architecture mismatch vs V3 manifest")
            if payload.get("connections") != expected_conns:
                errors.append(f"inputs/{cid}.json connections mismatch vs expected topology")
            if payload.get("max_ii") != expected_max_ii:
                errors.append(f"inputs/{cid}.json max_ii={payload.get('max_ii')!r} != {expected_max_ii}")
            if payload.get("register_count") != reg_count_expected:
                errors.append(
                    f"inputs/{cid}.json register_count={payload.get('register_count')!r} != {reg_count_expected}"
                )
            if payload.get("manifest_input_sha256") != mcase["input_sha256"]:
                errors.append(f"inputs/{cid}.json manifest_input_sha256 mismatch")
            if payload.get("canonical_fingerprint") != mcase["canonical_fingerprint"]:
                errors.append(f"inputs/{cid}.json canonical_fingerprint mismatch")

            c_nodes, c_edges = _canonical_int_graph(payload.get("nodes", []), payload.get("edges", []))
            c_links = {int(k): set(map(int, v)) for k, v in (payload.get("connections") or {}).items()}
            topo_hash = _canonical_topology_hash(expected_arch["rows"], expected_arch["cols"], c_links)
            unsat_ev = mcase.get("unsat_evidence") or {}
            loaded_inputs[cid] = {
                "payload": payload,
                "exported_sha": in_sha,
                "manifest_input_sha256": mcase["input_sha256"],
                "manifest_unsat_classification": (
                    unsat_ev.get("classification") if isinstance(unsat_ev, dict) else None
                ),
                "nodes": c_nodes,
                "edges": c_edges,
                "links": c_links,
                "topology_hash": topo_hash,
                "max_ii": expected_max_ii,
                "register_count": int(reg_count_expected),
            }

    # Load and validate raw_trials.jsonl, results_wp52_primary.json, results_wp52_set_phases.json
    raw_path = campaign_dir / "raw_trials.jsonl"
    primary_path = campaign_dir / "results_wp52_primary.json"
    sp_path = campaign_dir / "results_wp52_set_phases.json"

    raw_rows: list[dict[str, Any]] = []
    if not raw_path.exists():
        errors.append("missing raw_trials.jsonl")
    else:
        for idx, line in enumerate(raw_path.read_text().splitlines(), 1):
            if not line.strip():
                errors.append(f"raw_trials.jsonl empty line at line {idx}")
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"raw_trials.jsonl corrupt JSON at line {idx}: {exc}")
                continue
            if not isinstance(obj, dict) or "trial_id" not in obj:
                errors.append(f"raw_trials.jsonl invalid row at line {idx}")
                continue
            raw_rows.append(obj)

    primary_json: dict[str, Any] = {}
    if not primary_path.exists():
        errors.append("missing results_wp52_primary.json")
    else:
        try:
            primary_json = _load_json(primary_path)
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"failed to parse results_wp52_primary.json: {exc}")

    sp_json: dict[str, Any] = {}
    if not sp_path.exists():
        errors.append("missing results_wp52_set_phases.json")
    else:
        try:
            sp_json = _load_json(sp_path)
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"failed to parse results_wp52_set_phases.json: {exc}")

    if is_smoke_dev:
        expected_primary_ids = {
            f"primary:{cid}:{var}:r{rep}"
            for cid in SMOKE_DEV_CASES
            for var in PRIMARY_VARIANTS
            for rep in range(1, len(SMOKE_REP_SEEDS) + 1)
        }
        expected_sp_ids = {
            f"set_phases:{cid}:{var}:s{seed}"
            for cid in SMOKE_SET_PHASES_CASES
            for var in SET_PHASES_VARIANTS
            for seed in SMOKE_SET_PHASES_SEEDS
        }
    else:
        expected_primary_ids = {
            f"primary:{cid}:{var}:r{rep}"
            for cid in manifest_info["holdout_cases_by_id"]
            for var in PRIMARY_VARIANTS
            for rep in range(1, len(REP_SEEDS) + 1)
        }
        expected_sp_ids = {
            f"set_phases:{cid}:{var}:s{seed}"
            for cid in SET_PHASES_CASES
            for var in SET_PHASES_VARIANTS
            for seed in SET_PHASES_SEEDS
        }

    raw_primary_rows = [r for r in raw_rows if r.get("track") == "primary"]
    raw_sp_rows = [r for r in raw_rows if r.get("track") == "set_phases"]
    other_track_rows = [r for r in raw_rows if r.get("track") not in ("primary", "set_phases")]
    if other_track_rows:
        errors.append(f"raw_trials.jsonl has {len(other_track_rows)} rows with unexpected track")

    raw_primary_by_id: dict[str, dict[str, Any]] = {}
    for r in raw_primary_rows:
        tid = r["trial_id"]
        if tid in raw_primary_by_id:
            errors.append(f"raw_trials.jsonl duplicate primary trial_id: {tid}")
        raw_primary_by_id[tid] = r

    raw_sp_by_id: dict[str, dict[str, Any]] = {}
    for r in raw_sp_rows:
        tid = r["trial_id"]
        if tid in raw_sp_by_id:
            errors.append(f"raw_trials.jsonl duplicate set_phases trial_id: {tid}")
        raw_sp_by_id[tid] = r

    if set(raw_primary_by_id) != expected_primary_ids:
        errors.append(
            f"raw_trials.jsonl primary trial_id mismatch: got={len(raw_primary_by_id)} expected={len(expected_primary_ids)} "
            f"missing={len(expected_primary_ids - set(raw_primary_by_id))} extra={len(set(raw_primary_by_id) - expected_primary_ids)}"
        )
    if set(raw_sp_by_id) != expected_sp_ids:
        errors.append(
            f"raw_trials.jsonl set_phases trial_id mismatch: got={len(raw_sp_by_id)} expected={len(expected_sp_ids)} "
            f"missing={len(expected_sp_ids - set(raw_sp_by_id))} extra={len(set(raw_sp_by_id) - expected_sp_ids)}"
        )

    primary_trials = primary_json.get("trials") if isinstance(primary_json, dict) else None
    if not isinstance(primary_trials, list):
        errors.append("results_wp52_primary.json missing 'trials' list")
        primary_trials = []
    primary_by_id: dict[str, dict[str, Any]] = {}
    for r in primary_trials:
        tid = r.get("trial_id")
        if tid in primary_by_id:
            errors.append(f"results_wp52_primary.json duplicate trial_id: {tid}")
        if isinstance(tid, str):
            primary_by_id[tid] = r
    if set(primary_by_id) != expected_primary_ids:
        errors.append(
            f"results_wp52_primary.json trial_id set mismatch: got={len(primary_by_id)} expected={len(expected_primary_ids)}"
        )
    for tid in set(primary_by_id) & set(raw_primary_by_id):
        if primary_by_id[tid] != raw_primary_by_id[tid]:
            errors.append(f"primary parity mismatch vs raw_trials.jsonl for {tid}")

    sp_trials = sp_json.get("trials") if isinstance(sp_json, dict) else None
    if not isinstance(sp_trials, list):
        errors.append("results_wp52_set_phases.json missing 'trials' list")
        sp_trials = []
    sp_by_id: dict[str, dict[str, Any]] = {}
    for r in sp_trials:
        tid = r.get("trial_id")
        if tid in sp_by_id:
            errors.append(f"results_wp52_set_phases.json duplicate trial_id: {tid}")
        if isinstance(tid, str):
            sp_by_id[tid] = r
    if set(sp_by_id) != expected_sp_ids:
        errors.append(
            f"results_wp52_set_phases.json trial_id set mismatch: got={len(sp_by_id)} expected={len(expected_sp_ids)}"
        )
    for tid in set(sp_by_id) & set(raw_sp_by_id):
        if sp_by_id[tid] != raw_sp_by_id[tid]:
            errors.append(f"set_phases parity mismatch vs raw_trials.jsonl for {tid}")

    # Load independent validators (zero solver calls)
    srv, s6v = _load_independent_validators()

    all_rows = list(raw_primary_by_id.values()) + list(raw_sp_by_id.values())
    proven_feasible_count = 0
    revalidated_witness_count = 0
    revalidation_failed_count = 0
    cgroup_verified_count = 0
    mem_max_verified_count = 0
    primary_seed_false_count = 0
    sp_seed_true_count = 0

    wall_timeout_s = float(meta.get("wall_timeout_s", 30.0))
    for row in all_rows:
        tid = row["trial_id"]
        cid = row["case_id"]
        track = row["track"]
        trial_dir = _relative_trial_dir(campaign_dir, row)
        if not trial_dir.is_dir():
            errors.append(f"{tid}: missing relative trial directory {trial_dir.relative_to(campaign_dir)}")
            continue

        in_info = loaded_inputs.get(cid)
        if in_info is None:
            errors.append(f"{tid}: missing input metadata for case {cid}")
            continue

        if row.get("manifest_input_sha256") != in_info["manifest_input_sha256"]:
            errors.append(f"{tid}: manifest_input_sha256 mismatch")
        if row.get("exported_input_sha256") != in_info["exported_sha"]:
            errors.append(f"{tid}: exported_input_sha256 mismatch vs inputs/{cid}.json")
        if row.get("previously_touched_dec16") != (cid in HISTORICAL_DEC16_CASES):
            errors.append(f"{tid}: previously_touched_dec16 mismatch")
        if row.get("manifest_unsat_classification") != in_info["manifest_unsat_classification"]:
            errors.append(f"{tid}: manifest_unsat_classification mismatch")
        if row.get("canonical_topology_hash") is not None and row.get("canonical_topology_hash") != in_info["topology_hash"]:
            errors.append(f"{tid}: canonical_topology_hash mismatch")

        if track == "primary":
            if row.get("solver_seed_applied") is not False or row.get("phase_seeding_mode") is not None:
                errors.append(
                    f"{tid}: primary trial violated seed rule "
                    f"(solver_seed_applied={row.get('solver_seed_applied')!r}, phase_seeding_mode={row.get('phase_seeding_mode')!r})"
                )
            else:
                primary_seed_false_count += 1
        else:
            if row.get("solver_seed_applied") is not True or row.get("phase_seeding_mode") != "pysat_set_phases":
                errors.append(
                    f"{tid}: set_phases trial violated seed rule "
                    f"(solver_seed_applied={row.get('solver_seed_applied')!r}, phase_seeding_mode={row.get('phase_seeding_mode')!r})"
                )
            else:
                sp_seed_true_count += 1

        cg_ok = row.get("cgroup_isolated") is True and row.get("cgroup_worker_membership_verified") is True
        mm_ok = row.get("cgroup_memory_max_bytes") == MEMORY_MAX_BYTES and row.get("outer_memory_max_bytes") == MEMORY_MAX_BYTES
        if cg_ok:
            cgroup_verified_count += 1
        if mm_ok:
            mem_max_verified_count += 1
        if enforce_cgroup_trials:
            if not cg_ok:
                errors.append(
                    f"{tid}: cgroup isolation not verified (isolated={row.get('cgroup_isolated')!r}, "
                    f"membership={row.get('cgroup_worker_membership_verified')!r})"
                )
            if not mm_ok:
                errors.append(
                    f"{tid}: MemoryMax=8G not verified (cgroup={row.get('cgroup_memory_max_bytes')!r}, "
                    f"outer={row.get('outer_memory_max_bytes')!r})"
                )

        rec_path = trial_dir / "trial_record.json"
        rec: dict[str, Any] = {}
        if not rec_path.exists():
            if row.get("status") != "OUTER_TIMEOUT":
                errors.append(f"{tid}: missing trial_record.json for non-OUTER_TIMEOUT status={row.get('status')!r}")
        else:
            try:
                rec = _load_json(rec_path)
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"{tid}: corrupt trial_record.json: {exc}")
                continue

            if rec.get("input_sha256") != in_info["exported_sha"]:
                errors.append(f"{tid}: trial_record.input_sha256 mismatch vs inputs/{cid}.json")
            if rec.get("canonical_topology_hash") != in_info["topology_hash"]:
                errors.append(f"{tid}: trial_record.canonical_topology_hash mismatch vs expected topology hash")

            parity_fields = (
                "search_status",
                "independent_validation",
                "verified_feasible_ii",
                "witness_sha256",
                "canonical_topology_hash",
                "cgroup_isolated",
                "cgroup_worker_membership_verified",
                "cgroup_memory_max_bytes",
                "minimum_ii",
                "inner_time_seconds",
                "wall_time_seconds",
            )
            for field in parity_fields:
                if row.get(field) != rec.get(field):
                    errors.append(
                        f"{tid}: field {field!r} mismatch between raw_trials.jsonl ({row.get(field)!r}) "
                        f"and trial_record.json ({rec.get(field)!r})"
                    )

            if track == "primary":
                expected_rec_seed_vals = (False,) if rec.get("search_status") is not None else (False, None)
                if rec.get("solver_seed_applied") not in expected_rec_seed_vals or rec.get("phase_seeding_mode") is not None:
                    errors.append(
                        f"{tid}: trial_record.solver_seed_applied={rec.get('solver_seed_applied')!r} "
                        f"or phase_seeding_mode={rec.get('phase_seeding_mode')!r} invalid for primary"
                    )
            else:
                if rec.get("solver_seed_applied") is not True or rec.get("phase_seeding_mode") != "pysat_set_phases":
                    errors.append(f"{tid}: trial_record set_phases seeding metadata invalid")
                for sp_field in ("sat_calls", "set_phases_invocations", "total_conflicts", "total_decisions"):
                    if row.get(sp_field) != rec.get(sp_field):
                        errors.append(f"{tid}: field {sp_field!r} mismatch vs trial_record.json")

        for source_name, obj in (("row", row), ("trial_record", rec)):
            if not obj:
                continue
            vf_ii = obj.get("verified_feasible_ii")
            cert_ii = obj.get("independently_certified_minimum_ii")
            if type(vf_ii) is not int or vf_ii != 1:
                if cert_ii is not None:
                    errors.append(
                        f"{tid}: {source_name}.independently_certified_minimum_ii={cert_ii!r} "
                        f"must be None when verified_feasible_ii={vf_ii!r}"
                    )
            elif obj.get("independent_validation") is True and (type(cert_ii) is not int or cert_ii != 1):
                errors.append(
                    f"{tid}: {source_name}.independently_certified_minimum_ii={cert_ii!r} "
                    f"expected 1 when verified_feasible_ii==1 and independent_validation is True"
                )
        if rec and row.get("independently_certified_minimum_ii") != rec.get("independently_certified_minimum_ii"):
            errors.append(
                f"{tid}: independently_certified_minimum_ii mismatch between row and trial_record.json"
            )

        expected_solved_ok = bool(row.get("status") == "PROVEN_FEASIBLE" and row.get("independent_validation") is True)
        if row.get("solved_ok") != expected_solved_ok:
            errors.append(f"{tid}: solved_ok={row.get('solved_ok')!r} != expected {expected_solved_ok!r}")
        if row.get("search_status") == "PROVEN_FEASIBLE" and row.get("independent_validation") is not True:
            errors.append(
                f"{tid}: invalid witness detected (search_status=PROVEN_FEASIBLE, "
                f"independent_validation={row.get('independent_validation')!r})"
            )
        par2_base = row.get("wall_time_seconds") if row.get("wall_time_seconds") is not None else row.get("outer_wall_s")
        expected_par2 = round(float(par2_base), 6) if expected_solved_ok else round(2.0 * wall_timeout_s, 6)
        if row.get("par2_s") is None or abs(float(row["par2_s"]) - expected_par2) > 1e-6:
            errors.append(f"{tid}: par2_s={row.get('par2_s')!r} != expected {expected_par2!r}")

        is_proven = (
            row.get("search_status") == "PROVEN_FEASIBLE"
            or row.get("status") == "PROVEN_FEASIBLE"
            or row.get("solved_ok") is True
        )
        if not is_proven:
            if row.get("model_canonical_sha256") is not None:
                errors.append(f"{tid}: unsolved trial must have model_canonical_sha256=None")
            continue

        proven_feasible_count += 1
        witness_path = trial_dir / "witness.json"
        if not witness_path.exists():
            revalidation_failed_count += 1
            errors.append(f"{tid}: PROVEN_FEASIBLE trial missing witness.json")
            continue

        wit_bytes = witness_path.read_bytes()
        wit_sha = _sha256_bytes(wit_bytes)
        if wit_sha != row.get("witness_sha256") or (rec and wit_sha != rec.get("witness_sha256")):
            revalidation_failed_count += 1
            errors.append(f"{tid}: witness_sha256 mismatch on disk ({wit_sha}) vs record ({row.get('witness_sha256')})")
            continue

        try:
            wit = json.loads(wit_bytes.decode())
        except json.JSONDecodeError as exc:
            revalidation_failed_count += 1
            errors.append(f"{tid}: witness.json corrupt JSON: {exc}")
            continue

        if expected_solved_ok:
            expected_model_sha = _model_canonical_sha256(wit)
            if row.get("model_canonical_sha256") != expected_model_sha:
                errors.append(
                    f"{tid}: model_canonical_sha256 mismatch: row={row.get('model_canonical_sha256')} != computed={expected_model_sha}"
                )

        prob = srv.ProblemSpec(
            nodes=list(in_info["nodes"]),
            opcodes={n: "add" for n in in_info["nodes"]},
            branch_nodes=[],
            edges=list(in_info["edges"]),
            livein_nodes=set(),
            liveout_nodes=set(),
            livein_edges=[],
            liveout_edges=[],
            constants_by_dst={},
            neighbors=in_info["links"],
        )
        try:
            ii, mapping = srv.validate_abstract_placement(prob, wit, max_ii=in_info["max_ii"])
            s6v.check_allocation(prob, wit, mapping, ii, in_info["register_count"])
        except Exception as exc:
            revalidation_failed_count += 1
            errors.append(f"{tid}: independent witness re-validation FAILED: {type(exc).__name__}: {exc}")
            continue

        if ii != row.get("verified_feasible_ii"):
            revalidation_failed_count += 1
            errors.append(f"{tid}: validated II={ii} != row.verified_feasible_ii={row.get('verified_feasible_ii')!r}")
            continue

        if row.get("solved_ok") is not True or row.get("independent_validation") is not True:
            revalidation_failed_count += 1
            errors.append(f"{tid}: witness passed independent validation but solved_ok/independent_validation not True")
            continue

        revalidated_witness_count += 1

    if isinstance(primary_json, dict) and primary_trials:
        if primary_json.get("total_trials") != len(primary_trials):
            errors.append(
                f"results_wp52_primary.json total_trials={primary_json.get('total_trials')!r} != {len(primary_trials)}"
            )
        if primary_json.get("smoke_dev") != is_smoke_dev:
            errors.append("results_wp52_primary.json smoke_dev mismatch vs campaign_meta.json")
        if primary_json.get("manifest_sha256") != meta.get("manifest_sha256"):
            errors.append("results_wp52_primary.json manifest_sha256 mismatch vs campaign_meta.json")
        if primary_json.get("holdout_sha256") != meta.get("holdout_sha256"):
            errors.append("results_wp52_primary.json holdout_sha256 mismatch vs campaign_meta.json")
        recomputed_primary = _recompute_primary_summaries(primary_trials)
        for key in (
            "summary_overall",
            "summary_stratified_18_fresh",
            "summary_stratified_5_historical",
            "summary_by_family",
            "hypotheses_metrics",
        ):
            if primary_json.get(key) != recomputed_primary[key]:
                errors.append(f"results_wp52_primary.json {key} does not match recomputed summary from trials")

    if isinstance(sp_json, dict) and sp_trials:
        if sp_json.get("total_trials") != len(sp_trials):
            errors.append(
                f"results_wp52_set_phases.json total_trials={sp_json.get('total_trials')!r} != {len(sp_trials)}"
            )
        if sp_json.get("smoke_dev") != is_smoke_dev:
            errors.append("results_wp52_set_phases.json smoke_dev mismatch vs campaign_meta.json")
        if sp_json.get("manifest_sha256") != meta.get("manifest_sha256"):
            errors.append("results_wp52_set_phases.json manifest_sha256 mismatch vs campaign_meta.json")
        if sp_json.get("holdout_sha256") != meta.get("holdout_sha256"):
            errors.append("results_wp52_set_phases.json holdout_sha256 mismatch vs campaign_meta.json")
        recomputed_sp = _recompute_set_phases_summaries(sp_trials)
        for key in ("summary_by_case_variant", "summary_by_variant"):
            if sp_json.get(key) != recomputed_sp[key]:
                errors.append(f"results_wp52_set_phases.json {key} does not match recomputed summary from trials")

    return {
        "schema_version": 1,
        "passed": len(errors) == 0,
        "campaign_dir": str(campaign_dir),
        "allow_smoke_dev": allow_smoke_dev,
        "smoke_dev": is_smoke_dev,
        "manifest_verified_holdout_count": manifest_info["verified_holdout_sha_count"],
        "cgroup_proof": cgroup_summary,
        "primary_trial_count": len(raw_primary_by_id),
        "set_phases_trial_count": len(raw_sp_by_id),
        "primary_solver_seed_applied_false_count": primary_seed_false_count,
        "set_phases_solver_seed_applied_true_count": sp_seed_true_count,
        "cgroup_isolated_verified_count": cgroup_verified_count,
        "memory_max_8g_verified_count": mem_max_verified_count,
        "proven_feasible_count": proven_feasible_count,
        "revalidated_witness_count": revalidated_witness_count,
        "invalid_witness_count": revalidation_failed_count,
        "error_count": len(errors),
        "errors": errors,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign-dir", type=Path, required=True, help="Path to WP52 campaign output directory.")
    parser.add_argument(
        "--allow-smoke-dev",
        action="store_true",
        help="Allow verifying --smoke-dev outputs (8+2 dev trials, optional cgroup proof).",
    )
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to write verification summary JSON.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    summary = verify_campaign(args.campaign_dir, allow_smoke_dev=args.allow_smoke_dev)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")

    status_word = "PASS" if summary.get("passed") else "FAIL"
    print(
        f"[WP52-VERIFY] {status_word} | primary={summary.get('primary_trial_count', 0)} "
        f"set_phases={summary.get('set_phases_trial_count', 0)} "
        f"revalidated_witnesses={summary.get('revalidated_witness_count', 0)}/"
        f"{summary.get('proven_feasible_count', 0)} "
        f"invalid_witnesses={summary.get('invalid_witness_count', 0)} "
        f"errors={summary.get('error_count', len(summary.get('errors', [])))}"
    )
    print(json.dumps(summary, sort_keys=True, indent=2))
    return 0 if summary.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
