"""Property-based and metamorphic verification tests (RA-11, all 12 properties)."""

import random

from src import register_allocator_verified as vra
from tests.register_allocation.oracles import ra_bruteforce_oracle, ra_z3_constraint_oracle
from tests.register_allocation.simulator import simulate_allocation


def _sample_valid_cases(count=80, seed=20260311):
    rng = random.Random(seed)
    cases = []
    conns = {0: {1}, 1: {0}}
    for _ in range(count):
        II = rng.randint(1, 5)
        n_pes = rng.choice([1, 2])
        c = {0: set()} if n_pes == 1 else conns
        slots = [(p, cyc) for p in range(n_pes) for cyc in range(II)]
        n_nodes = rng.randint(1, min(len(slots), 6))
        chosen = rng.sample(slots, n_nodes)
        mapping = {i: (pe, cyc, rng.randint(0, 1)) for i, (pe, cyc) in enumerate(chosen)}
        cand_edges = []
        for u in range(n_nodes):
            ps, cs, its = mapping[u]
            for v in range(n_nodes):
                pd, cd, itd = mapping[v]
                if ps != pd and pd not in c[ps]:
                    continue
                d = itd - its + (0 if cd > cs else 1)
                if d < 0:
                    continue
                delta = cd - cs if cd > cs else cd - cs + II
                if ps != pd and any(
                    mapping[z][0] == ps and mapping[z][1] == (cs + k) % II
                    for k in range(1, delta)
                    for z in mapping
                ):
                    continue
                cand_edges.append((u, v, d))
        edges = rng.sample(cand_edges, rng.randint(0, min(len(cand_edges), 5)))
        cases.append((list(range(n_nodes)), edges, c, II, mapping))
    return cases


def test_properties_1_to_12():
    cases = _sample_valid_cases(count=60, seed=20260311)
    for nodes, edges, conns, II, mapping in cases:
        # Property 1: Register capacity monotonicity (feasible(R) => feasible(R+1))
        prev_ok = False
        for r in range(0, 5):
            res = vra.register_allocation(mapping, edges, II, r, nodes=nodes, connections=conns)
            if prev_ok:
                assert res["success"] is True
            if res["success"]:
                prev_ok = True
                # Property 12: Witness validity via independent dynamic simulator
                sim = simulate_allocation(
                    nodes, edges, conns, II, r, mapping,
                    res["assignments"], producer_outregs=res["outregs"],
                )
                assert sim.valid_steady_state is True

        # Property 2: Node renaming invariance
        rename = {n: f"n_{n}" for n in nodes}
        r_orig = vra.register_allocation(mapping, edges, II, 2, nodes=nodes, connections=conns)
        r_ren = vra.register_allocation(
            {rename[n]: v for n, v in mapping.items()},
            [(rename[u], rename[v], d) for u, v, d in edges],
            II, 2, nodes=[rename[n] for n in nodes], connections=conns,
        )
        assert r_orig["success"] == r_ren["success"]

        # Property 3 & 4: Edge ordering and mapping insertion order invariance
        rev_edges = list(reversed(edges))
        rev_map = dict(reversed(list(mapping.items())))
        r_ord = vra.register_allocation(rev_map, rev_edges, II, 2, nodes=nodes, connections=conns)
        assert r_orig["success"] == r_ord["success"]

        # Property 5: Time-shift invariance (+1 cycle modulo II, consistent it)
        shifted_map = {}
        for n, (pe, cyc, it) in mapping.items():
            # Reverse folding: t' = t + 1 => if cyc + 1 == II, new_cyc=0, new_it = it - 1
            if cyc + 1 < II:
                shifted_map[n] = (pe, cyc + 1, it)
            else:
                shifted_map[n] = (pe, 0, it - 1)
        r_shift = vra.register_allocation(shifted_map, edges, II, 2, nodes=nodes, connections=conns)
        assert r_orig["success"] == r_shift["success"]

        # Property 7: Duplicate edge invariance
        if edges:
            dup_edges = edges + [edges[0]]
            r_dup = vra.register_allocation(mapping, dup_edges, II, 2, nodes=nodes, connections=conns)
            assert r_orig["success"] == r_dup["success"]

        # Property 9: Removal monotonicity in abstract model
        if edges:
            sub_edges = edges[:-1]
            r_sub = vra.register_allocation(mapping, sub_edges, II, 2, nodes=nodes, connections=conns)
            if r_orig["success"]:
                assert r_sub["success"] is True

        # Property 10: Repeatability
        r_rep = vra.register_allocation(mapping, edges, II, 2, nodes=nodes, connections=conns)
        assert r_orig["success"] == r_rep["success"]
        if r_orig["success"]:
            assert r_orig["assignments"] == r_rep["assignments"]

    # Property 6: Register permutation invariance (simulated witness remains valid)
    m = {0: (0,0,0), 1: (0,1,0), 2: (0,2,0), 3: (0,3,0)}
    e = [(0,2,0), (1,3,0)]
    res = vra.register_allocation(m, e, 4, 2)
    assert res["success"]
    perm = {0: 1, 1: 0}
    perm_assign = {
        k: ({**v, "register": perm[v["register"]]} if v["type"] == "IR" else v)
        for k, v in res["assignments"].items()
    }
    perm_out = {n: (perm[r] if r != -1 else -1) for n, r in res["outregs"].items()}
    assert simulate_allocation([0,1,2,3], e, {0:set()}, 4, 2, m, perm_assign, producer_outregs=perm_out).valid_steady_state

    # Property 8: PE independence (adding disconnected busy PE1 does not interfere with PE0)
    m_pe1 = {**m, 4: (1,0,0), 5: (1,1,0), 6: (1,2,0), 7: (1,3,0)}
    e_pe1 = e + [(4,6,0), (5,7,0)]
    res_pe1 = vra.register_allocation(m_pe1, e_pe1, 4, 2, connections={0:set(), 1:set()})
    assert res_pe1["success"]
    assert res_pe1["graphs"][0] == res["graphs"][0]

    # Property 11: Oracle agreement on overlap domain
    for nodes, edges, conns, II, mapping in cases[:15]:
        if len(nodes) <= 3:
            z3r = ra_z3_constraint_oracle(nodes, edges, conns, II, 1, mapping)
            bfr = ra_bruteforce_oracle(nodes, edges, conns, II, 1, mapping)
            vr = vra.register_allocation(mapping, edges, II, 1, nodes=nodes, connections=conns)
            assert z3r["feasible"] == bfr["feasible"] == vr["success"]
