"""Integration evidence for the official back-edge preservation issue."""

from dataclasses import dataclass
import importlib
import os
from pathlib import Path
import subprocess
import sys

import pytest
from pysat.solvers import Solver

from src.cgra_verified import encode_C1, encode_C2, encode_C3


OFFICIAL_SHA = "82c30993b087fb1b836f7e5d485bcc6db04b6fe7"


def test_candidate_expected_and_official_protected_cycles():
    II, cs, cd = 4, 0, 2
    expected = set(range(cs + 1, cd))
    official = set(range(cs + 1, II)) | set(range(0, cd))
    assert expected == {1}
    assert official == {0, 1, 2, 3}


@dataclass
class Node:
    id: int
    name: str = "add"
    predicate: int = -1


@dataclass
class Edge:
    source: Node
    destination: Node
    distance: int


class DFG:
    def __init__(self):
        self.nodes = [Node(index) for index in range(4)]
        self.edges = [
            Edge(self.nodes[0], self.nodes[1], 1),
            Edge(self.nodes[2], self.nodes[3], 0),
        ]

    def getNode(self, node_id):
        return self.nodes[node_id]


def load_official_mapper():
    root_value = os.environ.get("SAT_MAPIT_OFFICIAL_DIR")
    if not root_value:
        pytest.skip("set SAT_MAPIT_OFFICIAL_DIR to run the pinned official integration")
    root = Path(root_value).resolve()
    sha = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    assert sha == OFFICIAL_SHA
    mapper_dir = str(root / "mapper")
    sys.path.insert(0, mapper_dir)
    try:
        sys.modules.pop("mapper", None)
        return importlib.import_module("mapper")
    finally:
        sys.path.remove(mapper_dir)


def test_official_false_unsat_and_verified_sat_end_to_end():
    official = load_official_mapper()
    from z3 import Bool, Not, Or, sat, unsat

    dfg = DFG()
    mapper = official.Mapper(2, 1, 5, dfg, "round2_backedge")
    source = Bool("official_source")
    destination = Bool("official_destination")
    other_source = Bool("official_other_source")
    other_destination = Bool("official_other_destination")

    # Valid folded MS points: source t=4 -> (c=0,it=1), destination
    # t=2 -> (c=2,it=0). Edge distance 1 gives true delay 2.
    mapper.addConstraint1({
        0: [source], 1: [destination],
        2: [other_source], 3: [other_destination],
    })
    occupied = {cycle: {pe: [] for pe in range(2)} for cycle in range(4)}
    occupied[0][0].append(source)
    occupied[2][1].append(destination)
    occupied[0][1].append(other_source)
    occupied[1][1].append(other_destination)
    mapper.addConstraint2(occupied)
    assert mapper.s.check() == sat

    empty = {
        cycle: {pe: Not(Or(literals)) for pe, literals in by_pe.items()}
        for cycle, by_pe in occupied.items()
    }
    literals = {
        0: {
            0: {1: {0: source}},
            2: {0: {1: other_source}},
        },
        1: {3: {0: {1: other_destination}}},
        2: {1: {0: {1: destination}}},
    }
    assert mapper.addConstraint3(4, literals, empty)
    assert mapper.s.check() == unsat

    # Same physical assignment in the reproduction's reverse convention.
    var_info = {
        1: ("s", 0, 0, -1),
        2: ("d", 1, 2, 0),
        3: ("q", 1, 0, 0),
        4: ("r", 1, 1, 0),
    }
    L = {"s": [1], "d": [2], "q": [3], "r": [4]}
    edges = [("s", "d", 1), ("q", "r", 0)]
    c1, next_var = encode_C1(L, 5)
    c2 = encode_C2(L, var_info, 4, ["s", "d", "q", "r"])
    c3, _ = encode_C3(L, var_info, edges, {0: {1}, 1: set()}, 4, next_var)
    with Solver(name="glucose3", bootstrap_with=c1 + c2 + c3) as solver:
        assert solver.solve()
