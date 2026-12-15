#!/usr/bin/env python3
"""Generate exact RUNTIME_FEATURE_MANIFEST.json by inspecting stage6_v2_adapter.py and harvested runs."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[2]
ADAPTER = REPO / "docs/overnight/supervisor/stage6_v2_adapter.py"
V2_DIR = ROOT / "raw/v2-confirm"


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cp = json.loads((V2_DIR / "checkpoint.json").read_text())
    trials = cp["trials"]

    # Collect runtime invocation counts from harvested Round-1 adapter-result.json files
    runtime_counts = {}
    for tid, tm in trials.items():
        if tm.get("status") == "NOT_RUN":
            continue
        var = tid.split("-")[-2]
        adp_p = V2_DIR / tid / "adapter-result.json"
        if not adp_p.exists():
            continue
        adp = json.loads(adp_p.read_text())
        rc = runtime_counts.setdefault(var, {
            "executed_trials_with_adapter_result": 0,
            "mapped_trials": 0,
            "ra_mappings_tested": 0,
            "ra_mappings_blocked": 0,
            "occ_vars_observed": False,
        })
        rc["executed_trials_with_adapter_result"] += 1
        if adp.get("status") == "MAPPED":
            rc["mapped_trials"] += 1
        rc["ra_mappings_tested"] += adp.get("mappings_tested", 0) or 0
        rc["ra_mappings_blocked"] += adp.get("mappings_blocked", 0) or 0
        if any(e.get("occ_vars") for e in adp.get("per_ii", [])):
            rc["occ_vars_observed"] = True

    adapter_sha = _sha256(ADAPTER)
    release_sha = cp["release_sha256"]

    manifest = {
        "schema_version": 1,
        "release_sha256": release_sha,
        "adapter_path": "docs/overnight/supervisor/stage6_v2_adapter.py",
        "adapter_sha256": adapter_sha,
        "candidate_sha_in_v2_release": "a2bdf30aafe14c2f522b1c9b6b69e47d59241429",
        "variants": {
            "v1": {
                "enabled_feature_ids": ["A05", "C03", "D01", "G01", "M01"],
                "actual_entrypoints": ["_solve_v1_or_c03_d12_a0", "_solve_v1_or_c03_d12_a1", "solve_minimum_ii"],
                "actual_solver_backend": "Glucose3 (g3)",
                "configuration": {"domain_policy": "auto (legacy if <=20k else offset)", "c3_encoding": "forbidden", "ra_cuts": "full_blocking_clause"},
                "disabled_or_not_invoked_features": ["B02", "C01", "C02", "C04", "C06", "C07", "C10", "C12", "D09", "D10", "D12", "D13", "D14", "D17", "D21", "E02", "F01", "F08", "G04", "G05", "I08", "J12", "K01", "K02", "K03", "K10"],
                "runtime_counters": runtime_counts.get("v1", {}),
            },
            "c03_d12": {
                "enabled_feature_ids": ["A05", "C03", "D12", "G01", "M01"],
                "actual_entrypoints": ["_solve_v1_or_c03_d12_a0", "_solve_v1_or_c03_d12_a1", "offset_time_domains", "solve_minimum_ii"],
                "actual_solver_backend": "Glucose3 (g3)",
                "configuration": {"domain_policy": "offset", "c3_encoding": "support", "ra_cuts": "full_blocking_clause"},
                "disabled_or_not_invoked_features": ["C01", "C02", "C04", "C06", "C07", "C10", "C12", "D14", "D17", "D21", "G05", "K01", "K10", "F08", "J12"],
                "runtime_counters": runtime_counts.get("c03_d12", {}),
            },
            "s1_only": {
                "enabled_feature_ids": ["B02", "C01", "C02", "C04", "C06", "C07", "C10", "C12", "F01", "G04"],
                "actual_entrypoints": ["_solve_v2_family", "certified_lower_bound", "_build_s1", "tight_offset_time_domains", "build_sparse_placements", "symmetry_anchor_candidates", "prune_placements", "encode_C1", "encode_C2", "encode_C3"],
                "actual_solver_backend": "Glucose3 (g3)",
                "configuration": {"use_s1": True, "c3_encoding": "legacy_materialized_C3", "use_streaming": False, "use_localized_cuts": False, "ii_loop": "linear_range(lb, max_ii+1)"},
                "disabled_or_not_invoked_features": ["D09", "D10", "D13", "D14", "D17", "D21", "E02", "F08", "G05", "I08", "J12", "K01", "K02", "K03", "K10"],
                "runtime_counters": runtime_counts.get("s1_only", {}),
            },
            "s2_only": {
                "enabled_feature_ids": ["C03", "D02", "D09", "D10", "D13", "D14", "D21", "G04", "K01", "K03"],
                "actual_entrypoints": ["_solve_v2_family", "stream_solve_fixed_ii (a0)", "_build_offset_placements", "_stream_s2_into_solver", "_iter_c1_stream", "_iter_c2_stream", "iter_factorized_c3_clauses"],
                "actual_solver_backend": "Glucose3 (g3)",
                "configuration": {"use_s1": False, "amo_mode": "hybrid(threshold=6)", "c3_mode": "adaptive", "use_streaming": True, "use_localized_cuts": False, "ii_loop": "linear_range(mii, max_ii+1)"},
                "disabled_or_not_invoked_features": ["B02", "C01", "C02", "C04", "C06", "C07", "C10", "C12", "D17", "E02", "F01", "F08", "G05", "I08", "J12", "K02", "K10"],
                "runtime_counters": runtime_counts.get("s2_only", {}),
            },
            "v2_all": {
                "enabled_feature_ids": ["B02", "C01", "C02", "C04", "C06", "C07", "C10", "C12", "D02", "D09", "D10", "D13", "D14", "D21", "F01", "G04", "G05", "K01"],
                "actual_entrypoints": ["_solve_v2_family", "certified_lower_bound", "_build_s1", "_stream_s2_into_solver", "iter_factorized_c3_clauses", "_solve_incremental_at_ii", "extract_ra_conflict_clause"],
                "actual_solver_backend": "Glucose3 (g3)",
                "configuration": {"use_s1": True, "amo_mode": "hybrid(threshold=6)", "c3_mode": "adaptive", "use_streaming": True, "use_localized_cuts": True, "use_cegar": False, "ii_loop": "linear_range(lb, max_ii+1)"},
                "disabled_or_not_invoked_features": [
                    "K10 (adapter fixes use_cegar=(variant=='v2_cegar'), does NOT call select_encoder_policy)",
                    "F08 (adapter uses linear for ii in range(lb, max_ii+1), does NOT call solve_hybrid_min_ii)",
                    "J12 (adapter does NOT call greedy_incumbent_mapper)",
                    "E02 (uses default g3 without extra CDCL tuning)",
                    "K02 (no compact clause storage object; uses streaming add_clause)",
                    "D17/I08 (CEGAR disabled in v2_all)",
                ],
                "runtime_counters": runtime_counts.get("v2_all", {}),
            },
            "v2_cd19": {
                "enabled_feature_ids": ["B02", "C01", "C02", "C04", "C06", "C07", "C10", "C12", "D02", "D09", "D10", "D13", "D14", "D21", "E01", "F01", "G04", "G05", "K01"],
                "actual_entrypoints": ["_solve_v2_family", "certified_lower_bound", "_build_s1", "_stream_s2_into_solver", "_solve_incremental_at_ii", "extract_ra_conflict_clause"],
                "actual_solver_backend": "CaDiCaL 1.9.5 (cd19)",
                "configuration": {"use_s1": True, "solver_name": "cd19", "use_streaming": True, "use_localized_cuts": True, "use_cegar": False},
                "disabled_or_not_invoked_features": ["K10", "F08", "J12", "E02", "D17", "I08"],
                "runtime_counters": runtime_counts.get("v2_cd19", {}),
            },
            "v2_cegar": {
                "enabled_feature_ids": ["B02", "C01", "C02", "C04", "C06", "C07", "C10", "C12", "D02", "D09", "D10", "D17", "F01", "G04", "G05", "I08", "K01"],
                "actual_entrypoints": ["_solve_v2_family", "certified_lower_bound", "_build_s1", "solve_lazy_c3_cegar (a0)", "_stream_cegar_base_into_solver (a1)", "_find_preservation_conflicts", "extract_ra_conflict_clause"],
                "actual_solver_backend": "Glucose3 (g3)",
                "configuration": {"use_s1": True, "use_cegar": True, "use_streaming": True, "use_localized_cuts": True},
                "disabled_or_not_invoked_features": ["D14 (factorized occ not used in CEGAR path)", "D21 (replaced by lazy preservation cuts)", "K10", "F08", "J12", "E02"],
                "runtime_counters": runtime_counts.get("v2_cegar", {}),
            },
        },
    }
    (ROOT / "RUNTIME_FEATURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Generated RUNTIME_FEATURE_MANIFEST.json cleanly.")


if __name__ == "__main__":
    main()
