"""Mandatory WP26 correctness regressions."""

import hashlib
import json
from pathlib import Path

from src.cgra_a1_official_runner import _load_input, canonical_topology_hash
from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_h_quotient import encoding_cost
from src.cgra_direction_i_decomp import solve_direction_i_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.cgra_symmetry_breaking import iter_compact_c3_with_twin_sb


ROOT = Path(__file__).resolve().parents[2]
STAR = ROOT / "docs/master_research/20261217t0736z/wp20_suite/famA_tiny_pure_star_6.json"


def test_architecture_connections_and_topology_hash_are_preserved(tmp_path):
    payload = {"nodes": [0, 1], "edges": [], "architecture": {
        "name": "custom", "rows": 1, "cols": 2,
        "connections": {"0": [1], "1": [0]},
    }}
    path = tmp_path / "input.json"
    path.write_text(json.dumps(payload))
    _, _, _, links, rows, cols = _load_input(path)
    assert (rows, cols, links) == (1, 2, {0: {1}, 1: {0}})
    manual = {"rows": rows, "cols": cols,
              "connections": {str(pe): sorted(map(int, ns)) for pe, ns in sorted(links.items())}}
    expected = hashlib.sha256(json.dumps(manual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert canonical_topology_hash(rows, cols, links) == expected


def test_star_topology_matches_oracle_and_official_runner(tmp_path):
    from src.cgra_a1_official_runner import _worker
    import argparse

    _, nodes, edges, links, rows, cols = _load_input(STAR)
    assert (rows, cols) == (2, 2)
    assert minimum_ii_oracle(nodes, edges, links, model="A0", max_ii=5) == 3
    assert minimum_ii_oracle(nodes, edges, torus_connections(4, 4), model="A0", max_ii=5) == 2
    args = argparse.Namespace(input_json=STAR, output_dir=tmp_path, model="A0", register_count=4,
                              variant="dir_i", max_ii=5, ra_timeout=5, seed=41,
                              temporal_budget_assignments=4, temporal_budget_seconds=2,
                              wall_timeout=30)
    assert _worker(args) == 0
    record = json.loads((tmp_path / "_worker_result.json").read_text())
    assert record["minimum_ii"] == 3
    assert record["independent_validation"] is True


def test_direction_i_fixed_ii_two_fold_and_ra_witness(tmp_path):
    nodes, edges, links = [0, 1], [(0, 1, 0)], {0: {1}, 1: {0}}
    result = solve_direction_i_min_ii(nodes, edges, links, 4, min_ii=2, max_ii=2,
                                       constructive_seconds=1, wall_timeout=10)
    assert result["minimum_ii"] == 2
    assert result["folded_mapping"]
    assert result["horizon"] > max(t for _, t in result["mapping"].values())
    assert result["folded_mapping"] == {
        n: (pe, (time - result["horizon"]) % 2,
            (result["horizon"] - 1 - time) // 2)
        for n, (pe, time) in result["mapping"].items()
    }
    from src.register_allocator_verified import register_allocation
    allocation = register_allocation(result["folded_mapping"], edges, 2, 4,
                                     nodes=nodes, connections=links, timeout_seconds=5)
    assert allocation["proven_feasible"] is True
    assert result["register_allocation"]["proven_feasible"] is True

    from src.cgra_a1_official_runner import _worker, register_variant
    import argparse
    def fixed_ii_solver(nodes, edges, links, registers, model, max_ii, ra_timeout,
                        temporal_checks, temporal_seconds, seed):
        return solve_direction_i_min_ii(nodes, edges, links, registers, min_ii=2, max_ii=2,
                                        wall_timeout=10, ra_timeout_seconds=ra_timeout)
    register_variant("wp26_fixed_ii_2", fixed_ii_solver)
    input_path = tmp_path / "fixed_ii.json"
    input_path.write_text(json.dumps({"nodes": nodes, "edges": edges,
                                      "architecture": {"rows": 1, "cols": 2,
                                                       "connections": {"0": [1], "1": [0]}}}))
    args = argparse.Namespace(input_json=input_path, output_dir=tmp_path / "runner", model="A1",
                              register_count=4, variant="wp26_fixed_ii_2", max_ii=2, ra_timeout=5,
                              seed=41, temporal_budget_assignments=4,
                              temporal_budget_seconds=2, wall_timeout=30)
    assert _worker(args) == 0
    architecture = json.loads((args.output_dir / "stage6_input/architecture.json").read_text())
    assert (architecture["rows"], architecture["cols"], architecture["connections"]) == (
        1, 2, {"0": [1], "1": [0]})
    witness = json.loads((args.output_dir / "witness.json").read_text())
    assert witness["horizon"] == result["horizon"]
    assert witness["folded_mapping"] == {str(n): list(v) for n, v in result["folded_mapping"].items()}
    assert witness["register_allocation"]["proven_feasible"] is True


def _emitted_twin_clauses(k, m, encoding, *, twins=True):
    nodes = list(range(k))
    placements, var_info = {}, {}
    lit = 1
    for node in nodes:
        placements[node] = []
        for coord in range(m):
            var_info[lit] = (node, coord, 0, 0)
            placements[node].append(lit)
            lit += 1
    stats = {}
    clauses = list(iter_compact_c3_with_twin_sb(
        placements, var_info, [], {}, 1, lit, twin_groups=[tuple(nodes)] if twins else [],
        twin_encoding=encoding, stats=stats))
    return clauses, stats, lit - 1


def test_direction_h_cost_matches_emitted_clause_lists():
    for k, m in ((2, 2), (2, 4), (3, 3), (3, 5), (4, 6)):
        for encoding in ("ladder", "pairwise"):
            clauses, stats, primary = _emitted_twin_clauses(k, m, encoding)
            # The iterator also emits the ordinary C3 clauses; subtract that fixed base.
            no_twins, _, _ = _emitted_twin_clauses(k, m, encoding, twins=False)
            clauses = clauses[len(no_twins):]
            measured = {"primary_vars": primary,
                        "auxiliary_vars": stats["twin_sb_aux_vars"],
                        "clauses": len(clauses),
                        "literal_occurrences": sum(map(len, clauses))}
            assert encoding_cost(k, m, encoding) == measured


def test_pairwise_twin_encoding_matches_oracle_on_ten_cases():
    from functools import partial
    from src.cgra_symmetry_breaking import detect_structural_twin_groups
    from src.cgra_v3_research import solve_v3_adaptive_min_ii

    links = {0: {1}, 1: {0, 2}, 2: {1}}
    cases = []
    for n in range(1, 5):
        nodes = list(range(n))
        cases.extend([
            (nodes, [(i, i + 1, 0) for i in range(n - 1)], "A0", None),
            (nodes, [(i, i, 1) for i in range(n)], "A0", None),
            (nodes, [(i, (i + 1) % n, int(i == n - 1)) for i in range(n)], "A1", 4),
        ])
    for nodes, edges, model, registers in cases:
        expected = minimum_ii_oracle(nodes, edges, links, model=model, registers=registers,
                                     max_ii=4, search_budget=200_000, wall_clock_budget=2)
        twins = detect_structural_twin_groups(nodes, edges)
        result = solve_v3_adaptive_min_ii(
            nodes, edges, links, registers, min_ii=1, max_ii=4,
            eager_c3_generator=partial(iter_compact_c3_with_twin_sb,
                                       variant="O6", twin_groups=twins,
                                       twin_encoding="pairwise"),
        )
        assert result.get("minimum_ii") == expected, (nodes, edges, expected, result)


def test_profile_wp16_causal_stops_on_ra_unresolved_and_excludes_from_unsat(monkeypatch):
    from scripts import profile_wp16_causal as prof

    nodes, edges, links = [0, 1], [(0, 1, 0)], {0: {1}, 1: {0}}
    for ra_status, expected_status in (("TIMEOUT", "RA_TIMEOUT"), ("UNKNOWN", "RA_UNKNOWN")):
        monkeypatch.setattr(
            prof,
            "register_allocation",
            lambda *args, _s=ra_status, **kwargs: {
                "proven_feasible": False,
                "proven_infeasible": False,
                "status": _s,
            },
        )
        rows = prof.profile_variant_per_ii(nodes, edges, links, max_ii=4)
        assert len(rows) == 1
        assert rows[0]["ii"] == 1
        assert rows[0]["status"] == expected_status
        unsat_s = sum(
            r["total_s"]
            for r in rows
            if r["status"] in ("LB_UNSAT", "PRUNE_UNSAT", "HALL_UNSAT", "UNSAT")
        )
        assert unsat_s == 0.0
