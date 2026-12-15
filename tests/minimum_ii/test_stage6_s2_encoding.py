"""Exhaustive oracle and structural tests for Stage 6 S2 encoding/memory optimizations."""

from itertools import product
from random import Random
import types

from pysat.solvers import Solver
import pytest

from src.cgra_c3_stage6 import encode_c3_relation
from src.cgra_fixed_ii_verified import build_fixed_ii_problem, solve_fixed_ii
from src.cgra_verified import (
    build_L,
    encode_C1,
    encode_C2,
    folded_dependency_delay,
    neighborhood_function,
)
from src.cgra_encoding_stage6 import (
    extract_structural_features,
    indexed_compatible_supports,
    iter_amo_clauses,
    iter_factorized_c3_clauses,
    select_encoder_policy,
    solve_lazy_c3_cegar,
    stream_solve_fixed_ii,
)
from src.fixed_ii_reference import exhaustive_witness, validate_mapping


def _make_domain_problem(nodes, edges, connections, II, horizon):
    var_info = {}
    for node in nodes:
        for pe in connections:
            for time in range(horizon):
                var_info[len(var_info) + 1] = (
                    node, pe, (time - horizon) % II, (horizon - 1 - time) // II,
                )
    return var_info, build_L(var_info, nodes)


def _project_models(clauses, primary_vars):
    """Enumerate all satisfying primary-variable truth assignments."""
    primary_list = sorted(primary_vars)
    solutions = set()
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            model = set(solver.get_model())
            assignment = tuple(v in model for v in primary_list)
            solutions.add(assignment)
            solver.add_clause([-v if v in model else v for v in primary_list])
    return solutions


# =====================================================
# 1. D01 / D02 / D09: iter_amo_clauses
# =====================================================

@pytest.mark.parametrize("n", range(0, 8))
@pytest.mark.parametrize("mode,threshold", [
    ("pairwise", 6),
    ("sequential", 6),
    ("hybrid", 0),
    ("hybrid", 4),
    ("hybrid", 6),
])
def test_amo_exact_projection(n, mode, threshold):
    lits = list(range(1, n + 1))
    gen, next_var = iter_amo_clauses(lits, n + 1, mode=mode, threshold=threshold)
    assert isinstance(gen, types.GeneratorType) or n <= 1
    clauses = list(gen)

    expected_seq = mode == "sequential" or (mode == "hybrid" and n > threshold)
    if n <= 1 or not expected_seq:
        assert next_var == n + 1
    else:
        assert next_var == (n + 1) + (n - 1)

    solutions = _project_models(clauses, lits)
    expected = {
        bits for bits in product((False, True), repeat=n) if sum(bits) <= 1
    }
    assert solutions == expected


def test_amo_validation_errors():
    with pytest.raises(ValueError, match="amo_mode"):
        iter_amo_clauses([1, 2], 3, mode="invalid")
    with pytest.raises(ValueError, match="threshold"):
        iter_amo_clauses([1, 2], 3, threshold=-1)


# =====================================================
# 2. D10: indexed_compatible_supports
# =====================================================

def test_d10_indexed_supports_matches_bruteforce_scan():
    rng = Random(20261215)
    for _ in range(80):
        nodes = tuple(range(rng.randrange(1, 5)))
        II = rng.randrange(1, 5)
        horizon = rng.randrange(1, 7)
        pes = (0, 1, 2)
        # Include occasional PE self-loops in connections to test link==1 precedence
        connections = {
            pe: {other for other in pes if rng.randrange(2)}
            for pe in pes
        }
        edges = tuple(
            (u, v, rng.randrange(0, 4))
            for u in nodes for v in nodes if rng.randrange(3) == 0
        )

        var_info = {}
        placements = {}
        for node in nodes:
            choices = rng.sample(list(product(pes, range(horizon))), rng.randrange(0, len(pes) * horizon + 1))
            lits = []
            for pe, t in choices:
                lit = len(var_info) + 1
                var_info[lit] = (node, pe, (t - horizon) % II, (horizon - 1 - t) // II)
                lits.append(lit)
            placements[node] = lits

        got = indexed_compatible_supports(placements, var_info, edges, connections, II)
        for edge in edges:
            src_node, dst_node, dist = edge
            expected_for_edge = {}
            for src in placements[src_node]:
                pairs = []
                for dst in placements[dst_node]:
                    delay = folded_dependency_delay(src, dst, var_info, dist, II)
                    link = neighborhood_function(src, dst, var_info, connections)
                    if 1 <= delay <= II and link > 0:
                        pairs.append((dst, delay, link))
                expected_for_edge[src] = sorted(pairs)
            assert {s: sorted(v) for s, v in got[edge].items()} == expected_for_edge


# =====================================================
# 3. D14 + D21: iter_factorized_c3_clauses
# =====================================================

@pytest.mark.parametrize("mode", ("support", "forbidden", "adaptive", "bidirectional"))
@pytest.mark.parametrize(
    "nodes,edges,connections,II,horizon",
    [
        ((0, 1), ((0, 1, 0),), {0: {1}, 1: set()}, 2, 4),
        ((0, 1, 2), ((0, 1, 0), (1, 2, 0), (2, 0, 1)), {0: {1}, 1: {0}}, 3, 5),
        ((0, 1, 2), ((0, 1, 0),), {0: {1}, 1: {0}}, 3, 5),
        ((0, 1), ((0, 1, 2), (1, 0, 0)), {0: {1}, 1: {0}}, 2, 5),
        ((0,), ((0, 0, 1),), {0: set()}, 2, 3),
        ((0,), ((0, 0, 0),), {0: set()}, 2, 3),
        ((0,), ((0, 0, 2),), {0: set()}, 2, 3),
    ],
)
def test_d14_d21_exact_projection_vs_reference(mode, nodes, edges, connections, II, horizon):
    var_info, placements = _make_domain_problem(nodes, edges, connections, II, horizon)
    c1, next_var = encode_C1(placements, len(var_info) + 1)
    c2 = encode_C2(placements, var_info, II, nodes)

    ref_c3, _ = encode_c3_relation(
        placements, var_info, edges, connections, II, next_var, mode="support"
    )
    stats = {}
    fac_c3 = list(
        iter_factorized_c3_clauses(
            placements, var_info, edges, connections, II, next_var, mode=mode, stats=stats
        )
    )
    assert stats["occ_vars"] <= len(connections) * II

    primary = list(var_info)
    assert _project_models(c1 + c2 + fac_c3, primary) == _project_models(c1 + c2 + ref_c3, primary)


def test_d14_lazy_occ_only_created_for_referenced_multiwriter_slots():
    # II=3, 2 PEs, 3 nodes, edge 0->1 (d=0), node 2 disconnected (writers on PE 0).
    nodes = (0, 1, 2)
    edges = ((0, 1, 0),)
    connections = {0: {1}, 1: set()}
    II = 3
    horizon = 4
    var_info, placements = _make_domain_problem(nodes, edges, connections, II, horizon)
    stats = {}
    _ = list(
        iter_factorized_c3_clauses(
            placements, var_info, edges, connections, II, len(var_info) + 1,
            mode="adaptive", stats=stats,
        )
    )
    # PE 1 has no outgoing edges so PE 1 slots are never referenced by preservation!
    assert 1 <= stats["occ_vars"] <= II


def test_d14_single_writer_slot_uses_zero_occ_vars():
    # Restrict PE 0 cycle 1 to have only 1 literal total; occ var should not be allocated for it.
    var_info = {
        1: (0, 0, 0, 0),  # node 0 at PE 0, t = -3 (c=0, it=0)
        2: (1, 1, 2, 0),  # node 1 at PE 1, t = -1 (c=2, it=0), delay=2
        3: (2, 0, 1, 0),  # node 2 at PE 0, c=1 (single writer at (0, 1))
    }
    placements = {0: [1], 1: [2], 2: [3]}
    connections = {0: {1}, 1: set()}
    stats = {}
    clauses = list(
        iter_factorized_c3_clauses(
            placements, var_info, ((0, 1, 0),), connections, 3, 4,
            mode="support", stats=stats,
        )
    )
    assert stats["occ_vars"] == 0
    assert stats["next_var"] == 4
    assert [-1, -2, -3] in clauses


# =====================================================
# 4. D17 + I08: solve_lazy_c3_cegar
# =====================================================

TINY_CASES = [
    ((), (), {0: set()}, 1, 0),
    ((0, 1), ((0, 1, 0),), {0: {1}, 1: set()}, 1, 3),
    ((0, 1, 2), ((0, 1, 1),), {0: {1}, 1: set()}, 2, 4),
    ((0, 1), ((0, 1, 0), (1, 0, 1)), {0: {1}, 1: set()}, 1, 4),
    ((0, 1), ((0, 1, 0), (1, 0, 1)), {0: {1}, 1: set()}, 2, 4),
    ((0,), ((0, 0, 1),), {0: set()}, 2, 3),
    ((0,), ((0, 0, 0),), {0: set()}, 2, 3),
    ((0,), ((0, 0, 2),), {0: set()}, 2, 3),
    ((0, 1), ((0, 1, 2),), {0: {1}, 1: {0}}, 2, 5),
    # Preservation-sensitive multi-node wraparound:
    ((0, 1, 2), ((0, 1, 0), (1, 2, 0), (2, 0, 1)), {0: {1}, 1: {0}}, 2, 4),
    ((0, 1, 2), ((0, 1, 0), (1, 2, 0), (2, 0, 1)), {0: {1}, 1: {0}}, 3, 5),
]


@pytest.mark.parametrize("nodes,edges,connections,II,oracle_horizon", TINY_CASES)
def test_cegar_matches_exhaustive_oracle(nodes, edges, connections, II, oracle_horizon):
    expected = exhaustive_witness(nodes, edges, connections, II, oracle_horizon)
    prob = build_fixed_ii_problem(nodes, edges, connections, II, domain_policy="offset")
    sat, mapping, stats = solve_lazy_c3_cegar(
        prob["L"], prob["var_info"], edges, connections, II, horizon=prob["horizon"]
    )
    assert sat == (expected is not None)
    assert stats["iterations"] >= 1
    if sat:
        assert validate_mapping(nodes, edges, connections, II, mapping)[0]


def test_cegar_proves_unsat_caused_solely_by_preservation():
    # Node 0 fixed to (PE 0, c=0, it=0 -> t=-3), Node 1 fixed to (PE 1, c=2, it=0 -> t=-1): delay=2.
    # Node 2 fixed to (PE 0, c=1, it=0 -> t=-2): strictly between 0 and 1 on PE 0!
    # Pairwise C1+C2+C3 is SAT, but preservation makes it UNSAT on iteration 2 after 1 cut!
    var_info = {
        1: (0, 0, 0, 0),
        2: (1, 1, 2, 0),
        3: (2, 0, 1, 0),
    }
    placements = {0: [1], 1: [2], 2: [3]}
    connections = {0: {1}, 1: set()}
    sat, mapping, stats = solve_lazy_c3_cegar(
        placements, var_info, ((0, 1, 0),), connections, 3
    )
    assert sat is False
    assert mapping is None
    assert stats["iterations"] == 2
    assert stats["cuts_added"] == 1


def test_cegar_refines_bad_model_to_valid_solution():
    # Node 0 at (PE 0, c=0, it=0), Node 1 at (PE 1, c=2, it=0): delay=2 on PE 0->1.
    # Node 2 can be at (PE 0, c=1, it=0) [violates preservation!] or (PE 1, c=1, it=0) [valid!].
    var_info = {
        1: (0, 0, 0, 0),
        2: (1, 1, 2, 0),
        3: (2, 0, 1, 0),
        4: (2, 1, 1, 0),
    }
    placements = {0: [1], 1: [2], 2: [3, 4]}
    connections = {0: {1}, 1: set()}
    sat, mapping, stats = solve_lazy_c3_cegar(
        placements, var_info, ((0, 1, 0),), connections, 3
    )
    assert sat is True
    assert validate_mapping((0, 1, 2), ((0, 1, 0),), connections, 3, mapping)[0]
    assert mapping[2][0] == 1


# =====================================================
# 5. K01 + K02 + K03 + K10: stream_solve_fixed_ii & select_encoder_policy
# =====================================================

@pytest.mark.parametrize("nodes,edges,connections,II,oracle_horizon", TINY_CASES)
def test_stream_solve_matches_oracle_all_modes(nodes, edges, connections, II, oracle_horizon):
    expected = exhaustive_witness(nodes, edges, connections, II, oracle_horizon)
    configs = [
        dict(domain_policy="offset", amo_mode="auto", c3_mode="auto", use_lazy="auto"),
        dict(domain_policy="offset", amo_mode="sequential", c3_mode="support", use_lazy=False, use_streaming=True),
        dict(domain_policy="legacy", amo_mode="hybrid", c3_mode="forbidden", use_lazy=False, use_streaming=False),
        dict(domain_policy="adaptive", amo_mode="pairwise", c3_mode="adaptive", use_lazy=True, propagation="combined"),
    ]
    for cfg in configs:
        res = stream_solve_fixed_ii(nodes, edges, connections, II, **cfg)
        assert res["sat"] == (expected is not None), cfg
        if res["sat"]:
            assert validate_mapping(nodes, edges, connections, II, res["mapping"])[0]
        # Verify parity with V1 solve_fixed_ii when nodes non-empty
        if cfg["domain_policy"] == "offset" and cfg["use_lazy"] is False:
            v1_res = solve_fixed_ii(nodes, edges, connections, II, domain_policy="offset")
            assert res["sat"] == v1_res["sat"]


def test_k10_policy_selector():
    # Small problem -> pairwise + adaptive + eager + non-streaming
    small = select_encoder_policy(32, 4, 64, 0)
    assert small == ("pairwise", "adaptive", False, False)

    # Large problem with moderate preservation -> hybrid + adaptive + eager factorized + streaming
    medium = select_encoder_policy(1200, 32, 15_000, 40_000)
    assert medium == ("hybrid", "adaptive", False, True)

    # Huge problem with massive preservation -> hybrid + adaptive + lazy + streaming
    huge = select_encoder_policy(5000, 64, 500_000, 6_000_000)
    assert huge == ("hybrid", "adaptive", True, True)

    # Graph-structure invocation works cleanly too
    var_info, placements = _make_domain_problem((0, 1), ((0, 1, 0),), {0: {1}, 1: set()}, 2, 4)
    policy = select_encoder_policy(placements, var_info, ((0, 1, 0),), {0: {1}, 1: set()}, 2)
    assert len(policy) == 4


def test_m03_extract_structural_features_and_stream_solve_accept_sequence_connections():
    for connections in ({0: [1], 1: [0]}, {0: (1,), 1: (0,)}):
        var_info, placements = _make_domain_problem((0, 1), ((0, 1, 0),), connections, 2, 4)
        feats = extract_structural_features(placements, var_info, ((0, 1, 0),), connections, 2)
        assert feats["total_placements"] == len(var_info)

        res = stream_solve_fixed_ii((0, 1), ((0, 1, 0),), connections, 2)
        assert res["sat"] is True
        assert validate_mapping((0, 1), ((0, 1, 0),), {0: {1}, 1: {0}}, 2, res["mapping"])[0]


def test_p2_1_cegar_interrupted_solve_returns_none_not_false(monkeypatch):
    import src.cgra_encoding_stage6 as enc

    class InterruptedSolver:
        def __init__(self, *args, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def add_clause(self, clause):
            pass
        def solve(self):
            return None

    monkeypatch.setattr(enc, "Solver", InterruptedSolver)
    sat, mapping, stats = solve_lazy_c3_cegar(
        {0: [1]}, {1: (0, 0, 0, 0)}, (), {0: set()}, 1, horizon=1
    )
    assert sat is None
    assert mapping is None
    assert stats["iterations"] == 1
