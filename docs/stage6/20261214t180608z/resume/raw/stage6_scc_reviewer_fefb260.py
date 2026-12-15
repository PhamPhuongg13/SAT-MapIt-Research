from itertools import product
from random import Random
from src.cgra_min_ii_verified import compute_rec_ii, compute_rec_ii_certificate

def reference(nodes, edges):
    best=0
    for root in nodes:
        costs={root:0}
        for length in range(1,len(nodes)+1):
            nxt={}
            for u,v,d in edges:
                if u in costs:
                    new=costs[u]+d
                    nxt[v]=min(nxt.get(v,new),new)
            costs=nxt
            if root in costs:
                if not costs[root]:
                    return None
                best=max(best,(length+costs[root]-1)//costs[root])
    return best

def check(nodes,edges,compare_scalar=False):
    expected=reference(nodes,edges)
    try:
        bound,cycle=compute_rec_ii_certificate(iter(nodes),iter(edges))
    except ValueError as exc:
        assert expected is None and "zero-distance" in str(exc), (nodes,edges,expected,exc)
        return 'invalid_graph'
    assert bound==expected,(nodes,edges,bound,expected)
    if compare_scalar:
        assert compute_rec_ii(nodes,edges,recurrence_method='scc')==bound
    if bound:
        assert len(cycle)>0 and all(e in edges for e in cycle)
        assert all(a[1]==b[0] for a,b in zip(cycle,cycle[1:]+cycle[:1]))
        assert len({e[0] for e in cycle})==len(cycle)
        d=sum(e[2] for e in cycle)
        assert d>0 and len(cycle)>(bound-1)*d and len(cycle)<=bound*d
        return 'with_certificate'
    assert not cycle
    return 'no_recurrence'

from collections import Counter
exhaustive=Counter()
for n in range(4):
    nodes=tuple(range(n))
    pairs=tuple(product(nodes,repeat=2))
    for ds in product((None,0,1,2),repeat=len(pairs)):
        edges=tuple((u,v,d) for (u,v),d in zip(pairs,ds) if d is not None)
        exhaustive[check(nodes,edges)]+=1
print("exhaustive",dict(exhaustive),flush=True)
rng=Random(20261215)
randomized=Counter()
for i in range(10000):
    nodes=tuple(range(rng.randint(1,12)))
    e=[]
    for _ in range(rng.randint(0,75)):
        u,v=rng.choice(nodes),rng.choice(nodes)
        d=rng.choice((0,1,1,2,3,10**80)) if u<v else rng.choice((1,1,2,3,10**80))
        e.append((u,v,d))
    rng.shuffle(e)
    randomized[check(nodes,e,compare_scalar=True)]+=1
print("seeded directed multigraphs",dict(randomized),flush=True)
