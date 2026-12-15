"""Exhaustive projected mapping checks and reproducible O10 benchmark."""

import json
import platform
from pathlib import Path
from statistics import mean

import pysat
import pytest
from pysat.solvers import Solver

from src import cgra_ra_core_o10 as o10
from src import cgra_search_stage6 as search
from src.cgra_min_ii_verified import build_blocking_clause
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    register_allocation,
)

TWO_PES = {0: {1}, 1: {0}}
COHORT = (
    ("dual_fanout_r0", 6, [(0, 1, 0), (0, 2, 0), (5, 1, 1), (5, 4, 1)], 0, 4),
    ("fanout_recurrence_r1", 6,
     [(0, 2, 0), (0, 4, 0), (0, 5, 0), (2, 5, 0), (3, 1, 1), (5, 1, 1), (5, 3, 1)], 1, 4),
    ("cyclic_pressure_r2", 7,
     [(0, 5, 0), (1, 2, 0), (2, 1, 1), (2, 4, 0), (4, 1, 1), (4, 2, 1),
      (5, 1, 1), (5, 4, 1), (6, 3, 1), (6, 5, 1)], 2, 5),
    ("long_live_fanout_r2", 7,
     [(0, 4, 0), (0, 5, 0), (1, 0, 1), (1, 3, 0), (2, 3, 0), (3, 5, 0),
      (3, 6, 0), (4, 1, 1), (4, 3, 1), (5, 6, 0)], 2, 6),
)


@pytest.mark.parametrize("name,n,edges,r,ii", COHORT, ids=[case[0] for case in COHORT])
def test_cut_elimination_over_all_legal_mappings(name, n, edges, r, ii):
    nodes = range(n)
    problem = search._build_fixed_ii_cnf(nodes, edges, TWO_PES, ii)
    info = problem["var_info"]
    horizon = problem["horizon"]
    models = []
    with Solver(name="g3", bootstrap_with=problem["clauses"]) as solver:
        while solver.solve():
            selected, mapping, folded, alloc, _ = search._evaluate_sat_model(
                solver.get_model(), info, nodes, edges, TWO_PES, ii, horizon, r, None,
            )
            models.append((set(selected), mapping, folded, alloc))
            solver.add_clause(build_blocking_clause(selected))

    failed = [entry for entry in models if entry[-1]["status"] == STATUS_PROVEN_INFEASIBLE]
    assert len(failed) > 1
    assert any(alloc["status"] == STATUS_PROVEN_FEASIBLE for _, _, _, alloc in models)
    for selected, mapping, folded, alloc in failed:
        for mode in o10.RA_MODES:
            cut = o10.extract_ra_cut(mode, mapping, info, edges, ii, r, alloc, sorted(selected))
            held = {-lit for lit in cut}
            assert held and held <= selected
            blocked = [result for model, _, _, result in models if held <= model]
            assert all(
                o10.color_interference_graph(result["graphs"].get(alloc["failed_pe"], {}), r)
                ["status"] == STATUS_PROVEN_INFEASIBLE
                for result in blocked
            )
            if mode == "RA-0":
                assert held == selected and len(blocked) == 1
            else:
                retained = {info[lit][0] for lit in held}
                induced_edges = [edge for edge in edges if set(edge[:2]) <= retained]
                witness = register_allocation(
                    {node: folded[node] for node in retained}, induced_edges, ii, r,
                )
                assert witness["status"] == STATUS_PROVEN_INFEASIBLE

    if r == 0:
        clauses = [{-lit for lit in clause} for clause in o10.iter_zero_register_clauses(info, edges, ii)]
        for selected, _, _, alloc in models:
            assert any(clause <= selected for clause in clauses) == (
                alloc["status"] == STATUS_PROVEN_INFEASIBLE
            )


def test_non_clique_periodic_core_and_unresolved_probe(monkeypatch):
    # Each range [i, i+2) overlaps its two cyclic neighbors, forming an odd cycle.
    ii = 5
    edges = [(i, (i + 2) % ii, int(i + 2 >= ii)) for i in range(ii)]
    folded = {i: (0, i, 0) for i in range(ii)} | {5: (1, 0, 0)}
    info = {node + 1: (node, *location) for node, location in folded.items()}
    alloc = register_allocation(folded, edges, ii, 2)
    graph = alloc["graphs"][0]
    assert len(graph) == ii and all(len(neighbors) == 2 for neighbors in graph.values())
    assert all(not (graph[u] & graph[v]) for u in graph for v in graph[u])
    args = (folded, info, edges, ii, 2, alloc, list(info))
    assert set(o10.extract_ra_cut("RA-2", *args)) == {-1, -2, -3, -4, -5}
    for removed in graph:
        subgraph = {u: neighbors - {removed} for u, neighbors in graph.items() if u != removed}
        assert o10.color_interference_graph(subgraph, 2)["status"] == STATUS_PROVEN_FEASIBLE

    monkeypatch.setattr(o10, "color_interference_graph", lambda *args: {"status": STATUS_TIMEOUT})
    assert o10.extract_ra_cut("RA-2", *args) is None


@pytest.mark.parametrize("status", [STATUS_TIMEOUT, STATUS_UNKNOWN])
def test_unresolved_ra_never_adds_a_cut(monkeypatch, status):
    monkeypatch.setattr(search, "register_allocation", lambda *args, **kw: {
        "model": "M_abstract", "status": status, "proven_infeasible": True,
    })
    for mode in o10.RA_MODES:
        assert o10.extract_ra_cut(
            mode, {}, {}, [], 1, 1,
            {"model": "M_abstract", "status": status, "proven_infeasible": True}, [],
        ) is None
        result = o10.solve_minimum_ii_o10([0], [], TWO_PES, 1, mode=mode, max_ii=2)
        assert result["status"] == status
        assert len(result["attempts"]) == 1
        attempt = result["attempts"][0]
        assert attempt["sat_calls"] == attempt["mappings_tested"] == 1
        assert attempt["mappings_blocked"] == attempt["proven_ra_failures"] == 0


def benchmark_rows():
    rows = []
    for name, n, edges, r, max_ii in COHORT:
        variants = [(mode, False) for mode in o10.RA_MODES]
        if r == 0:
            variants.append(("RA-2", True))
        for mode, zero_constraints in variants:
            result = o10.solve_minimum_ii_o10(
                range(n), edges, TWO_PES, r, mode=mode, max_ii=max_ii,
                zero_register_constraints=zero_constraints, ra_timeout_seconds=1,
            )
            attempts = result["attempts"]
            lengths = [length for attempt in attempts for length in attempt["cut_sizes"]]
            rows.append({
                "case": name,
                "mode": mode,
                "zero_register_constraints": zero_constraints,
                "status": result["status"],
                "minimum_ii": result["minimum_ii"],
                "min_ii_time_seconds": result["min_ii_time_seconds"],
                "sat_calls": sum(a["sat_calls"] for a in attempts),
                "ra_calls": sum(a["mappings_tested"] for a in attempts),
                "proven_ra_failures": sum(a["proven_ra_failures"] for a in attempts),
                "cuts": len(lengths),
                "avg_cut_length": mean(lengths) if lengths else None,
                "static_clauses": sum(a["extra_clauses"] for a in attempts),
                "attempts": [
                    {key: a[key] for key in (
                        "II", "status", "failure_reason", "sat_calls", "mappings_tested",
                        "proven_ra_failures", "cut_sizes", "extra_clauses",
                    )}
                    for a in attempts
                ],
            })
    return rows


def test_cohort_completes_with_real_ra_pressure():
    rows = benchmark_rows()
    for row in rows:
        expected = next(case[-1] for case in COHORT if case[0] == row["case"])
        assert row["status"] == STATUS_PROVEN_FEASIBLE
        assert row["minimum_ii"] == expected
        assert row["ra_calls"] == 1 + row["proven_ra_failures"]
        assert row["cuts"] == row["proven_ra_failures"]
        if row["zero_register_constraints"]:
            assert row["static_clauses"] > 0 and row["cuts"] == 0
        elif row["mode"] in ("RA-0", "RA-1"):
            assert row["proven_ra_failures"] >= 2
    for name, *_ in COHORT:
        cuts = {row["mode"]: row["avg_cut_length"] for row in rows
                if row["case"] == name and not row["zero_register_constraints"]}
        assert cuts["RA-2"] < cuts["RA-1"]


if __name__ == "__main__":
    table = Path("docs/overnight_optimization/20261215t165621z/tables/o10_ra_bench.json")
    table.write_text(json.dumps({
        "base_sha": "240a007b3b895de0c88496bc9cb834633feca4ff",
        "solver": "g3",
        "python": platform.python_version(),
        "pysat": pysat.__version__,
        "platform": platform.platform(),
        "ra_timeout_seconds_per_coloring": 1,
        "connections": {pe: sorted(neighbors) for pe, neighbors in TWO_PES.items()},
        "cohort": [
            {"case": name, "nodes": list(range(n)), "edges": edges, "register_count": r, "max_ii": ii}
            for name, n, edges, r, ii in COHORT
        ],
        "rows": benchmark_rows(),
    }, indent=2) + "\n")
