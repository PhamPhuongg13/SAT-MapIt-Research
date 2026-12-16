"""WP13–16 challenge generation, witness, split, and runner checks."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/post_overnight_continuation/20261216t0209z/CHALLENGE_SET_MANIFEST_V2.json"
SUPERVISOR = ROOT / "docs/overnight/supervisor"
import sys
sys.path.insert(0, str(SUPERVISOR))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))
import stage6_validator
import strict_ra_validator
from src.cgra_challenge_v2 import CATEGORIES, SIZES, generate_suite
from src.cgra_repro_runner import run


def _problem(nodes):
    rows = cols = 16
    links = {r * cols + c: {
        ((r + dr) % rows) * cols + ((c + dc) % cols)
        for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
    } for r in range(rows) for c in range(cols)}
    return strict_ra_validator.ProblemSpec(
        nodes=nodes, opcodes={n: "add" for n in nodes}, branch_nodes=[], edges=[],
        livein_nodes=set(), liveout_nodes=set(), livein_edges=[], liveout_edges=[],
        constants_by_dst={}, neighbors=links,
    )


def test_planted_witnesses_pass_both_independent_validators():
    manifest = json.loads(MANIFEST.read_text())
    planted = [case for case in manifest["cases"] if case["category"] == "planted_feasible"]
    assert len(planted) == len(SIZES)
    for case in planted:
        nodes = case["nodes"]
        witness = case["witness"]
        placements = witness["placements"]
        problem = _problem(nodes)
        ii, mapping = strict_ra_validator.validate_abstract_placement(problem, witness, max_ii=1)
        assert ii == 1
        assert stage6_validator.check_allocation(problem, witness, mapping, ii, 4) is not None


def test_manifest_categories_sizes_hashes_and_split_disjointness():
    manifest = json.loads(MANIFEST.read_text())
    assert manifest == generate_suite(manifest["seed"])
    assert set(manifest["categories"]) == set(CATEGORIES)
    assert set(manifest["target_sizes"]) == set(SIZES)
    by_split = {split: {c["case_id"] for c in manifest["cases"] if c["split"] == split}
                for split in ("dev", "val", "holdout")}
    assert all(by_split[a].isdisjoint(by_split[b]) for a, b in (("dev", "val"), ("dev", "holdout"), ("val", "holdout")))
    assert all(case["node_count"] == len(case["nodes"]) and case["edge_count"] == len(case["edges"])
               and len(case["input_sha256"]) == 64 for case in manifest["cases"])
    for case in manifest["cases"]:
        if case["category"] == "nontrivial_unsat":
            assert case["certificate_reasoning"]["bound"] > case["target_ii"]


def test_repro_runner_emits_provenance_and_measurement_schema(tmp_path):
    input_path = tmp_path / "graph.json"
    input_path.write_text('{"nodes": []}')
    record = run(["/bin/echo", '{"inner_time_seconds":0.01,"independent_validation":true}'],
                 input_path=input_path, architecture="16x16-torus", ii=2, seed=9)
    required = {
        "commit_sha", "input_sha256", "solver_versions", "dependency_versions", "architecture", "R",
        "seed", "wall_time_seconds", "inner_time_seconds", "worker_peak_rss_bytes", "cgroup_peak_bytes",
        "exit_status", "timeout_class", "witness_artifact", "independent_validation",
    }
    assert required <= record.keys()
    assert record["schema_version"] == 1 and record["input_sha256"]
    assert record["cgroup_peak_bytes"] is None
    assert record["exit_status"] == 0 and record["inner_time_seconds"] == 0.01


def test_repro_runner_executes_real_o6_solver(tmp_path):
    input_path = tmp_path / "small_dfg.json"
    input_path.write_text('{"nodes": [0, 1], "edges": [[0, 1, 0]]}')
    witness_path = tmp_path / "witness.json"
    code = (
        "import json, sys; sys.path.insert(0, '.'); "
        "from src.cgra_compact_o456 import solve_compact_min_ii; "
        "from src.cgra_physical_stage6 import torus_connections; "
        "r = solve_compact_min_ii((0, 1), ((0, 1, 0),), torus_connections(2, 2), 2, max_ii=4, variant='O6'); "
        f"open({str(witness_path)!r}, 'w').write(json.dumps({{'ii': r['minimum_ii']}})); "
        "print(json.dumps({'inner_time_seconds': 0.001, 'independent_validation': r['status'] == 'PROVEN_FEASIBLE'}))"
    )
    record = run([sys.executable, "-c", code], input_path=input_path, architecture="2x2-torus",
                 register_count=2, ii=1, seed=1, witness_artifact=witness_path)
    assert record["exit_status"] == 0
    assert record["timeout_class"] is None
    assert record["independent_validation"] is True
    assert witness_path.is_file()
