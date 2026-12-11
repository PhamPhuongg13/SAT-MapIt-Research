import json
import os
import sys
from itertools import product
from pathlib import Path
from random import Random

import pytest

from src import cgra_min_ii_verified as minimum
from src.cgra_fixed_ii_verified import build_fixed_ii_problem
from src.cgra_verified import recurrence_lower_bound
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import register_allocation
from tests.minimum_ii.oracle import fixed_ii_witness, minimum_ii_oracle
from tests.register_allocation.simulator import simulate_allocation


COUNTEREXAMPLES = Path("docs/04_minimum_ii_correctness/counterexamples")
FEASIBLE = minimum.STATUS_PROVEN_FEASIBLE
INFEASIBLE = minimum.STATUS_PROVEN_INFEASIBLE
LIMIT = minimum.SEARCH_LIMIT_REACHED


def test_lower_bounds_and_precision(monkeypatch):
    assert minimum.compute_mii([], [], 1) == 1
    assert minimum.compute_res_ii(5, 2) == 3
    assert minimum.compute_rec_ii([0, 1], []) == 0
    assert minimum.compute_rec_ii([0], [(0, 0, 1)]) == 1
    assert minimum.compute_rec_ii([0], [(0, 0, 2)]) == 1
    assert minimum.compute_rec_ii([0, 1, 2, 3], [(0, 1, 0), (1, 0, 2),
                                               (1, 2, 0), (2, 0, 1)]) == 3
    assert minimum.compute_rec_ii([0, 1, 2], [(0, 1, 0), (1, 2, 0), (2, 0, 2)]) == 2
    assert minimum.compute_res_ii(2**53 + 1, 1) == 2**53 + 1
    assert recurrence_lower_bound([(2**53 + 1, 1)]) == 2**53
    monkeypatch.setattr(minimum, "recurrence_cycles", lambda *_: [(2**53 + 1, 1)])
    assert minimum.compute_rec_ii([0], []) == 2**53 + 1


@pytest.mark.parametrize("nodes,edges,links,registers,cap", [
    ([0, 0], [], {0: []}, 0, 1),
    ([0], [(0, 0, 0)], {0: []}, 0, 1),
    ([0, 1], [(0, 1, 0), (1, 0, 0)], {0: []}, 0, 1),
    ([0], [(0, 1, 0)], {0: []}, 0, 1),
    ([0], [(0, 0, True)], {0: []}, 0, 1),
    ([0], [(0, 0, -1)], {0: []}, 0, 1),
    ([0], [], {}, 0, 1),
    ([0], [], {0: [5]}, 0, 1),
    ([0], [], {"0": []}, 0, 1),
    ([0], [], {0: []}, -1, 1),
    ([0], [], {0: []}, 0, False),
])
def test_input_contract(nodes, edges, links, registers, cap):
    with pytest.raises(ValueError):
        minimum.solve_minimum_ii(nodes, edges, links, registers, max_II=cap)


def test_fix_ii_input_and_iterator_contract():
    with pytest.raises(ValueError):
        minimum.solve_fixed_ii_with_ra([], [], {0: []}, 0, 0)
    result = minimum.solve_minimum_ii(
        iter([0, 1]), iter([(0, 1, 0)]), {0: iter([1]), 1: iter([])}, 0, max_II=1,
    )
    assert result["minimum_ii"] == 1
    assert {node: pe for node, (pe, _) in result["mapping"].items()} == {0: 0, 1: 1}


def test_projected_blocking_clause():
    var_info = {1: ("A", 0, 0, 0), 2: ("A", 0, 1, 0),
                3: ("B", 0, 1, 0), 4: ("B", 0, 0, 0)}
    selected = minimum.get_selected_literals([7, 1, -2, 3, -4, -9], var_info, ["A", "B"])
    block = minimum.build_blocking_clause(selected)
    assert block == [-1, -3]
    for mapping_lits, aux in product(({1, 3}, {1, 4}, {2, 3}, {2, 4}), (-7, 7)):
        assignment = mapping_lits | {aux}
        assert any(-literal not in assignment for literal in block) == (mapping_lits != {1, 3})
    for bad_model in ([1, 2, 3], [1], [1, 1, 3], [7]):
        with pytest.raises(ValueError, match="exactly one"):
            minimum.get_selected_literals(bad_model, var_info, ["A", "B"])


def case_data(case):
    data = json.loads((COUNTEREXAMPLES / f"{case}.json").read_text())
    return (data, data["nodes"], [tuple(edge) for edge in data["edges"]],
            {int(pe): set(links) for pe, links in data["connections"].items()})


def test_first_mapping_failure(monkeypatch):
    data, nodes, edges, links = case_data("MII-CE-001")
    II = data["II"]
    budget = data["register_count"]
    bad = {node: tuple(slot) for node, slot in data["mapping_a"].items()}
    good = {node: tuple(slot) for node, slot in data["mapping_b"].items()}

    assert validate_mapping(nodes, edges, links, II, bad) == (True, [])
    assert validate_mapping(nodes, edges, links, II, good) == (True, [])
    failed = register_allocation(bad, edges, II, budget, nodes, links, "absolute")
    valid = register_allocation(good, edges, II, budget, nodes, links, "absolute")
    assert failed["status"] == INFEASIBLE
    assert failed["failure_reason"] == "INSUFFICIENT_REGISTERS"
    assert failed["live_ranges"] == {0: {"A": (0, 2), "X": (1, 3)}}
    assert failed["graphs"] == {0: {"A": {"X"}, "X": {"A"}}}
    assert valid["status"] == FEASIBLE
    assert valid["live_ranges"] == {}
    assert all(spec["type"] == "OR" for spec in valid["assignments"].values())

    natural = minimum.solve_minimum_ii(nodes, edges, links, budget, max_II=II)
    assert natural["minimum_ii"] == 4

    # Ask a real incremental SAT backend for particular models in order.
    # Assumptions apply to each query only. The bad query must become UNSAT.
    problem = build_fixed_ii_problem(nodes, edges, links, II)
    horizon = problem["horizon"]
    lookup = {info: literal for literal, info in problem["var_info"].items()}

    def model_assumptions(mapping):
        return [lookup[node, pe, (t - horizon) % II, (horizon - 1 - t) // II]
                for node, (pe, t) in mapping.items()]

    bad_assumptions = model_assumptions(bad)
    good_assumptions = model_assumptions(good)
    original_solver = minimum.Solver
    tried = []
    blocks = []
    traces = []
    original_ra = minimum.register_allocation

    def trace_ra(mapping, *args, **kwargs):
        answer = original_ra(mapping, *args, **kwargs)
        traces.append(answer["status"])
        return answer

    class OrderedSolver(original_solver):
        def solve(self):
            tried.append(len(tried))
            if len(tried) == 1:
                return super().solve(assumptions=bad_assumptions)
            assert len(tried) == 2
            assert super().solve(assumptions=bad_assumptions) is False
            return super().solve(assumptions=good_assumptions)

        def get_model(self):
            return super().get_model() + [problem["next_var"]]

        def add_clause(self, clause, no_return=True):
            blocks.append(set(clause))
            return super().add_clause(clause, no_return=no_return)

    monkeypatch.setattr(minimum, "Solver", OrderedSolver)
    monkeypatch.setattr(minimum, "register_allocation", trace_ra)
    result = minimum.solve_minimum_ii(nodes, edges, links, budget, max_II=4)
    assert traces == [INFEASIBLE, FEASIBLE]
    assert blocks == [{-literal for literal in bad_assumptions}]
    assert result["minimum_ii"] == 4
    assert result["examined_ii"] == [4]
    assert result["mapping"] == good
    assert_witness(nodes, edges, links, budget, result["per_ii_results"][II])
    assert result["mappings_tested"] == 2
    assert result["mappings_blocked"] == 1
    print("CE-001:", horizon, bad_assumptions, good_assumptions, traces, blocks)
    print("Natural Stage 4:", natural["status"], natural["minimum_ii"],
          natural["mappings_tested"], natural["mappings_blocked"], natural["mapping"])


def test_kms_false_unsat_can_hide_the_minimum():
    data, nodes, edges, links = case_data("MII-CE-002")
    II = data["II"]
    # Stage 2 reproduced this critical-path KMS for the fan-out.
    from src.fixed_ii_reference import exhaustive_witness
    assert exhaustive_witness(nodes, edges, links, II, horizon=2) is None
    result = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=II)
    assert result["mII"] == result["minimum_ii"] == 2
    assert_witness(nodes, edges, links, 0, result["per_ii_results"][II])
    print("CE-002:", result["status"], result["minimum_ii"], result["mapping"])


def test_legacy_coloring_rejects_a_mapping_at_minimum():
    data, nodes, edges, links = case_data("MII-CE-003")
    mapping = {int(node): tuple(slot) for node, slot in data["absolute_mapping"].items()}
    II, budget = data["II"], data["register_count"]
    assert validate_mapping(nodes, edges, links, II, mapping) == (True, [])
    allocation = register_allocation(mapping, edges, II, budget, nodes, links, "absolute")
    assert allocation["status"] == FEASIBLE
    assert max(map(len, allocation["graphs"][0].values())) + 1 == 3 > budget
    result = minimum.solve_minimum_ii(nodes, edges, links, budget, max_II=II)
    assert result["minimum_ii"] == result["mII"] == 5
    print("CE-003:", allocation["allocation"], result["minimum_ii"])


def test_official_recurrence_overestimate():
    root = os.getenv("SAT_MAPIT_OFFICIAL_DIR")
    if root is None:
        pytest.skip("set SAT_MAPIT_OFFICIAL_DIR to run the pinned recurrence audit")

    import subprocess
    data, nodes, edges, links = case_data("MII-CE-004")
    assert subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == (
        "82c30993b087fb1b836f7e5d485bcc6db04b6fe7"
    )
    script = """
from DFG import DFG, node, edge
from mapper import Mapper
g = DFG()
ns = [node(0,-1,-1,-1,"phi",0), node(1,-1,-1,-1,"add",0), node(2,-1,-1,-1,"add",0)]
for i in ns:
    g.addNode(i)
for u, v, d in [(0,1,0),(1,2,0),(2,0,2)]:
    g.addEdge(edge(ns[u],ns[v],d,1))
assert Mapper(3, 1, 0, g, "stage4_rec").getStartingII() == 3
"""
    observed = subprocess.check_output(
        [sys.executable, "-c", script], cwd=Path(root) / "mapper", text=True, timeout=10,
    )
    assert "REC 3" in observed and "RES 1" in observed
    print(observed.strip())
    verified = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=2)
    assert verified["minimum_ii"] == minimum_ii_oracle(nodes, edges, links, 0, 2) == 2


def test_lower_bound_and_bounded_exhaustion():
    nodes, edges, links = ["A", "B"], [("A", "A", 1)], {0: []}
    below = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=1)
    assert (below["status"], below["mII"], below["examined_ii"]) == (LIMIT, 2, [])
    exact = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=2)
    assert exact["status"] == LIMIT
    assert exact["minimum_ii"] is None
    assert exact["examined_ii"] == [2]
    assert exact["per_ii_results"][2]["status"] == INFEASIBLE
    assert exact["mappings_tested"] == exact["mappings_blocked"] > 0


def test_advances_after_proof_only():
    # With no cross-PE link, both ends must share a PE even though ResII=1.
    nodes, edges = [0, 1], [(0, 1, 0)]
    result = minimum.solve_minimum_ii(nodes, edges, {0: [], 1: []}, 0, max_II=2)
    assert result["mII"] == 1
    assert result["examined_ii"] == [1, 2]
    assert result["per_ii_results"][1]["status"] == INFEASIBLE
    assert result["minimum_ii"] == 2
    assert result["failure_reason"] is None
    assert result["mappings_tested"] == 1


def test_sat_unknown_stops_minimum_search(monkeypatch):
    class UnknownSolver(minimum.Solver):
        def solve(self):
            return None

    monkeypatch.setattr(minimum, "Solver", UnknownSolver)
    result = minimum.solve_minimum_ii([0], [], {0: []}, 0, max_II=2)
    assert result["status"] == minimum.STATUS_UNKNOWN
    assert result["examined_ii"] == [1]
    assert result["minimum_ii"] is result["mapping"] is None
    assert result["mappings_tested"] == result["mappings_blocked"] == 0


@pytest.mark.parametrize("status,model,expected", [
    ("TIMEOUT", "M_abstract", "TIMEOUT"),
    ("UNKNOWN", "M_abstract", "UNKNOWN"),
    ("UNSUPPORTED", "M_abstract", "UNSUPPORTED"),
    ("CONSERVATIVE_REJECT", "M_abstract", "CONSERVATIVE_REJECT"),
    ("PROVEN_INFEASIBLE", "M_isa_general", "UNKNOWN"),
    ("PROVEN_INFEASIBLE", "M_abstract", "UNKNOWN"),
    ("PROVEN_FEASIBLE", "M_abstract", "UNKNOWN"),
    ("UNRECOGNIZED", "M_abstract", "UNKNOWN"),
])
def test_unresolved_ra_stops_without_blocking(monkeypatch, status, model, expected):
    monkeypatch.setattr(minimum, "register_allocation",
                        lambda *a, **kw: {"status": status, "model": model})
    result = minimum.solve_minimum_ii([0], [], {0: []}, 0, max_II=2)
    assert result["status"] == expected
    assert result["examined_ii"] == [1]
    assert result["minimum_ii"] is result["mapping"] is None
    assert result["mappings_tested"] == 1
    assert result["mappings_blocked"] == 0


def test_actual_allocator_timeout_propagates(monkeypatch):
    from types import SimpleNamespace

    from src import register_allocator_verified as allocator

    clock = iter([0.0, 1.0])
    monkeypatch.setattr(allocator, "time", SimpleNamespace(monotonic=lambda: next(clock)))
    # A's full-period recurrence must survive the write by B at the other slot.
    answer = minimum.solve_minimum_ii(
        ["A", "B"], [("A", "A", 1)], {0: []}, 1, max_II=3, ra_timeout_seconds=0.5,
    )
    assert answer["status"] == "TIMEOUT"
    assert answer["failure_reason"] == "COLORING_TIMEOUT"
    assert answer["examined_ii"] == [2]
    assert answer["minimum_ii"] is None
    assert answer["mappings_tested"] == 1
    assert answer["mappings_blocked"] == 0


def test_component_translation_preserves_ra():
    nodes, edges, links = ["A", "B", "X", "Y"], [("A", "B", 0), ("X", "Y", 0)], {0: []}
    # Two wrapped live ranges interfere although different components are
    # independently shifted along the absolute timeline.
    mapping = {"A": (0, 3), "X": (0, 4), "B": (0, 5), "Y": (0, 6)}
    translated = {node: (pe, t + (8 if node in {"A", "B"} else -12))
                  for node, (pe, t) in mapping.items()}
    allocations = []
    for placement in (mapping, translated):
        assert validate_mapping(nodes, edges, links, 4, placement) == (True, [])
        ra = register_allocation(placement, edges, 4, 2, nodes, links, "absolute")
        assert ra["status"] == FEASIBLE
        allocations.append(ra)
        assert simulate_allocation(
            nodes, edges, links, 4, 2, placement, ra["assignments"], ra["outregs"],
            convention="absolute",
        ).valid_steady_state
    assert allocations[0]["live_ranges"] == allocations[1]["live_ranges"] == {
        0: {"A": (3, 5), "X": (0, 2)}
    }
    assert allocations[0]["graphs"] == allocations[1]["graphs"] == {0: {"A": {"X"}, "X": {"A"}}}


def test_invalid_decoding_raises_before_ra(monkeypatch):
    monkeypatch.setattr(minimum, "decode_mapping", lambda *a: {"A": (1, 0)})
    with pytest.raises(AssertionError, match="invalid mapping"):
        minimum.solve_fixed_ii_with_ra(["A"], [], {0: []}, 1, 0)


def test_folding_consistency_guard(monkeypatch):
    real_decode = minimum.decode_mapping

    def wrong_period(selected, info, II, horizon):
        return {node: (pe, t + II) for node, (pe, t) in
                real_decode(selected, info, II, horizon).items()}

    monkeypatch.setattr(minimum, "decode_mapping", wrong_period)
    with pytest.raises(AssertionError, match="folded mapping"):
        minimum.solve_fixed_ii_with_ra(["A"], [], {0: []}, 2, 0)


def assert_witness(nodes, edges, links, budget, result):
    II = result["II"]
    absolute, folded = result["mapping"], result["folded_mapping"]
    allocation = result["register_allocation"]
    assert validate_mapping(nodes, edges, links, II, absolute) == (True, [])
    horizon = build_fixed_ii_problem(nodes, edges, links, II)["horizon"]
    for node, (pe, time) in absolute.items():
        assert folded[node] == (pe, (time - horizon) % II, (horizon - 1 - time) // II)
    assert simulate_allocation(
        nodes, edges, links, II, budget, absolute, allocation["assignments"],
        allocation["outregs"], convention="absolute",
    ).valid_steady_state


@pytest.mark.parametrize("nodes,edges,links,registers,expected", [
    ([], [], {0: []}, 0, 1),
    ([0], [(0, 0, 1)], {0: []}, 0, 1),
    ([0], [(0, 0, 2)], {0: []}, 2, None),
    ([0, 1], [(0, 0, 1)], {0: []}, 1, 2),
    ([0, 1, 2], [(0, 1, 0), (1, 2, 0), (2, 0, 2)], {0: [1], 1: [0]}, 1, 2),
    ([0, 1, 2], [(0, 1, 0), (1, 2, 0), (2, 0, 2)], {0: [1], 1: []}, 1, None),
    ([0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: []}, 0, None),
    ([0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: []}, 1, 3),
])
def test_hand_solved_instances(nodes, edges, links, registers, expected):
    cap = 3
    answer = minimum.solve_minimum_ii(nodes, edges, links, registers, max_II=cap)
    assert answer["minimum_ii"] == minimum_ii_oracle(nodes, edges, links, registers, cap) == expected
    if expected is not None:
        assert_witness(nodes, edges, links, registers, answer["per_ii_results"][expected])
    else:
        assert answer["status"] == LIMIT


def assert_agreement(nodes, edges, links, registers, cap):
    expected = None
    for II in range(1, cap + 1):
        brute = fixed_ii_witness(nodes, edges, links, II, registers)
        if expected is None and brute is not None:
            expected = II
        actual = minimum.solve_fixed_ii_with_ra(nodes, edges, links, II, registers)
        assert actual["status"] == (FEASIBLE if brute is not None else INFEASIBLE), (
            nodes, edges, links, registers, II, actual["status"], brute,
        )
        if brute is not None:
            assert_witness(nodes, edges, links, registers, actual)
    result = minimum.solve_minimum_ii(nodes, edges, links, registers, max_II=cap)
    assert result["status"] == (FEASIBLE if expected is not None else LIMIT)
    assert result["minimum_ii"] == expected


def test_exhaustive_two_nodes():
    # One edge per ordered pair or absence. Zero-distance cycles excluded.
    nodes = [0, 1]
    count = 0
    for loop_a, loop_b, ab, ba in product((None, 1, 2), (None, 1, 2),
                                         (None, 0, 1, 2), (None, 0, 1, 2)):
        if ab == ba == 0:
            continue
        edges = [(u, v, d) for u, v, d in
                 ((0, 0, loop_a), (1, 1, loop_b), (0, 1, ab), (1, 0, ba)) if d is not None]
        for links, R in product(({0: []}, {0: [], 1: []}, {0: [1], 1: []},
                                 {0: [], 1: [0]}, {0: [1], 1: [0]}), (0, 1)):
            assert_agreement(nodes, edges, links, R, cap=2)
            count += 1
    assert count == 1350
    print(f"Exhaustive: {count} instances, {2 * count} fixed-II comparisons, {count} minimum-II comparisons")


def test_randomized_three_nodes():
    rng = Random(4021)
    nodes = [0, 1, 2]
    cases = set()
    while len(cases) < 100:
        links = {0: [1] if rng.randrange(2) else [], 1: [0] if rng.randrange(2) else []}
        edges = []
        for u, v in product(nodes, repeat=2):
            if rng.random() < 0.31:
                edges.append((u, v, rng.randint(int(u >= v), 2)))
        budget = rng.randrange(3)
        case = (tuple(edges), bool(links[0]), bool(links[1]), budget)
        if case in cases:
            continue
        cases.add(case)
        assert_agreement(nodes, edges, links, budget, cap=3)
    print("Fuzz seed 4021: 100 distinct instances, 300 fixed-II comparisons, 100 minimum-II comparisons")
