"""Unit tests for multi-cohort (pre-RA + full-RA) trial ingestion and table generation."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

RESULTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(RESULTS_DIR))
from ingest_trials import load_queue_records
from prepare_results import make_tables


class ResultsPipelineTests(unittest.TestCase):
    def test_pre_ra_and_full_ra_cohorts_stay_separated(self):
        repo = RESULTS_DIR.parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "raw"

            # 1) Pre-RA queue (lite vs research-stage4)
            q_pre = raw / "q-pre"
            (q_pre / "queue_meta.json").parent.mkdir(parents=True, exist_ok=True)
            (q_pre / "queue_meta.json").write_text(json.dumps({
                "phase": "production", "batch_id": "q-pre", "research_tool": "research-stage4",
            }))
            pre_trials = [
                ("pre-bit-count1-lite-r01", "bit-count1", "lite-research-stage4-pre-ra-v2", "lite", "research-stage4", ["--tool", "lite"], 3, 2.0),
                ("pre-bit-count1-research-r01", "bit-count1", "lite-research-stage4-pre-ra-v2", "research", "research-stage4", ["--tool", "research-stage4"], 3, 0.5),
            ]
            (q_pre / "release.json").write_text(json.dumps({
                "trials": [
                    {
                        "trial_id": tid, "candidate_id": cid, "contract_id": ct, "mapper": m,
                        "cohort": "INDEPENDENT_EVALUATION", "argv": argv, "timeout_seconds": 4000,
                        "adapter_invocation": {"mapper_revision": "rev", "mapper_sha256": "a", "entrypoint_sha256": "b"},
                        "input_graph": {"sha256": "g"}, "architecture_config": {"sha256": "arch"},
                        "witness_validator": {"entrypoint_sha256": "v"}, "eligibility": {"ii_comparable": True, "runtime_comparable": False},
                    }
                    for tid, cid, ct, m, _, argv, _, _ in pre_trials
                ]
            }))
            (q_pre / "checkpoint.json").write_text(json.dumps({
                "release_sha256": "relpre",
                "trials": {tid: {"status": "MAPPED"} for tid, *_ in pre_trials},
            }))
            for tid, _, _, m, _, _, ii, wall in pre_trials:
                td = q_pre / tid
                td.mkdir(parents=True, exist_ok=True)
                (td / "result.json").write_text(json.dumps({
                    "trial_id": tid, "status": "MAPPED", "validation": "VALID_PRE_RA_WITNESS",
                    "validated_ii": ii, "execution_wall_seconds": wall, "comparison_eligible": True,
                    "usage": {"memory.peak": 65536000, "cpu.stat": {"usage_usec": 100000}},
                }))
                (td / "adapter-result.json").write_text(json.dumps({"ii": ii, "mii": 3, "placement_vars": 100 if m == "research" else None, "sat_calls": 1 if m == "research" else None}))
                (td / "placement-witness.json").write_text(json.dumps({"ii": ii}))

            # 2) Full-RA queue (original vs research-stage4-ra, R=4 and R=10)
            q_ra = raw / "q-ra"
            q_ra.mkdir(parents=True, exist_ok=True)
            (q_ra / "queue_meta.json").write_text(json.dumps({
                "phase": "production", "batch_id": "q-ra", "research_tool": "research-stage4-ra",
            }))
            ra_trials = [
                ("ra-bit-count1-original-R4-r01", "bit-count1", "original-research-stage4-ra-v1", "original", ["--registers", "4", "--tool", "original"], 4, 4, 3.0),
                ("ra-bit-count1-research-R4-r01", "bit-count1", "original-research-stage4-ra-v1", "research", ["--registers", "4", "--tool", "research-stage4-ra"], 4, 3, 1.2),
                ("ra-bit-count1-original-R10-r01", "bit-count1", "original-research-stage4-ra-v1", "original", ["--registers", "10", "--tool", "original"], 10, 3, 2.5),
                ("ra-bit-count1-research-R10-r01", "bit-count1", "original-research-stage4-ra-v1", "research", ["--registers", "10", "--tool", "research-stage4-ra"], 10, 3, 1.0),
            ]
            (q_ra / "release.json").write_text(json.dumps({
                "trials": [
                    {
                        "trial_id": tid, "candidate_id": cid, "contract_id": ct, "mapper": m,
                        "cohort": "INDEPENDENT_EVALUATION", "argv": argv, "timeout_seconds": 600,
                        "adapter_invocation": {"mapper_revision": "rev", "mapper_sha256": "a", "entrypoint_sha256": "b"},
                        "input_graph": {"sha256": "g"}, "architecture_config": {"sha256": "arch"},
                        "witness_validator": {"entrypoint_sha256": "v"}, "eligibility": {"ii_comparable": True, "runtime_comparable": False},
                    }
                    for tid, cid, ct, m, argv, _, _, _ in ra_trials
                ]
            }))
            (q_ra / "checkpoint.json").write_text(json.dumps({
                "release_sha256": "relra",
                "trials": {tid: {"status": "MAPPED"} for tid, *_ in ra_trials},
            }))
            for tid, _, _, m, _, reg, ii, wall in ra_trials:
                td = q_ra / tid
                td.mkdir(parents=True, exist_ok=True)
                (td / "result.json").write_text(json.dumps({
                    "trial_id": tid, "status": "MAPPED", "validation": "VALID_PRE_RA_WITNESS",
                    "validated_ii": ii, "execution_wall_seconds": wall, "comparison_eligible": True,
                    "usage": {"memory.peak": 73400320, "cpu.stat": {"usage_usec": 200000}},
                }))
                (td / "adapter-result.json").write_text(json.dumps({
                    "ii": ii, "mii": 3, "mappings_tested": 2 if m == "research" else None,
                    "sat_time_seconds": 0.4 if m == "research" else None, "ra_time_seconds": 0.2 if m == "research" else None,
                    "register_allocation_status": "PROVEN_FEASIBLE" if m == "research" else None,
                }))
                (td / "placement-witness.json").write_text(json.dumps({
                    "ii": ii, "register_count": reg, "assembly_returned": (m == "original"),
                }))
                (td / "validator-stdout.log").write_text(json.dumps({
                    "status": "VALID_PRE_RA_WITNESS",
                    "ra_scope": "M_abstract_full_ra_proven_feasible" if m == "research" else "original_physical_ra_and_assembly_returned",
                    "ii": ii,
                }))

            out_dir = root / "out"
            out_dir.mkdir(parents=True, exist_ok=True)
            recs = load_queue_records(raw)
            self.assertEqual(len(recs), 6)
            tables = {t["name"]: t for t in make_tables(repo, out_dir, "2026-12-14T04:10:00Z", raw_root=raw)}
            self.assertEqual(len(tables), 19)
            self.assertEqual(len(tables["05_Comparison_II"]["rows"]), 3)
            self.assertEqual(len(tables["10_Register_Allocation"]["rows"]), 4)
            # Check research_stage4-ra doesn't leak mappings_tested into SAT_calls
            raw_by_id = {r["attempt_id"]: r for r in recs}
            self.assertIsNone(raw_by_id["ra-bit-count1-research-R4-r01"]["SAT_calls"])
            self.assertEqual(raw_by_id["ra-bit-count1-research-R4-r01"]["R"], 4)
            self.assertIsNone(raw_by_id["pre-bit-count1-research-r01"]["R"])


if __name__ == "__main__":
    unittest.main()
