"""Bounded exhaustive mapping + physical register search for small graphs."""

from itertools import permutations

from src.fixed_ii_reference import validate_mapping
from tests.register_allocation.oracles import ra_bruteforce_oracle


def reference_horizon(nodes, edges, II):
    # Any simple path has at most N-1 edges, each with |t_v-t_u| <= step.
    # The Stage 2 component-translation proof applies to this wider bound too.
    step = max((max(abs(1 - d * II), abs((1 - d) * II))
                for u, v, d in edges if u != v), default=0)
    return 2 * max(0, len(nodes) - 1) * step + II


def fixed_ii_witness(nodes, edges, connections, II, register_count):
    horizon = reference_horizon(nodes, edges, II)
    if len(nodes) > len(connections) * II:
        return None

    placements = [(p, t) for p in connections for t in range(horizon)]
    for choices in permutations(placements, len(nodes)):
        mapping = dict(zip(nodes, choices))
        valid, _ = validate_mapping(nodes, edges, connections, II, mapping)
        if not valid:
            continue
        allocation = ra_bruteforce_oracle(
            nodes, edges, connections, II, register_count, mapping, convention="absolute",
        )
        if allocation["feasible"]:
            return mapping
    return None


def minimum_ii_oracle(nodes, edges, connections, register_count, max_II):
    for II in range(1, max_II + 1):
        if fixed_ii_witness(nodes, edges, connections, II, register_count) is not None:
            return II
    return None
