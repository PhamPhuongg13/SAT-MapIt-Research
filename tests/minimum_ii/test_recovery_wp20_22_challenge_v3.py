"""WP20-22 V3 challenge, evidence, and leakage checks."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUPERVISOR = ROOT / "docs/overnight/supervisor"
sys.path.insert(0, str(SUPERVISOR))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))

import stage6_validator
import strict_ra_validator
from src.cgra_challenge_v3 import FAMILIES, SIZES, UNSAT_CLASSES, generate_suite

MANIFEST = ROOT / "docs/correctness_recovery/20261216t0254z/CHALLENGE_SET_MANIFEST_V3.json"


def _problem(case):
    arch = case["architecture"]
    rows, cols, topology = arch["rows"], arch["cols"], arch["topology"]
    deltas = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    if topology == "king":
        deltas += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    links = {}
    for r in range(rows):
        for c in range(cols):
            adjacent = set()
            for dr, dc in deltas:
                nr, nc = r + dr, c + dc
                if topology == "torus":
                    nr, nc = nr % rows, nc % cols
                if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) != (r, c):
                    adjacent.add(nr * cols + nc)
            links[r * cols + c] = adjacent
    return strict_ra_validator.ProblemSpec(
        nodes=case["nodes"], opcodes={n: "add" for n in case["nodes"]}, branch_nodes=[],
        edges=[tuple(e) for e in case["edges"]], livein_nodes=set(), liveout_nodes=set(),
        livein_edges=[], liveout_edges=[], constants_by_dst={}, neighbors=links)


def test_dependent_planted_witnesses_pass_independent_validators():
    cases = [c for c in json.loads(MANIFEST.read_text())["cases"]
             if c["family"] == "dependent_planted_feasible"]
    assert len(cases) == len(SIZES)
    for case in cases:
        assert case["edges"] and any(d == 1 for _, _, d in case["edges"])
        assert case["preservation_constraints"]
        problem, witness = _problem(case), case["witness"]
        assert any(d == 0 and witness["placements"][u]["pe"] != witness["placements"][v]["pe"]
                   for u, v, d in case["edges"])
        ii, mapping = strict_ra_validator.validate_abstract_placement(problem, witness, max_ii=300)
        assert ii == case["known_answer"]["II"]
        assert stage6_validator.check_allocation(problem, witness, mapping, ii, 4) is not None


def test_canonical_fingerprints_have_zero_split_leakage():
    manifest = json.loads(MANIFEST.read_text())
    assert manifest == generate_suite(manifest["seed"])
    by_split = {split: {c["canonical_fingerprint"] for c in manifest["cases"] if c["split"] == split}
                for split in ("dev", "val", "holdout")}
    assert all(not (by_split[a] & by_split[b]) for a, b in
               (("dev", "val"), ("dev", "holdout"), ("val", "holdout")))
    assert len({c["canonical_fingerprint"] for c in manifest["cases"]}) == len(manifest["cases"])
    assert {c["family"] for c in manifest["cases"]} == set(FAMILIES)
    assert {c["node_count"] for c in manifest["cases"]} == set(SIZES)


def test_target_ii_and_architectures_are_diverse():
    cases = json.loads(MANIFEST.read_text())["cases"]
    assert len({c["target_ii"] for c in cases}) > 1
    assert {c["target_ii_rule"] for c in cases} >= {
        "ResMII", "RecMII", "max(ResMII,RecMII)", "LB+1", "validated_planted_witness_II"}
    assert {(c["architecture"]["rows"], c["architecture"]["cols"], c["architecture"]["topology"])
            for c in cases} >= {(2, 2, "mesh"), (3, 3, "torus"), (4, 4, "king"),
                               (6, 6, "mesh"), (8, 8, "torus")}


def test_unsat_candidates_report_only_supported_evidence():
    candidates = [c for c in json.loads(MANIFEST.read_text())["cases"]
                  if c["family"] == "tight_lb_unsat_candidate"]
    assert len(candidates) == len(SIZES)
    for case in candidates:
        evidence = case["unsat_evidence"]
        assert evidence["classification"] in UNSAT_CLASSES
        assert evidence["solver_run"] is False
        assert evidence["classification"] == "TRIVIAL_BOUND_UNSAT"
        assert case["target_ii"] < case["RecMII"]
        assert evidence["proof"] == f"target_ii=1 < RecMII={case['RecMII']}"
