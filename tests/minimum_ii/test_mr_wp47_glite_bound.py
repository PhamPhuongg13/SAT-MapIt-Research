"""Generated development-only counterexample search for the G-Lite v2 bound."""
import random

from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, fixed_ii_witness, minimum_ii_oracle
from src.cgra_direction_g_selective import certified_fanout_lower_bound_v2, solve_direction_g_lite_v2_min_ii


def test_fanout_v2_does_not_refute_any_fixed_ii_oracle_witness():
    rng = random.Random(20261217)
    count = feasible = rejected = 0
    for _ in range(60):
        n = rng.randint(2, 5)
        nodes = list(range(n))
        p = rng.randint(1, 3)
        links = {u: {v for v in range(p) if u != v and rng.random() < .45} for u in range(p)}
        # Zero-distance DAG, delayed backedges, self recurrences, parallel distances.
        edges = [(u, v, d) for u in nodes for v in nodes for d in (0, 1, 2)
                 if (d > 0 or u < v) and rng.random() < (.18 if d == 0 else .06)]
        if count % 12 == 0:
            edges.extend((0, v, 0) for v in nodes[1:] if (0, v, 0) not in edges)
        for ii in range(1, 5):
            bound = certified_fanout_lower_bound_v2(nodes, edges, links, ii, ii)
            oracle = fixed_ii_witness(nodes, edges, links, ii, model='A0')
            assert oracle != BOUNDED_UNRESOLVED, (nodes, edges, links, ii)
            assert oracle is None or bound == ii, (nodes, edges, links, ii, bound, oracle)
            count += 1
            feasible += oracle is not None
            rejected += bound > ii
    assert count == 240 and feasible > 0 and rejected > 0
    print(f'checked={count} feasible={feasible} bound_rejected={rejected}')


def test_pure_star_v2_matches_oracle_for_directed_topologies_and_r0():
    topologies = ({0:set()}, {0:{1},1:set()}, {0:{1,2},1:set(),2:{0}},
                  {0:{1},1:{2},2:{0}})
    count = 0
    for links in topologies:
        for n in range(2,6):
            nodes=list(range(n)); edges=[(0,v,0) for v in nodes[1:]]
            oracle=minimum_ii_oracle(nodes,edges,links,model='A1',registers=0,max_ii=5)
            assert oracle != BOUNDED_UNRESOLVED
            result=solve_direction_g_lite_v2_min_ii(nodes,edges,links,0,max_ii=5,enable_stab_sb=False)
            assert result.get('minimum_ii')==oracle, (links,n,oracle,result)
            count+=1
    assert count==16
