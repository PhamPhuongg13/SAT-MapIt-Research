"""Stage 6 projection and propagation regressions on small exact instances."""

from itertools import product
from random import Random

from src.cgra_fixed_ii_verified import solve_fixed_ii
from src.cgra_min_ii_verified import solve_minimum_ii
from src.cgra_propagation_stage6 import prune_placements
from src.fixed_ii_reference import validate_mapping


def test_singleton_c2_cascade():
    info = {1: (0, 0, 0, 0), 2: (1, 0, 0, 0), 3: (1, 1, 0, 0),
            4: (2, 1, 0, 0), 5: (2, 2, 0, 0)}
    for placements in ({0: [1], 1: [2, 3], 2: [4, 5]}, {2: [4, 5], 1: [2, 3], 0: [1]}):
        kept, counts = prune_placements(placements, info, (), {0: set(), 1: set(), 2: set()}, 1, "occupancy")
        assert set(kept) == {1, 3, 5}
        assert counts["occupancy"] == 2


def test_arc_fixpoint_loses_support_beyond_first_pass():
    # Relative unfolded times are -2 and -1; B at the earlier time initially
    # supports C. A -> B deletes that placement after B -> C was processed.
    placements = {0: [1], 1: [2, 3], 2: [4]}
    info = {1: (0, 0, 0, 0), 2: (1, 0, 0, 0), 3: (1, 0, 1, 0), 4: (2, 0, 1, 0)}
    edges = ((1, 2, 0), (0, 1, 0))
    once, _ = prune_placements(placements, info, edges, {0: set()}, 2, "arc_once")
    fixed, _ = prune_placements(placements, info, edges, {0: set()}, 2, "arc")
    assert 4 in once
    assert not fixed


def test_sparse_domains_keep_every_valid_projection():
    rng = Random(20261215)
    for _ in range(200):
        nodes = tuple(range(rng.randrange(1, 4)))
        II = rng.randrange(1, 4)
        links = {pe: {other_pe for other_pe in (0, 1) if pe != other_pe and rng.randrange(2)}
                 for pe in (0, 1)}
        edges = tuple((src, dst, rng.randrange(3)) for src in nodes for dst in nodes if rng.randrange(3) == 0)
        placements = {}
        info = {}
        horizon = 3
        options = {}
        for node in nodes:
            options[node] = rng.sample(list(product(links, range(horizon))), rng.randrange(1, 5))
            literals = []
            for pe, time in options[node]:
                literal = len(info) + 1
                literals.append(literal)
                info[literal] = (node, pe, (time - horizon) % II, (horizon - 1 - time) // II)
            placements[node] = literals
        valid = []
        for indexes in product(*(range(len(options[node])) for node in nodes)):
            mapping = {node: options[node][index] for node, index in zip(nodes, indexes)}
            if validate_mapping(nodes, edges, links, II, mapping)[0]:
                valid.append({placements[node][index] for node, index in zip(nodes, indexes)})
        for mode in ("occupancy", "arc_once", "arc", "combined"):
            kept, _ = prune_placements(placements, info, edges, links, II, mode)
            assert all(assignment <= kept.keys() for assignment in valid)


def test_arc_does_not_certify_global_occupancy():
    # Every value has a pairwise timing/connectivity support, but three nodes
    # cannot share the two modulo resource slots.
    nodes = (0, 1, 2)
    links = {0: set()}
    result = solve_fixed_ii(nodes, (), links, 2, propagation="arc")
    assert result["pruning_counts"]["arc"] == 0
    assert not result["sat"]


def test_a0_a1_integration_for_combined_propagation():
    nodes = (0, 1, 2)
    edges = ((0, 1, 0), (1, 2, 0), (2, 0, 1))
    links = {0: {1}, 1: set()}
    for c3 in ("v1", "support", "adaptive"):
        for II in (2, 3):
            expected = solve_fixed_ii(nodes, edges, links, II, domain_policy="offset", c3_encoding=c3)
            actual = solve_fixed_ii(
                nodes, edges, links, II, domain_policy="offset", c3_encoding=c3,
                propagation="combined",
            )
            assert actual["sat"] == expected["sat"]
        expected = solve_minimum_ii(nodes, edges, links, 2, max_II=4)
        actual = solve_minimum_ii(
            nodes, edges, links, 2, max_II=4, domain_policy="offset", c3_encoding=c3,
            propagation="combined",
        )
        assert actual["minimum_ii"] == expected["minimum_ii"] == 3
        assert actual["per_ii_results"][3]["pruning_counts"]["support_checks"] > 0
