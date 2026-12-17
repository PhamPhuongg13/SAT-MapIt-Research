"""WP16 soundness regressions for symmetry pruning and minimum-II claims."""

from itertools import permutations
import json

from src.cgra_a1_official_runner import _minimum_ii_claims, _validator_accepts
from src.cgra_symmetry_breaking import (
    compute_stabilizer_neighbor_orbits,
    detect_structural_twin_groups,
)


def _brute_stabilizer_orbits(connections, anchor, candidates):
    pes = tuple(connections)
    automorphisms = []
    for image in permutations(pes):
        mapping = dict(zip(pes, image))
        if mapping[anchor] != anchor:
            continue
        if all({mapping[q] for q in connections[p]} == connections[mapping[p]] for p in pes):
            automorphisms.append(mapping)
    groups = []
    remaining = set(candidates)
    while remaining:
        first = min(remaining)
        orbit = {mapping[first] for mapping in automorphisms} & set(candidates)
        groups.append(min(orbit))
        remaining -= orbit
    return sorted(groups)


def test_stabilizer_matches_exhaustive_directed_graph_automorphisms():
    # Exhaust all 512 directed graphs on three PEs, including directed loops.
    pes = (0, 1, 2)
    arcs = [(u, v) for u in pes for v in pes]
    for mask in range(1 << len(arcs)):
        connections = {u: set() for u in pes}
        for bit, (u, v) in enumerate(arcs):
            if mask & (1 << bit):
                connections[u].add(v)
        expected = _brute_stabilizer_orbits(connections, 0, {1, 2})
        actual = compute_stabilizer_neighbor_orbits(connections, 0, {1, 2})
        assert actual == expected, (connections, expected, actual)


def test_stabilizer_budget_exhaustion_fails_open():
    graph = {0: {1, 2}, 1: {0, 2}, 2: {0, 1}}
    assert compute_stabilizer_neighbor_orbits(
        graph, 0, {1, 2}, max_visits=0,
    ) == [1, 2]


def test_structural_twins_preserve_directed_distance_multisets_and_self_edges():
    nodes = ["a", "b", "x"]
    edges = [
        ("a", "a", 2), ("b", "b", 2),
        ("x", "a", 1), ("x", "b", 1),
        ("a", "x", 3), ("b", "x", 3),
        ("a", "x", 3), ("b", "x", 3),
    ]
    assert ("a", "b") in detect_structural_twin_groups(nodes, edges)
    assert ("a", "b") not in detect_structural_twin_groups(
        nodes, [*edges, ("a", "a", 4)],
    )


def test_runner_keeps_solver_feasibility_and_independent_minimum_separate():
    result = {"minimum_ii": 5, "certified_lb": 100}
    assert _minimum_ii_claims(result, True) == {
        "minimum_ii": 5,
        "solver_reported_minimum_ii": 5,
        "verified_feasible_ii": 5,
        "independently_certified_minimum_ii": None,
        "independent_minimum_ii_proof": None,
    }
    assert _minimum_ii_claims(result, False)["verified_feasible_ii"] is None
    assert _minimum_ii_claims({"minimum_ii": 1, "certified_lb": -999}, True)[
        "independently_certified_minimum_ii"
    ] == 1


def test_runner_requires_validator_ii_to_match_solver_ii():
    status = "VALID_M_ABSTRACT_RA_WITNESS"
    assert _validator_accepts(json.dumps({"status": status, "ii": 5}), 0, "A1", 5)
    assert not _validator_accepts(json.dumps({"status": status, "ii": 4}), 0, "A1", 5)
    assert not _validator_accepts(json.dumps({"status": status, "ii": 5}), 1, "A1", 5)
