import itertools
from dataclasses import dataclass
import importlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

import pytest
from pysat.solvers import Solver
from z3 import Bool, Not, Or, sat, unsat

from src.cgra_fixed_ii_verified import build_fixed_ii_problem, decode_mapping
from src.cgra_verified import inverse_fold
from src.fixed_ii_reference import exhaustive_witness, validate_mapping
from tests.test_official_backedge_integration import load_official_mapper


SCENARIOS = [
    ("ii1", ["s", "d"], [("s", "d", 0)], {0: {1}, 1: set()}, 1),
    ("ordinary", ["s", "d"], [("s", "d", 0)], {0: {1}, 1: {0}}, 2),
    ("back", ["s", "d"], [("s", "d", 1)], {0: {1}, 1: {0}}, 2),
    ("self", ["x"], [("x", "x", 1)], {0: set()}, 1),
    ("fanin", ["a", "b", "c"], [("a", "c", 0), ("b", "c", 0)], {0: {1}, 1: {0}}, 3),
    ("fanout", ["a", "b", "c"], [("a", "b", 0), ("a", "c", 0)], {0: {1, 2}, 1: {0}, 2: {0}}, 2),
]


def test_stage2_sat_results_have_independently_valid_witnesses():
    for name, nodes, edges, connections, II in SCENARIOS:
        problem = build_fixed_ii_problem(nodes, edges, connections, II)
        with Solver(name="g3", bootstrap_with=problem["clauses"]) as solver:
            actual = solver.solve()
            mapping = decode_mapping(solver.get_model(), problem["var_info"], II, problem["horizon"]) if actual else None
        bounded_reference = exhaustive_witness(nodes, edges, connections, II, problem["horizon"])
        assert actual == (bounded_reference is not None), name
        if actual:
            assert validate_mapping(nodes, edges, connections, II, mapping)[0], name


def test_fixed_assignment_soundness_and_completeness_on_small_domain():
    nodes = ["s", "d", "z"]
    edges = [("s", "d", 0)]
    connections = {0: {1}, 1: set()}
    II = 2
    problem = build_fixed_ii_problem(nodes, edges, connections, II)
    literal_for = {
        (node, pe, inverse_fold(cycle, iteration, II, problem["horizon"])): variable
        for variable, (node, pe, cycle, iteration) in problem["var_info"].items()
    }
    checked = 0
    for choices in itertools.product(
        [(pe, time) for pe in connections for time in range(3)], repeat=len(nodes)
    ):
        mapping = dict(zip(nodes, choices))
        expected, _ = validate_mapping(nodes, edges, connections, II, mapping)
        selected = {literal_for[(node, *mapping[node])] for node in nodes}
        assumptions = [
            variable if variable in selected else -variable
            for variable in problem["var_info"]
        ]
        with Solver(name="g3", bootstrap_with=problem["clauses"]) as solver:
            actual = solver.solve(assumptions=assumptions)
        assert actual == expected, mapping
        checked += 1
    assert checked == 216


@dataclass
class OfficialNode:
    id: str
    name: str = "add"
    predicate: int = -1


@dataclass
class OfficialEdge:
    source: OfficialNode
    destination: OfficialNode
    distance: int = 0


class OfficialDFG:
    def __init__(self):
        self.nodes = [OfficialNode(node) for node in ["A", "B", "C", "D", "E"]]
        by_id = {node.id: node for node in self.nodes}
        self.edges = [OfficialEdge(by_id["A"], by_id[node]) for node in ["B", "C", "D", "E"]]

    def getNode(self, node_id):
        return next(node for node in self.nodes if node.id == node_id)


def solve_official_current_kms(mapper, prefix):
    literals = []
    for cycle, entries in mapper.KMS.items():
        for iteration, node in entries:
            for pe in range(3):
                literals.append((Bool(f"{prefix}_{node}_{pe}_{cycle}_{iteration}"), node, pe, cycle, iteration))
    node_literals = {node: [] for node in ["A", "B", "C", "D", "E"]}
    occupied = {cycle: {pe: [] for pe in range(3)} for cycle in range(2)}
    nested = {}
    for literal, node, pe, cycle, iteration in literals:
        node_literals[node].append(literal)
        occupied[cycle][pe].append(literal)
        nested.setdefault(cycle, {}).setdefault(node, {}).setdefault(iteration, {})[pe] = literal
    mapper.addConstraint1(node_literals)
    mapper.addConstraint2(occupied)
    empty = {
        cycle: {pe: Not(Or(values)) for pe, values in by_pe.items()}
        for cycle, by_pe in occupied.items()
    }
    assert mapper.addConstraint3(2, nested, empty)
    return mapper.s.check(), {cycle: list(entries) for cycle, entries in mapper.KMS.items()}


def official_fixed_domain_result(official, ms_by_time, schedule_len):
    mapper = official.Mapper(3, 1, 5, OfficialDFG(), "stage2_horizon")
    mapper.MS = ms_by_time
    mapper.scheduleLen = schedule_len
    mapper.generateKMS(2)
    return solve_official_current_kms(mapper, f"stage2_{schedule_len}")


def build_pinned_official_dfg():
    root = Path(os.environ["SAT_MAPIT_OFFICIAL_DIR"]).resolve()
    spec = importlib.util.spec_from_file_location("pinned_official_dfg", root / "mapper" / "DFG.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    dfg = module.DFG()
    # Official DFG declares class-level containers; shadow them per test instance.
    dfg.nodes, dfg.edges = [], []
    dfg.stack, dfg.constants = [], []
    dfg.livein_nodes, dfg.liveout_nodes = [], []
    dfg.livein_edges, dfg.liveout_edges = [], []
    by_id = {}
    for node_id in ["A", "B", "C", "D", "E"]:
        node = module.node(node_id, "", "", -1, "add", 0)
        dfg.addNode(node)
        by_id[node_id] = node
    for destination in ["B", "C", "D", "E"]:
        dfg.addEdge(module.edge(by_id["A"], by_id[destination], 0, 1))
    return dfg


def test_pinned_official_reproduces_critical_horizon_false_unsat():
    official = load_official_mapper()
    restricted, restricted_kms = official_fixed_domain_result(
        official, {0: ["A"], 1: ["B", "C", "D", "E"]}, 1
    )
    extended, extended_kms = official_fixed_domain_result(
        official, {0: ["A"], 1: ["B", "C"], 2: ["D", "E"]}, 2
    )
    assert restricted == unsat
    assert extended == sat
    assert restricted_kms[1] == [(0, "B"), (0, "C"), (0, "D"), (0, "E")]
    assert (1, "D") in extended_kms[0] and (1, "E") in extended_kms[0]


def test_pinned_official_schedule_to_constraints_pipeline_is_false_unsat():
    official = load_official_mapper()
    mapper = official.Mapper(3, 1, 5, build_pinned_official_dfg(), "stage2_full_pipeline")
    mapper.generateMS()
    assert mapper.scheduleLen + 1 == 2
    assert mapper.ASAP == {0: ["A"], 1: ["B", "C", "D", "E"]}
    assert mapper.ALAP == {0: ["A"], 1: ["B", "C", "D", "E"]}
    assert mapper.MS == {0: ["A"], 1: ["B", "C", "D", "E"]}
    mapper.generateKMS(2)
    result, kms = solve_official_current_kms(mapper, "stage2_generated")
    assert kms == {0: [(0, "A")], 1: [(0, "B"), (0, "C"), (0, "D"), (0, "E")]}
    assert result == unsat

    assert exhaustive_witness(
        ["A", "B", "C", "D", "E"],
        [("A", node, 0) for node in ["B", "C", "D", "E"]],
        {0: {1, 2}, 1: {0}, 2: {0}},
        II=2,
        horizon=3,
    ) is not None
    corrected = build_fixed_ii_problem(
        ["A", "B", "C", "D", "E"],
        [("A", node, 0) for node in ["B", "C", "D", "E"]],
        {0: {1, 2}, 1: {0}, 2: {0}},
        II=2,
    )
    with Solver(name="g3", bootstrap_with=corrected["clauses"]) as solver:
        assert solver.solve()


def test_pinned_lite_has_the_same_restricted_kms_construction():
    root_value = os.environ.get("SAT_MAPIT_LITE_DIR")
    if not root_value:
        pytest.skip("set SAT_MAPIT_LITE_DIR to run the pinned Lite integration")
    root = Path(root_value).resolve()
    sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    assert sha == "65f042e4f1e8cf488b366cbc58a5daeea9a308f4"
    mapper_dir = str(root / "Mapper")
    sys.path.insert(0, mapper_dir)
    try:
        sys.modules.pop("Mapper", None)
        lite = importlib.import_module("Mapper")
    finally:
        sys.path.remove(mapper_dir)
    mapper = lite.Mapper(3, 1, OfficialDFG(), "stage2_lite")
    mapper.MS = {0: ["A"], 1: ["B", "C", "D", "E"]}
    mapper.scheduleLen = 1
    mapper.generateKMS(2)
    assert mapper.KMS[1] == [(0, "B"), (0, "C"), (0, "D"), (0, "E")]
