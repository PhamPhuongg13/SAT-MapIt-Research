"""Exhaustive slot support and absolute-time mapping checks for O8."""

from itertools import product

import pytest

from src.cgra_hall_filter_o8 import filter_hall_placements, solve_hall_min_ii
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.fixed_ii_reference import validate_mapping


def domains(slot_domains, repeats=(0,)):
    placements = {node: [] for node in range(len(slot_domains))}
    info = {}
    for node, slots in enumerate(slot_domains):
        for pe, cycle in slots:
            for iteration in repeats:
                lit = 101 + 13 * len(info)
                placements[node].append(lit)
                info[lit] = node, pe, cycle, iteration
    return placements, info


def test_exhaustive_slot_support():
    slots = [(0, 0), (0, 1), (1, 0), (1, 1)]
    subsets = [tuple(s for i, s in enumerate(slots) if mask & (1 << i)) for mask in range(16)]
    assert filter_hall_placements({}, {}) == {}
    for slot_domains in product(subsets, repeat=3):
        placements, info = domains(slot_domains, (0, 2))
        expected = set()
        for chosen in product(*placements.values()):
            if len({info[lit][1:3] for lit in chosen}) == len(chosen):
                expected.update(chosen)
        filtered = filter_hall_placements(placements, info)
        assert filtered == ({lit: info[lit] for lit in expected} if expected else None)


def test_node_id_none_is_not_an_unmatched_slot():
    placements = {None: [1], "b": [2]}
    info = {1: (None, 0, 0, 0), 2: ("b", 0, 0, 0)}
    assert filter_hall_placements(placements, info) is None


@pytest.mark.parametrize("ii", range(1, 5))
@pytest.mark.parametrize("edges", [[], [(0, 2, 0)], [(2, 0, 1)], [(0, 0, 1)],
                                   [(0, 2, 0), (0, 2, 1)], [(1, 1, 0)]])
def test_tier0_mappings(ii, edges):
    for cycle in range(ii):
        tight = [(0, cycle), (1, cycle)]
        placements, info = domains([tight, tight, [*tight, (1, (cycle + 1) % ii), (2, 0)]
                                    if ii > 1 else [*tight, (2, 0)]], (-1, 0, 1))
        connections = {0: {1}, 1: {2}, 2: set()}
        filtered = filter_hall_placements(placements, info)
        assert 0 < len(filtered) < len(info)
        checked = 0
        for chosen in product(*placements.values()):
            mapping = {node: (pe, cyc - (iteration + 1) * ii)
                       for node, pe, cyc, iteration in (info[lit] for lit in chosen)}
            if validate_mapping(placements, edges, connections, ii, mapping)[0]:
                checked += 1
                assert all(lit in filtered for lit in chosen)
        if not edges:
            assert checked


def bottleneck(case):
    tight = [(0, 0), (1, 0)]
    wide = [*tight, (2, 0), (3, 0)]
    if case == "hall_deficient":
        return (*domains([tight, tight, tight, wide]), [], dict.fromkeys(range(4), set()))
    return (*domains([tight, tight, wide, wide]), [(2, 3, 1)], dict.fromkeys(range(4), set()))


@pytest.mark.parametrize("case", ["hall_deficient", "hall_tight_unsat"])
def test_local_bottlenecks(case):
    placements, info, edges, links = bottleneck(case)
    assert len({record[1:3] for record in info.values()}) >= len(placements)
    assert prune_placements(placements, info, edges, links, 1, "combined")[0] == info
    filtered = filter_hall_placements(placements, info)
    if case == "hall_deficient":
        assert filtered is None
    else:
        assert filtered == {lit: record for lit, record in info.items()
                            if record[0] < 2 or record[1] >= 2}
    for chosen in product(*placements.values()):
        mapping = {node: (pe, cycle - iteration - 1)
                   for node, pe, cycle, iteration in (info[lit] for lit in chosen)}
        assert not validate_mapping(placements, edges, links, 1, mapping)[0]


@pytest.mark.parametrize("registers", [None, 1, 4])
def test_minimum_ii(registers):
    args = (("a", "b", "c"), (("a", "b", 0), ("b", "c", 0)),
            {0: {1}, 1: {0}}, registers)
    baseline = solve_v3_adaptive_min_ii(*args, max_ii=4)
    result = solve_hall_min_ii(*args, max_ii=4)
    assert (result["status"], result["minimum_ii"]) == (baseline["status"], baseline["minimum_ii"])
    # This graph's certified lower bound skips its Hall-deficient II; supported domains remain intact.
    assert result["runtime_feature_trace"]["hall_checks"] > 0
