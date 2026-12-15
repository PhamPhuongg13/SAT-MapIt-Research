"""Exhaustive brute-force oracle and invariant tests for Stage 6 S1 domain/bounds."""

from random import Random

from pysat.solvers import Solver

from src.cgra_c3_stage6 import encode_c3_relation
from src.cgra_domain_stage6 import (
    build_sparse_placements,
    certified_lower_bound,
    is_vertex_transitive_torus,
    symmetry_anchor_candidates,
    tight_offset_time_domains,
)
from src.cgra_fixed_ii_verified import decode_mapping, solve_fixed_ii, sufficient_horizon
from src.cgra_min_ii_verified import (
    build_blocking_clause,
    get_selected_literals,
    solve_fixed_ii_with_ra,
    solve_minimum_ii,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_verified import build_L, encode_C1, encode_C2, inverse_fold
from src.fixed_ii_reference import exhaustive_witness, validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, register_allocation


def _torus(rows, cols):
    return {
        r * cols + c: {
            ((r + dr) % rows) * cols + ((c + dc) % cols)
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
            if ((r + dr) % rows) * cols + ((c + dc) % cols) != r * cols + c
        }
        for r in range(rows)
        for c in range(cols)
    }


def _mesh(rows, cols):
    return {
        r * cols + c: {
            (r + dr) * cols + (c + dc)
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
            if 0 <= r + dr < rows and 0 <= c + dc < cols
        }
        for r in range(rows)
        for c in range(cols)
    }


def _solve_stage6_domain(nodes, edges, connections, II, *, use_anchor=True, use_prune=True):
    domains, horizon, cert = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {"sat": False, "mapping": None, "cert": cert, "horizon": 0}

    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    placements = sparse["placements"]
    next_var = sparse["next_var"]
    anchor = None
    if use_anchor:
        var_info, anchor = symmetry_anchor_candidates(
            placements, var_info, nodes, edges, connections,
        )
        placements = build_L(var_info, nodes)
    if use_prune:
        var_info, _ = prune_placements(placements, var_info, edges, connections, II, "combined")
        placements = build_L(var_info, nodes)
    if any(not placements[node] for node in nodes):
        return {"sat": False, "mapping": None, "anchor": anchor, "horizon": horizon}

    clauses, next_var = encode_C1(placements, next_var)
    clauses += encode_C2(placements, var_info, II, nodes)
    c3_clauses, next_var = encode_c3_relation(
        placements, var_info, edges, connections, II, next_var, mode="support",
    )
    clauses += c3_clauses
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        if not solver.solve():
            return {"sat": False, "mapping": None, "anchor": anchor, "horizon": horizon}
        mapping = decode_mapping(solver.get_model(), var_info, II, horizon)
    valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    assert valid, reasons
    return {"sat": True, "mapping": mapping, "anchor": anchor, "horizon": horizon}


def test_vertex_transitive_torus_detection():
    assert is_vertex_transitive_torus({0: set()})
    assert is_vertex_transitive_torus(_torus(1, 2))
    assert is_vertex_transitive_torus(_torus(2, 2))
    assert is_vertex_transitive_torus(_torus(2, 3))
    assert is_vertex_transitive_torus(_torus(4, 4))

    # 3D 2x2x2 hypercube (not a 2D torus, tests general automorphism fallback)
    cube = {v: {v ^ 1, v ^ 2, v ^ 4} for v in range(8)}
    assert is_vertex_transitive_torus(cube)

    # Asymmetric / non-transitive topologies must be rejected
    assert not is_vertex_transitive_torus({})
    assert not is_vertex_transitive_torus({1: {2}, 2: {1}})
    assert not is_vertex_transitive_torus(_mesh(1, 3))
    assert not is_vertex_transitive_torus(_mesh(2, 3))
    broken_torus = _torus(2, 2)
    broken_torus[0].remove(1)
    assert not is_vertex_transitive_torus(broken_torus)
    # 4-regular non-vertex-transitive graph on 7 vertices? No, try asymmetric directed 2-regular
    asym = {0: {1}, 1: {2}, 2: {0}, 3: {4}, 4: {3}}
    assert not is_vertex_transitive_torus(asym)


def test_symmetry_anchor_only_on_symmetric_graphs():
    nodes = (0, 1, 2)
    edges = ((0, 1, 0), (1, 2, 0))
    domains, horizon, cert = tight_offset_time_domains(nodes, edges, 2)
    assert cert is None

    torus = _torus(2, 2)
    sparse = build_sparse_placements(nodes, domains, torus, 2, horizon)
    filtered, anchor = symmetry_anchor_candidates(
        sparse["placements"], sparse["var_info"], nodes, edges, torus,
    )
    assert anchor == 1  # highest degree node in single component
    assert {info[1] for info in filtered.values() if info[0] == anchor} == {0}

    mesh = _mesh(2, 3)
    sparse_m = build_sparse_placements(nodes, domains, mesh, 2, horizon)
    kept_m, anchor_m = symmetry_anchor_candidates(
        sparse_m["placements"], sparse_m["var_info"], nodes, edges, mesh,
    )
    assert anchor_m is None
    assert kept_m is sparse_m["var_info"]


def test_negative_cycle_certificates_and_self_loops():
    # Distance-0 cycle is UNSAT at every II
    domains, horizon, cert = tight_offset_time_domains((0, 1), ((0, 1, 0), (1, 0, 0)), 2)
    assert domains is None and horizon == 0
    assert len(cert) >= 2
    assert sum(step[2] for step in cert) < 0
    for idx, step in enumerate(cert):
        assert step[1] == cert[(idx + 1) % len(cert)][0]

    # Self-loop with distance=2 fails at any II
    domains, _, cert = tight_offset_time_domains((0,), ((0, 0, 2),), 3)
    assert domains is None
    assert sum(step[2] for step in cert) < 0

    # Self-loop with distance=1 is valid
    domains, horizon, cert = tight_offset_time_domains((0,), ((0, 0, 1),), 2)
    assert cert is None
    assert list(domains[0]) == [0]
    assert horizon == 1

    # Tight d=0/d=1 cycle with RecMII=3 fails at II=2, succeeds at II=3
    edges = ((0, 1, 0), (1, 2, 0), (2, 0, 1))
    assert tight_offset_time_domains((0, 1, 2), edges, 2)[0] is None
    domains, horizon, cert = tight_offset_time_domains((0, 1, 2), edges, 3)
    assert cert is None
    assert list(domains[0]) == [0]
    assert list(domains[1]) == [1]
    assert list(domains[2]) == [2]
    assert horizon == 3


def test_build_sparse_placements_consistency():
    nodes = (0, 1, 2)
    edges = ((0, 1, 0), (1, 2, 1))
    torus = _torus(1, 2)
    domains, horizon, cert = tight_offset_time_domains(nodes, edges, 2)
    assert cert is None
    sparse = build_sparse_placements(nodes, domains, torus, 2, horizon)
    var_info = sparse["var_info"]
    slot_index = sparse["slot_index"]
    assert sum(len(v) for v in sparse["placements"].values()) == len(var_info)
    assert sum(len(v) for v in slot_index.values()) == len(var_info)
    for var, (node, pe, cycle, iteration) in var_info.items():
        assert var in slot_index[pe, cycle]
        t_abs = inverse_fold(cycle, iteration, 2, horizon)
        assert t_abs in domains[node]
        assert 0 <= t_abs < horizon
        assert iteration >= 0


def _bruteforce_absolute_oracle(nodes, edges, connections, II, horizon):
    """Independent backtracking brute-force oracle over absolute times [0, horizon)."""
    nodes = list(nodes)
    pes = list(connections)
    mapping = {}
    occupied = set()

    def search(idx):
        if idx == len(nodes):
            return validate_mapping(nodes, edges, connections, II, mapping)[0]
        node = nodes[idx]
        for pe in pes:
            for time in range(horizon):
                slot = (pe, time % II)
                if slot in occupied:
                    continue
                ok = True
                for src, dst, dist in edges:
                    if src == node and dst in mapping:
                        d_pe, d_t = mapping[dst]
                        delay = d_t + dist * II - time
                        if not (1 <= delay <= II) or (pe != d_pe and d_pe not in connections[pe]):
                            ok = False
                            break
                    if dst == node and src in mapping:
                        s_pe, s_t = mapping[src]
                        delay = time + dist * II - s_t
                        if not (1 <= delay <= II) or (s_pe != pe and pe not in connections[s_pe]):
                            ok = False
                            break
                    if src == node and dst == node:
                        if not (1 <= dist * II <= II):
                            ok = False
                            break
                if not ok:
                    continue
                mapping[node] = (pe, time)
                occupied.add(slot)
                if search(idx + 1):
                    return True
                occupied.remove(slot)
                del mapping[node]
        return False

    return search(0)


def test_tiny_exhaustive_oracle_equivalence():
    topologies = [
        ("1x2_torus", _torus(1, 2)),
        ("2x2_torus", _torus(2, 2)),
        ("2x3_torus", _torus(2, 3)),
        ("2x3_mesh", _mesh(2, 3)),
        ("isolated_2pe", {0: set(), 1: set()}),
    ]
    cases = [
        # (nodes, edges, IIs)
        ((0,), (), (1, 2)),
        ((0,), ((0, 0, 1),), (1, 2)),
        ((0,), ((0, 0, 2),), (1, 2)),
        ((0, 1), ((0, 1, 0),), (1, 2, 3)),
        ((0, 1, 2), ((0, 1, 0), (1, 2, 0), (2, 0, 1)), (2, 3)),
        ((0, 1, 2, 3), ((0, 1, 0), (1, 2, 0), (2, 3, 0), (3, 0, 2)), (1, 2)),
        # Disconnected components (must allow independent phase!)
        ((0, 1, 2, 3), ((0, 1, 0), (2, 3, 0)), (2, 3, 4)),
        ((0, 1, 2), ((0, 1, 0),), (1, 2, 3)),
        # Diamond with d=0 and d=1 backedge
        ((0, 1, 2, 3), ((0, 1, 0), (0, 2, 0), (1, 3, 0), (2, 3, 0), (3, 0, 1)), (3, 4)),
        # 5-node multi-component with d=0/1/2
        ((0, 1, 2, 3, 4), ((0, 1, 0), (1, 2, 1), (2, 0, 1), (3, 4, 0)), (2, 3)),
        # 6-node cycle
        ((0, 1, 2, 3, 4, 5), ((0, 1, 0), (1, 2, 0), (2, 3, 1), (3, 4, 0), (4, 5, 0), (5, 0, 1)), (2, 3)),
    ]

    for topo_name, connections in topologies:
        for nodes, edges, iis in cases:
            for ii in iis:
                policy = "legacy" if len(nodes) <= 4 else "offset"
                v1 = solve_fixed_ii(nodes, edges, connections, ii, domain_policy=policy, c3_encoding="support")
                s6 = _solve_stage6_domain(nodes, edges, connections, ii)
                assert s6["sat"] == v1["sat"], (topo_name, nodes, edges, ii)

                # Cross-check tiny instances against independent brute-force absolute-time oracle
                if len(nodes) <= 4:
                    h_suff = sufficient_horizon(nodes, edges, ii)
                    if (len(connections) * h_suff) ** len(nodes) <= 2500:
                        oracle = exhaustive_witness(nodes, edges, connections, ii, h_suff)
                        assert (oracle is not None) == s6["sat"], (topo_name, nodes, edges, ii)
                    elif len(nodes) <= 4 and h_suff <= 16:
                        assert _bruteforce_absolute_oracle(nodes, edges, connections, ii, h_suff) == s6["sat"]


def test_random_dag_and_cyclic_equivalence_against_v1():
    rng = Random(20261215)
    topologies = [_torus(1, 2), _torus(2, 2), _mesh(1, 3), {0: set(), 1: set()}]
    for _ in range(100):
        connections = rng.choice(topologies)
        n = rng.randrange(1, 6)
        nodes = tuple(range(n))
        edges = []
        for u in nodes:
            for v in nodes:
                if u == v:
                    if rng.randrange(10) == 0:
                        edges.append((u, v, 1))
                elif u < v and rng.randrange(3) == 0:
                    edges.append((u, v, rng.randrange(3)))
                elif u > v and rng.randrange(5) == 0:
                    edges.append((u, v, rng.randrange(1, 3)))
        edges = tuple(edges)
        for ii in (1, 2, 3):
            v1 = solve_fixed_ii(nodes, edges, connections, ii, domain_policy="legacy")
            s6 = _solve_stage6_domain(nodes, edges, connections, ii)
            assert s6["sat"] == v1["sat"], (connections, nodes, edges, ii)
            lb, _ = certified_lower_bound(nodes, edges, connections, ii)
            if v1["sat"]:
                assert lb <= ii


def test_certified_lower_bound_soundness_and_tightness():
    # Saturated recurrence: 4-node d=0 chain with d=1 backedge => RecMII = 4
    nodes = (0, 1, 2, 3)
    edges = ((0, 1, 0), (1, 2, 0), (2, 3, 0), (3, 0, 1))
    torus = _torus(2, 2)
    lb, certs = certified_lower_bound(nodes, edges, torus, 6)
    assert lb == 4
    assert any(c["kind"] == "rec_mii" and c["bound"] == 4 for c in certs)

    # Disconnected PEs force component capacity >= 3 even though ResMII=2
    isolated = {0: set(), 1: set()}
    lb_iso, certs_iso = certified_lower_bound((0, 1, 2), ((0, 1, 0), (1, 2, 0)), isolated, 5)
    assert lb_iso == 3
    assert any(c["kind"] == "pe_component_capacity" and c["bound"] == 3 for c in certs_iso)

    # Propagation empty domain: 3 nodes on 1x2 with 2-node star and II=1 -> ResMII=2
    # Test II=1 impossible via ResMII, and check A1 M_abstract minimum_ii >= certified_lower_bound
    for r in (0, 1, 2):
        res = solve_minimum_ii(nodes, edges, torus, r, max_II=6)
        lb_a1, _ = certified_lower_bound(nodes, edges, torus, 6)
        if res["minimum_ii"] is not None:
            assert lb_a1 <= res["minimum_ii"]

    # When max_ii is exceeded by negative cycle, returns max_ii + 1
    lb_unsat, certs_unsat = certified_lower_bound((0, 1), ((0, 1, 0), (1, 0, 0)), torus, 3)
    assert lb_unsat == 4
    assert any(c["kind"] == "difference_negative_cycle" for c in certs_unsat)


def _solve_stage6_a1(nodes, edges, connections, ii, register_count):
    domains, horizon, cert = tight_offset_time_domains(nodes, edges, ii)
    if domains is None:
        return False
    sparse = build_sparse_placements(nodes, domains, connections, ii, horizon)
    var_info, _ = symmetry_anchor_candidates(
        sparse["placements"], sparse["var_info"], nodes, edges, connections,
    )
    placements = build_L(var_info, nodes)
    var_info, _ = prune_placements(placements, var_info, edges, connections, ii, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[node] for node in nodes):
        return False
    clauses, next_var = encode_C1(placements, sparse["next_var"])
    clauses += encode_C2(placements, var_info, ii, nodes)
    c3_clauses, next_var = encode_c3_relation(
        placements, var_info, edges, connections, ii, next_var, mode="support",
    )
    clauses += c3_clauses
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            selected = get_selected_literals(solver.get_model(), var_info, nodes)
            mapping = decode_mapping(selected, var_info, ii, horizon)
            assert validate_mapping(nodes, edges, connections, ii, mapping)[0]
            folded = {var_info[lit][0]: var_info[lit][1:] for lit in selected}
            alloc = register_allocation(folded, edges, ii, register_count, nodes=nodes, connections=connections)
            if alloc["status"] == STATUS_PROVEN_FEASIBLE:
                return True
            solver.add_clause(build_blocking_clause(selected))
    return False


def test_a1_m_abstract_equivalence():
    cases = [
        ((0, 1, 2), ((0, 1, 0), (0, 2, 0), (1, 2, 0)), _torus(1, 2), (2, 3)),
        ((0, 1, 2, 3), ((0, 1, 0), (2, 3, 0)), {0: {1}, 1: {0}}, (2, 3)),
        ((0, 1, 2, 3), ((0, 1, 0), (1, 2, 0), (2, 3, 0), (3, 0, 1)), _mesh(1, 3), (2, 3, 4)),
    ]
    for nodes, edges, connections, iis in cases:
        for ii in iis:
            for regs in (0, 1):
                v1 = solve_fixed_ii_with_ra(nodes, edges, connections, ii, regs, domain_policy="legacy")
                expected = v1["status"] == STATUS_PROVEN_FEASIBLE
                actual = _solve_stage6_a1(nodes, edges, connections, ii, regs)
                assert actual == expected, (nodes, edges, ii, regs)


def test_m02_symmetry_anchor_requires_uniform_pe_availability():
    # Reproducer M02: 2x2 torus with node-specific allowed_pes where node 0 allows {0, 1}
    # and node 1 allows only {3}. Anchoring node 0 to PE 0 destroys the sole valid placement
    # (0@PE1 -> 1@PE3), flipping SAT to UNSAT.
    nodes = (0, 1)
    edges = ((0, 1, 0),)
    torus = _torus(2, 2)
    II = 2
    domains, horizon, cert = tight_offset_time_domains(nodes, edges, II)
    assert cert is None

    for allowed_pes in ({0: [0, 1], 1: [3]}, {0: [0, 1, 2, 3], 1: [3]}):
        sparse = build_sparse_placements(nodes, domains, torus, II, horizon, allowed_pes=allowed_pes)
        kept, anchor = symmetry_anchor_candidates(
            sparse["placements"], sparse["var_info"], nodes, edges, torus,
        )
        assert anchor is None
        assert kept is sparse["var_info"]

        placements = build_L(kept, nodes)
        clauses, next_var = encode_C1(placements, sparse["next_var"])
        clauses += encode_C2(placements, kept, II, nodes)
        c3_clauses, _ = encode_c3_relation(placements, kept, edges, torus, II, next_var, mode="support")
        with Solver(name="g3", bootstrap_with=clauses + c3_clauses) as solver:
            assert solver.solve() is True
            mapping = decode_mapping(solver.get_model(), kept, II, horizon)
        assert validate_mapping(nodes, edges, torus, II, mapping)[0]
        assert mapping[0][0] in set(allowed_pes[0])
        assert mapping[1][0] in set(allowed_pes[1])
