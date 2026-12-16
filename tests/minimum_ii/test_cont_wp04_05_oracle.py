"""Counterexamples for the independent bounded modulo-scheduling oracle."""

import pytest

from src.cgra_bounded_oracle import fixed_ii_witness, minimum_ii_oracle
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE


LINKS = torus_connections(4, 4)
CASES = [
    # A positive-distance self recurrence is legal at II=1.
    ((0,), ((0, 0, 1),), LINKS, 3),
    # Fanout, a recurrence, and a three-PE path exercise occupancy and routing.
    ((0, 1, 2), ((0, 1, 0), (0, 2, 0), (1, 2, 1)), LINKS, 3),
    # MII-CE-003 distinguishes exact two-coloring from max-degree heuristics.
    ((0, 1, 2, 3, 4), ((0, 2, 0), (1, 3, 0), (2, 4, 0)), {0: set()}, 5),
]


def test_oracle_handles_self_recurrences_and_register_limits():
    assert minimum_ii_oracle((0,), ((0, 0, 0),), LINKS, max_ii=3) is None
    for registers in (0, 1, 2, 4):
        assert minimum_ii_oracle((0,), ((0, 0, 1),), LINKS, model="A1",
                                 registers=registers, max_ii=3) == 1
        assert fixed_ii_witness((0,), ((0, 0, 1),), LINKS, 1,
                                model="A1", registers=registers) == {0: (0, 0)}
    ce_nodes, ce_edges, ce_links, _ = CASES[-1]
    mapping = {0: (0, 0), 1: (0, 1), 2: (0, 2), 3: (0, 3), 4: (0, 4)}
    assert fixed_ii_witness(ce_nodes, ce_edges, ce_links, 5,
                            model="A1", registers=2) == mapping
    assert minimum_ii_oracle(ce_nodes, ce_edges, ce_links, model="A1",
                             registers=2, max_ii=5) == 5


@pytest.mark.parametrize("nodes,edges,connections,max_ii", CASES)
@pytest.mark.parametrize("model,registers", [("A0", None), *(('A1', r) for r in (0, 1, 2, 4))])
def test_bounded_oracle_matches_o0_and_o6(nodes, edges, connections, max_ii, model, registers):
    oracle = minimum_ii_oracle(nodes, edges, connections, model=model,
                               registers=registers, max_ii=max_ii)
    results = [
        solve_v3_adaptive_min_ii(nodes, edges, connections, registers, max_ii=max_ii,
                                 policy_override="always_eager"),
        solve_compact_min_ii(nodes, edges, connections, registers, max_ii=max_ii),
    ]
    for result in results:
        assert result["minimum_ii"] == oracle
        assert (result["status"] == STATUS_PROVEN_FEASIBLE) == (oracle is not None)
