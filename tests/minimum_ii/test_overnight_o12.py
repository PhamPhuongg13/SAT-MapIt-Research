"""Exact propagation and encoder parity for the overnight O1/O2 candidates."""

from itertools import permutations
from random import Random

import pytest

from src.cgra_bitset_ac_o12 import SharedCompatibilityIndex, prune_bitset_placements
from src.cgra_encoding_stage6 import iter_factorized_c3_clauses
from src.cgra_propagation_stage6 import prune_placements


def check_fixpoint(placements, info, edges, links, ii, mode, empty_nodes=()):
    expected, counts = prune_placements(placements, info, edges, links, ii, mode)
    for index in (None, SharedCompatibilityIndex(placements, info, links, ii,
                                                 max_cached_windows=3)):
        actual, stats = prune_bitset_placements(
            placements, info, edges, links, ii, mode=mode, compatibility_index=index,
        )
        assert actual == expected
        assert {rule: stats[rule] for rule in ("arc", "occupancy")} == {
            rule: counts[rule] for rule in ("arc", "occupancy")
        }
        remaining = {node: [lit for lit in ids if lit in actual]
                     for node, ids in placements.items()}
        assert set(empty_nodes) <= {node for node, ids in remaining.items() if not ids}
        assert prune_bitset_placements(remaining, actual, edges, links, ii, mode=mode)[0] == actual
        if index is not None:
            assert index.window.cache_info().currsize <= 3
    return expected


@pytest.mark.parametrize("mode", ["arc", "combined"])
def test_fixpoint_cascade_and_disconnected_survivor(mode):
    placements = {0: [11], 1: [21, 45], 2: [91], 3: [100], 4: []}
    info = {11: (0, 0, 0, 0), 21: (1, 0, 0, 0), 45: (1, 0, 1, 0),
            91: (2, 0, 1, 0), 100: (3, 1, 0, 0)}
    edges = ((1, 2, 0), (0, 1, 0))
    links = {0: set(), 1: set()}
    assert 91 in prune_placements(placements, info, edges, links, 2, "arc_once")[0]
    assert set(check_fixpoint(placements, info, edges, links, 2, mode, (0, 1, 2, 4))) == {100}


@pytest.mark.parametrize("mode", ["arc", "combined"])
@pytest.mark.parametrize("edges,ids", [
    (((0, 1, 0),), {11, 21}),
    (((1, 0, 1),), set()),
    (((0, 0, 1), (0, 1, 0)), {11, 21}),
    (((0, 0, 0), (0, 1, 0)), set()),
    (((0, 1, 0), (0, 1, 0)), {11, 21}),
    (((0, 1, 0), (0, 1, 1)), set()),
])
def test_direction_self_and_parallel_edges(mode, edges, ids):
    placements = {0: [11], 1: [21]}
    info = {11: (0, 0, 0, 0), 21: (1, 1, 1, 0)}
    assert set(check_fixpoint(placements, info, edges, {0: {1}, 1: set()}, 2, mode)) == ids


@pytest.mark.parametrize("dense", [False, True])
def test_seeded_sparse_and_dense_domains(dense):
    rng = Random(20261215)
    links = {0: {1}, 1: {2}, 2: {2}}
    for _ in range(60):
        ii = rng.randrange(1, 5)
        edges = [(u, v, rng.randrange(2)) for u, v in permutations(range(4), 2)
                 if dense or rng.randrange(4) == 0]
        rng.shuffle(edges)
        placements = {node: [] for node in range(4)}
        info = {}
        for node in placements:
            for pe in links:
                for time in range(2 * ii):
                    if dense or rng.randrange(3) == 0:
                        lit = 13 * len(info) + 7
                        placements[node].append(lit)
                        info[lit] = node, pe, time % ii, 1 - time // ii
        for mode in ("arc", "combined"):
            check_fixpoint(placements, info, edges, links, ii, mode)


@pytest.mark.parametrize("mode", ["support", "forbidden", "bidirectional", "adaptive"])
def test_shared_encoder_matches_clause_order_after_pruning(mode):
    info = {7: (0, 0, 0, 0), 13: (0, 2, 0, 0), 19: (1, 0, 1, 0),
            25: (1, 2, 2, 0), 31: (1, 1, 2, 0), 37: (2, 0, 1, 0)}
    placements = {0: [7, 13], 1: [19, 25, 31], 2: [37]}
    links = {0: (2, 1), 1: (), 2: ()}
    edges = ((0, 1, 0), (1, 1, 1), (0, 1, 1))
    index = SharedCompatibilityIndex(placements, info, links, 3)
    placements[0].remove(13)
    placements[1].remove(25)
    del info[13], info[25]
    args = (placements, info, edges, links, 3, 38, mode)
    expected = list(iter_factorized_c3_clauses(*args))
    assert list(iter_factorized_c3_clauses(*args, compatibility_index=index)) == expected
