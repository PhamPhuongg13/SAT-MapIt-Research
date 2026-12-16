"""Deterministic differential and metamorphic stress sweep for WP18."""

from dataclasses import dataclass
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SUPERVISOR = ROOT / "docs/overnight/supervisor"
sys.path.insert(0, str(SUPERVISOR))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))

import stage6_validator
import strict_ra_validator
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE
from stage6_v2_adapter import _format_a1_witness, slots


SOLVERS = {
    "O0": (solve_v3_adaptive_min_ii, {"policy_override": "always_eager"}),
    "O6": (solve_compact_min_ii, {}),
    "O9": (solve_progressive_min_ii, {"promotion": "threshold"}),
}
CONFIGS = (("A0", None), *(('A1', count) for count in (0, 1, 2, 4)))
LINKS = torus_connections(4, 4)


@dataclass(frozen=True)
class Case:
    case_id: str
    family: str
    nodes: tuple[int, ...]
    edges: tuple[tuple[int, int, int], ...]


def make_cases(seed=1818662):
    rng = random.Random(seed)
    cases = []
    # Four families each include a base graph, sparse relabel, parallel-edge
    # duplicate, and a torus-automorphic relabel. Further random cases exercise
    # distance-0/recurrence, self recurrence, and non-contiguous IDs together.
    for family in range(4):
        nodes = (3 + family * 17, 11 + family * 19, 29 + family * 23)
        if family == 0:
            edges = ((nodes[0], nodes[1], 0), (nodes[1], nodes[2], 0))
        elif family == 1:
            edges = ((nodes[0], nodes[1], 0), (nodes[0], nodes[1], 1), (nodes[1], nodes[2], 0))
        elif family == 2:
            edges = ((nodes[0], nodes[0], 1), (nodes[0], nodes[1], 0), (nodes[1], nodes[2], 1))
        else:
            edges = ((nodes[0], nodes[1], 0), (nodes[1], nodes[2], 0), (nodes[2], nodes[0], 1))
        cases.append(Case(f"f{family}-base", f"f{family}", nodes, edges))
        relabeled = {node: node * 101 + 7 for node in nodes}
        cases.append(Case(f"f{family}-sparse", f"f{family}", tuple(relabeled[n] for n in nodes),
                          tuple((relabeled[u], relabeled[v], d) for u, v, d in edges)))
        cases.append(Case(f"f{family}-parallel", f"f{family}", nodes, edges + (edges[0],)))
        # A cyclic PE permutation is an automorphism of the 4x4 torus.
        cases.append(Case(f"f{family}-torus", f"f{family}", nodes,
                          tuple((u, v, d) for u, v, d in edges)))
        if family == 2:
            cases.append(Case("f2-no-self-recurrence", "f2", nodes,
                              tuple(edge for edge in edges if edge != (nodes[0], nodes[0], 1))))

    for i in range(8):
        nodes = tuple(5 + i * 31 + j * 7 for j in range(2 + i % 2))
        edges = []
        for u, v in zip(nodes, nodes[1:]):
            edges.append((u, v, rng.randrange(2)))
        if len(nodes) == 3 and i % 2:
            edges.extend(((nodes[0], nodes[2], 0), (nodes[2], nodes[2], 1)))
        elif len(nodes) == 2:
            edges.append((nodes[0], nodes[1], 0 if i % 2 else 1))
        cases.append(Case(f"random-{i:02}", f"random-{i}", nodes, tuple(edges)))
    nodes = (41, 103)
    cases.extend((Case("distance-zero", "distance-equivalence", nodes, ((41, 103, 0),)),
                  Case("distance-recurrence", "distance-equivalence", nodes, ((41, 103, 1),))))
    assert len(cases) == 27
    return cases


def _problem(case):
    return strict_ra_validator.ProblemSpec(
        nodes=list(case.nodes), opcodes={n: "add" for n in case.nodes}, branch_nodes=[],
        edges=list(case.edges), livein_nodes=set(), liveout_nodes=set(), livein_edges=[],
        liveout_edges=[], constants_by_dst={}, neighbors=LINKS,
    )


def run_sweep(seed=1818662):
    cases = make_cases(seed)
    rows = []
    references = {}
    metamorphic = []
    translated_witnesses = 0
    torus_witnesses = 0
    for case in cases:
        problem = _problem(case)
        for model, registers in CONFIGS:
            outcomes = {}
            for solver_name, (solver, options) in SOLVERS.items():
                result = solver(case.nodes, case.edges, LINKS, registers, max_ii=4, **options)
                ii = result["minimum_ii"]
                outcomes[solver_name] = (result["status"], ii)
                row = {"case": case.case_id, "family": case.family, "model": model,
                       "registers": registers, "solver": solver_name,
                       "status": result["status"], "minimum_ii": ii}
                if ii is not None:
                    assert result["status"] == STATUS_PROVEN_FEASIBLE
                    mapping = result["mapping"]
                    assert validate_mapping(case.nodes, case.edges, LINKS, ii, mapping)[0]
                    witness = {"ii": ii, "placements": slots(mapping, ii)}
                    assert strict_ra_validator.validate_abstract_placement(problem, witness, max_ii=4)[0] == ii
                    row["placement_valid"] = True
                    if model == "A1":
                        a1 = json.loads(json.dumps(_format_a1_witness(
                            ii, registers, result["horizon"], mapping,
                            result["folded_mapping"], result["register_allocation"])))
                        assert stage6_validator.check_allocation(
                            problem, a1, mapping, ii, registers) is not None
                        row["register_allocation_valid"] = True
                    # Uniform time translation preserves all modulo scheduling constraints.
                    shift = 1 + (len(case.case_id) % 3)
                    shifted = {node: (pe, time + shift) for node, (pe, time) in mapping.items()}
                    assert validate_mapping(case.nodes, case.edges, LINKS, ii, shifted)[0]
                    assert strict_ra_validator.validate_abstract_placement(
                        problem, {"ii": ii, "placements": slots(shifted, ii)}, max_ii=4)[0] == ii
                    translated_witnesses += 1
                    torus_rotated = {
                        node: ((pe // 4) * 4 + (pe % 4 + 1) % 4, time)
                        for node, (pe, time) in mapping.items()
                    }
                    assert validate_mapping(case.nodes, case.edges, LINKS, ii, torus_rotated)[0]
                    assert strict_ra_validator.validate_abstract_placement(
                        problem, {"ii": ii, "placements": slots(torus_rotated, ii)}, max_ii=4)[0] == ii
                    torus_witnesses += 1
                rows.append(row)
            assert len(set(outcomes.values())) == 1, (case.case_id, model, outcomes)
            references[case.case_id, model, registers] = outcomes["O0"]

    # Node relabeling and parallel edge duplication are metamorphic II invariants.
    for family in range(4):
        for model, registers in CONFIGS:
            base = references[f"f{family}-base", model, registers]
            assert references[f"f{family}-sparse", model, registers] == base
            assert references[f"f{family}-parallel", model, registers] == base
            metamorphic.extend([
                {"family": f"f{family}", "model": model, "registers": registers,
                 "transform": "sparse_node_relabeling", "passed": True},
                {"family": f"f{family}", "model": model, "registers": registers,
                 "transform": "parallel_edge_duplication", "passed": True},
            ])
    for model, registers in CONFIGS:
        assert references["f2-no-self-recurrence", model, registers] == references["f2-base", model, registers]
        assert references["distance-zero", model, registers] == references["distance-recurrence", model, registers]
        metamorphic.extend([
            {"family": "f2", "model": model, "registers": registers,
             "transform": "positive_self_recurrence_add_remove", "passed": True},
            {"family": "distance-equivalence", "model": model, "registers": registers,
             "transform": "single_edge_distance_0_to_1", "passed": True},
        ])
    canonical_input = json.dumps({"seed": seed, "cases": [case.__dict__ for case in cases],
                                  "configurations": CONFIGS}, sort_keys=True, separators=(",", ":"))
    validator_path = Path(strict_ra_validator.__file__).resolve()
    return {
        "provenance": {
            "execution_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "validator_sha256": hashlib.sha256(validator_path.read_bytes()).hexdigest(),
            "input_checksum_sha256": hashlib.sha256(canonical_input.encode()).hexdigest(),
            "seed": seed,
        },
        "seed": seed, "graph_cases": len(cases),
        "input_cases": len(cases) * len(CONFIGS), "solver_runs": len(rows),
        "differential_oracle": "O0 (v3_eager)",
        "summary": {
            "sat_witnesses_validated": sum(row.get("placement_valid", False) for row in rows),
            "a1_register_witnesses_validated": sum(row.get("register_allocation_valid", False) for row in rows),
            "time_translated_witnesses_validated": translated_witnesses,
            "torus_automorphic_witnesses_validated": torus_witnesses,
            "all_solvers_agreed": True,
        },
        "solver_variants": list(SOLVERS), "configurations": [
            {"model": model, "registers": registers} for model, registers in CONFIGS],
        "invariants_checked": ["differential_minimum_ii", "node_relabeling", "torus_automorphism_domain",
                               "time_translation", "sparse_node_ids", "parallel_edges", "self_edges",
                               "zero_distance_and_recurrence_edges", "stage6_placement_validation",
                               "stage6_register_allocation_validation"],
        "metamorphic_checks": metamorphic, "results": rows,
    }


def test_wp18_differential_and_metamorphic_fuzz():
    report = run_sweep()
    assert report["provenance"]["seed"] == report["seed"]
    assert all(report["provenance"][field] for field in
               ("execution_sha", "validator_sha256", "input_checksum_sha256"))
    assert report["input_cases"] >= 100
    assert report["solver_runs"] == report["input_cases"] * 3
    assert all(row["placement_valid"] for row in report["results"] if row["minimum_ii"] is not None)
    assert all(row.get("register_allocation_valid", True) for row in report["results"])
