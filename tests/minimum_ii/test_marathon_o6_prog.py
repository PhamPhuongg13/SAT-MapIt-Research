"""Tier-0 correctness and minimum-II verification for O6-Prog (WP12)."""

from itertools import product

import pytest
from pysat.solvers import Solver

from src import cgra_o6_progressive as o6p
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
)

NODES = tuple("abcdef")
EDGES = tuple((u, v, 0) for u, v in ("ab", "af", "cd", "ce", "cf", "df"))
LINKS = {0: {1}, 1: {0, 2}, 2: {1}}


def _build_projection_fixture():
    ii = 3
    edges = (("u", "v", 1), ("u", "v", 0), ("w", "w", 1))
    links = {0: {1}, 1: set(), 2: set()}
    positions = {
        "u": [(0, 2)],
        "v": [(0, t) for t in range(-1, 6)] + [(1, t) for t in range(-1, 6)],
        "w": [(0, 0), (0, 3), (2, 0)],
        "z": [(0, 1), (0, 4), (2, 1)],
    }
    info = {}
    placements = {}
    for node, candidates in positions.items():
        placements[node] = []
        for pe, time in candidates:
            lit = 100 + 7 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, time % ii, -(time // ii) - 1
    return ii, edges, links, placements, info


@pytest.mark.parametrize("base_variant", o6p.BASE_VARIANTS)
def test_o4_and_o5_promoted_projection_matches_oracle(base_variant):
    ii, edges, links, placements, info = _build_projection_fixture()
    for graph in (edges, edges[::2], edges[1:]):
        stats = {}
        with Solver(name="g3") as solver:
            solver.append_formula(_iter_c1_stream(placements, max(info) + 1, "hybrid", 6, stats))
            solver.append_formula(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
            enc = o6p.ProgressiveO6Encoder(
                placements, info, graph, links, ii, stats["next_var"], base_variant=base_variant,
            )
            solver.append_formula(enc.iter_base_clauses())

            if graph == edges[1:]:
                overwritten = [
                    placements["u"][0],
                    placements["v"][-1],
                    placements["w"][0],
                    placements["z"][-1],
                ]
                assert solver.solve(assumptions=overwritten) is True

            for edge in graph:
                for src in placements[edge[0]]:
                    solver.append_formula(enc.promote_edge_source(edge, src))
                    # Idempotent re-promotion emits nothing.
                    assert enc.promote_edge_source(edge, src) == []

            for chosen in product(*placements.values()):
                mapping = {
                    node: (pe, cycle - (iteration + 1) * ii)
                    for node, pe, cycle, iteration in (info[lit] for lit in chosen)
                }
                valid, _ = validate_mapping(placements, graph, links, ii, mapping)
                assert solver.solve(assumptions=list(chosen)) is valid


@pytest.mark.parametrize("base_variant", o6p.BASE_VARIANTS)
@pytest.mark.parametrize("policy", o6p.POLICIES)
@pytest.mark.parametrize("registers", [None, 0, 4])
@pytest.mark.parametrize("max_ii", [1, 4])
def test_minimum_ii_matches_always_o6_eager(base_variant, policy, registers, max_ii):
    args = NODES, EDGES, LINKS, registers
    eager_o6 = solve_compact_min_ii(*args, max_ii=max_ii, variant="O6")
    result = o6p.solve_o6_progressive_min_ii(
        *args, max_ii=max_ii, base_variant=base_variant, policy=policy,
    )
    assert (result["status"], result["minimum_ii"]) == (eager_o6["status"], eager_o6["minimum_ii"])
    if result["minimum_ii"] is not None:
        valid, reasons = validate_mapping(NODES, EDGES, LINKS, result["minimum_ii"], result["mapping"])
        assert valid, reasons
        if registers is not None:
            alloc = result["register_allocation"]
            assert alloc["status"] == STATUS_PROVEN_FEASIBLE
            assert alloc["proven_feasible"] is True


@pytest.mark.parametrize("policy", o6p.POLICIES)
def test_policies_promote_and_record_metrics(policy):
    result = o6p.solve_o6_progressive_min_ii(
        NODES, EDGES, LINKS, min_ii=3, max_ii=3, policy=policy, promote_after=1,
    )
    trace = result["runtime_feature_trace"]
    assert result["status"] == STATUS_PROVEN_FEASIBLE
    assert trace["cegar_cuts"] > 0
    prog = trace["o6_progressive"][3]
    assert prog["rounds"] > 0
    assert prog["promotions"] > 0
    assert prog["promotion_clauses"] > 0


def test_conflict_budget_escalation_triggers_on_hard_ii():
    # Cyclic graph infeasible at II=2 under 3-PE line topology.
    edges = (
        ("a", "c", 0), ("a", "f", 0), ("b", "e", 0), ("b", "f", 0),
        ("c", "f", 0), ("e", "f", 0), ("c", "a", 1), ("e", "a", 1), ("f", "e", 1),
    )
    eager_o6 = solve_compact_min_ii(NODES, edges, LINKS, min_ii=2, max_ii=2, variant="O6")
    result = o6p.solve_o6_progressive_min_ii(
        NODES, edges, LINKS, min_ii=2, max_ii=2,
        policy="conflict_budget", promote_after=2,
        escalation_rounds=1, escalation_cuts=1, escalation_sat_conflicts=1,
    )
    assert result["status"] == eager_o6["status"] == o6p.SEARCH_LIMIT_REACHED
    assert result["minimum_ii"] is None
    assert result["certified_lb"] == 3
    prog = result["runtime_feature_trace"]["o6_progressive"][2]
    assert prog["escalated"] is True
    assert prog["escalation_reason"] in ("rounds", "cuts", "sat_conflicts")


@pytest.mark.parametrize("policy", o6p.POLICIES)
def test_bounded_unsat_matches_eager_o6(policy):
    edges = (
        ("a", "c", 0), ("a", "f", 0), ("b", "e", 0), ("b", "f", 0),
        ("c", "f", 0), ("e", "f", 0), ("c", "a", 1), ("e", "a", 1), ("f", "e", 1),
    )
    eager_o6 = solve_compact_min_ii(NODES, edges, LINKS, min_ii=2, max_ii=2, variant="O6")
    result = o6p.solve_o6_progressive_min_ii(
        NODES, edges, LINKS, min_ii=2, max_ii=2, policy=policy, promote_after=1,
    )
    assert result["status"] == eager_o6["status"] == o6p.SEARCH_LIMIT_REACHED
    assert result["minimum_ii"] is None
    assert result["certified_lb"] == 3


def test_refinement_budget_exhaustion_never_turns_into_unsat():
    result = o6p.solve_o6_progressive_min_ii(
        NODES, EDGES, LINKS, min_ii=3, max_ii=5, max_refinements=0,
    )
    assert result["status"] == STATUS_TIMEOUT
    assert result["unresolved_ii"] == result["certified_lb"] == 3
    assert result["minimum_ii"] is None
    assert result["failure_reason"] == "REFINEMENT_BUDGET_EXHAUSTED"
    assert list(result["runtime_feature_trace"]["o6_progressive"]) == [3]


@pytest.mark.parametrize("budget", [0, 1])
def test_sat_conflict_budget_exhaustion_never_turns_into_unsat(budget):
    # At II=2 on this cyclic graph, Glucose3 needs >1 conflicts to refute/solve.
    edges = (
        ("a", "c", 0), ("a", "f", 0), ("b", "e", 0), ("b", "f", 0),
        ("c", "f", 0), ("e", "f", 0), ("c", "a", 1), ("e", "a", 1), ("f", "e", 1),
    )
    result = o6p.solve_o6_progressive_min_ii(
        NODES, edges, LINKS, min_ii=2, max_ii=4,
        policy="conflict_budget",
        escalation_rounds=1,
        max_sat_conflicts=budget,
    )
    if result["status"] != o6p.SEARCH_LIMIT_REACHED:
        assert result["status"] == STATUS_TIMEOUT
        assert result["unresolved_ii"] == result["certified_lb"] == 2
        assert result["minimum_ii"] is None
        assert result["failure_reason"] == "SAT_CONFLICT_BUDGET_EXHAUSTED"


def test_sat_solve_limited_none_never_turns_into_unsat(monkeypatch):
    class FakeSolver:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def append_formula(self, formula):
            list(formula)

        def add_clause(self, clause):
            pass

        def conf_budget(self, budget):
            pass

        def accum_stats(self):
            return {"conflicts": 1}

        def solve_limited(self):
            return None

        def solve(self):
            return None

    monkeypatch.setattr(o6p, "Solver", FakeSolver)
    res_budget = o6p.solve_o6_progressive_min_ii(
        ("u",), (), {0: set()}, 4, max_ii=3, max_sat_conflicts=10,
    )
    assert res_budget["status"] == STATUS_TIMEOUT
    assert res_budget["unresolved_ii"] == res_budget["certified_lb"] == 1
    assert res_budget["minimum_ii"] is None

    res_plain = o6p.solve_o6_progressive_min_ii(("u",), (), {0: set()}, 4, max_ii=3)
    assert res_plain["status"] == STATUS_UNKNOWN
    assert res_plain["unresolved_ii"] == res_plain["certified_lb"] == 1
    assert res_plain["minimum_ii"] is None


def test_wall_timeout_zero_never_turns_into_unsat():
    result = o6p.solve_o6_progressive_min_ii(
        NODES, EDGES, LINKS, 4, min_ii=2, max_ii=5, timeout_seconds=0.0,
    )
    assert result["status"] == STATUS_TIMEOUT
    assert result["unresolved_ii"] == result["certified_lb"] == 2
    assert result["minimum_ii"] is None


@pytest.mark.parametrize("ra_status", [STATUS_TIMEOUT, STATUS_UNKNOWN])
def test_incomplete_ra_never_advances_ii(monkeypatch, ra_status):
    monkeypatch.setattr(o6p, "register_allocation", lambda *args, **kwargs: {"status": ra_status})
    result = o6p.solve_o6_progressive_min_ii(("u",), (), {0: set()}, 4, max_ii=3)
    assert result["status"] == ra_status
    assert result["unresolved_ii"] == result["certified_lb"] == 1
    assert result["minimum_ii"] is None


def test_ra_infeasible_with_none_cut_returns_unknown(monkeypatch):
    monkeypatch.setattr(
        o6p, "register_allocation",
        lambda *args, **kwargs: {"status": o6p.STATUS_PROVEN_INFEASIBLE, "proven_infeasible": True},
    )
    monkeypatch.setattr(o6p, "extract_certified_ra_core_cut", lambda *args, **kwargs: None)
    result = o6p.solve_o6_progressive_min_ii(("u",), (), {0: set()}, 0, max_ii=3)
    assert result["status"] == STATUS_UNKNOWN
    assert result["unresolved_ii"] == result["certified_lb"] == 1
    assert result["minimum_ii"] is None


def test_empty_graph_and_invalid_args():
    res = o6p.solve_o6_progressive_min_ii((), (), {0: set()}, 4, min_ii=2, max_ii=4)
    assert res["status"] == STATUS_PROVEN_FEASIBLE
    assert res["minimum_ii"] == 2
    assert res["mapping"] == {}

    with pytest.raises(ValueError):
        o6p.solve_o6_progressive_min_ii(NODES, EDGES, LINKS, base_variant="O9")
    with pytest.raises(ValueError):
        o6p.solve_o6_progressive_min_ii(NODES, EDGES, LINKS, policy="bad")
    with pytest.raises(ValueError):
        o6p.solve_o6_progressive_min_ii(NODES, EDGES, LINKS, group_level="bad")
    with pytest.raises(ValueError):
        o6p.solve_o6_progressive_min_ii(NODES, EDGES, LINKS, promote_after=0)
    with pytest.raises(ValueError):
        o6p.solve_o6_progressive_min_ii(NODES, EDGES, LINKS, max_refinements=-1)
    with pytest.raises(ValueError):
        o6p.solve_o6_progressive_min_ii(NODES, EDGES, LINKS, max_sat_conflicts=-1)
    with pytest.raises(ValueError):
        o6p.solve_o6_progressive_min_ii(NODES, EDGES, LINKS, timeout_seconds=-0.1)


@pytest.mark.parametrize("seed", range(8))
def test_differential_random_graphs_match_always_o6_eager(seed):
    import random
    from src.cgra_physical_stage6 import torus_connections

    rng = random.Random(20261215 + seed)
    n = rng.randint(4, 7)
    nodes = tuple(f"n{i}" for i in range(n))
    edges = []
    for i in range(n - 1):
        edges.append((nodes[i], nodes[i + 1], 0))
    for _ in range(rng.randint(1, 5)):
        u = rng.randrange(0, n - 1)
        v = rng.randrange(u + 1, n)
        edges.append((nodes[u], nodes[v], 0))
    if seed % 2 == 1:
        u = rng.randrange(1, n)
        v = rng.randrange(0, u)
        edges.append((nodes[u], nodes[v], rng.choice((1, 2))))
    edges = tuple(dict.fromkeys(edges))
    links = torus_connections(2, 2)
    regs = rng.choice((None, 1, 2))

    ref = solve_compact_min_ii(nodes, edges, links, regs, max_ii=6, variant="O6")
    base = "O4" if seed % 2 == 0 else "O5"
    pol = o6p.POLICIES[seed % len(o6p.POLICIES)]
    got = o6p.solve_o6_progressive_min_ii(
        nodes, edges, links, regs, max_ii=6, base_variant=base, policy=pol,
    )
    assert (got["status"], got["minimum_ii"]) == (ref["status"], ref["minimum_ii"])
    if got["minimum_ii"] is not None:
        assert validate_mapping(nodes, edges, links, got["minimum_ii"], got["mapping"])[0]
