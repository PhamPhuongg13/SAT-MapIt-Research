from collections import Counter
from itertools import combinations,product
from random import Random
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_min_ii_verified import solve_fixed_ii_with_ra
from tests.minimum_ii.oracle import fixed_ii_witness
from tests.register_allocation.simulator import simulate_allocation

def endpoint(a,b,d,links,ii):
    p,t=a; q,s=b
    return (p==q or q in links[p]) and 1<=s+d*ii-t<=ii

def valid(mapping,edges,links,ii):
    if len({(p,t%ii) for p,t in mapping.values()})!=len(mapping):
        return False
    for u,v,d in edges:
        if not endpoint(mapping[u],mapping[v],d,links,ii):
            return False
        p,t=mapping[u]
        q,s=mapping[v]
        if p!=q:
            for w,(r,z) in mapping.items():
                if w!=u and w!=v and p==r and any((tick-z)%ii==0 for tick in range(t+1,s+d*ii)):
                    return False
    return True

def arc_fixed(domains, edges, links, ii):
    keep={n: set(ps) for n,ps in domains.items()}
    while True:
        snapshot={n:set(ps) for n,ps in keep.items()}
        for u,v,d in edges:
            if u==v:
                keep[u].intersection_update(a for a in snapshot[u] if endpoint(a,a,d,links,ii))
                continue
            keep[u].intersection_update(a for a in snapshot[u] if any(endpoint(a,b,d,links,ii) for b in snapshot[v]))
            keep[v].intersection_update(b for b in snapshot[v] if any(endpoint(a,b,d,links,ii) for a in snapshot[u]))
        if snapshot==keep:
            return keep

rng=Random(927845)
cases=Counter()
for i in range(1800):
    nodes=range(rng.randint(1,4))
    links={p: {q for q in (0,1,2) if rng.random()<.45} for p in (0,1,2)}
    edges=[(rng.choice(nodes),rng.choice(nodes),rng.choice((0,1,2,10**30)))
           for _ in range(rng.randint(0,6))]
    ii=rng.randint(1,5)
    H=rng.randint(0,9)
    placements={}
    info={}
    values={}
    options={}
    for n in nodes:
        placements[n]=[]
        options[n]=rng.sample(list(product(links,range(-8,9))),rng.randint(1,6))
        for p,t in options[n]:
            lit=7+len(info)*3
            info[lit]=(n,p,(t-H)%ii,(H-1-t)//ii)
            values[lit]=(p,t)
            placements[n].append(lit)
    good=[]
    for chosen in product(*placements.values()):
        mapping=dict(zip(nodes,[values[a] for a in chosen],strict=True))
        cases['projections']+=1
        if valid(mapping,edges,links,ii):
            cases['valid_projections']+=1
            good.append(set(chosen))
    direct=arc_fixed(options,edges,links,ii)
    for mode in ('occupancy','arc_once','arc','combined'):
        cases['mode_checks']+=1
        a,counts=prune_placements(placements,info,edges,links,ii,mode)
        assert len(info)-len(a)==counts['occupancy']+counts['arc']
        assert all(x<=a.keys() for x in good)
        if mode=='arc':
            assert {n:{values[k] for k in placements[n] if k in a} for n in nodes}==direct
        if mode in ('occupancy','arc','combined'):
            b,_=prune_placements(dict(reversed(tuple(placements.items()))),info,list(reversed(edges)),links,ii,mode)
            has_empty=lambda kept: any(not (set(ps)&kept.keys()) for ps in placements.values())
            if has_empty(a) or has_empty(b):
                assert has_empty(a) and has_empty(b)
            else:
                assert a.keys()==b.keys()
print(dict(cases))
# Contradictions allow a safe but order-dependent partial deletion record.
info={1:(0,0,0,0),2:(1,0,0,0)}
for order in ({0:[1],1:[2]},{1:[2],0:[1]}):
    kept,_=prune_placements(order,info,(),{0:set()},1,'occupancy')
    print("contradictory singleton order, kept",tuple(kept))
# Check surviving assignments across the A1 entrypoint with exact register choices.
counts=Counter()
for i in range(60):
    nodes=tuple(range(rng.randrange(1,4)))
    ii=1+rng.randrange(3)
    links={0:{1} if i%2 else set(),1:{0} if i%3 else set()}
    if i%7==0:
        links={0:set()}
    edges=tuple((u,v,rng.randrange(2) if u<v else 1)
                for u,v in product(nodes,repeat=2) if rng.random()<.25)
    R=i%3
    reference=fixed_ii_witness(nodes,edges,links,ii,R) is not None
    for policy,c3,mode in product(('legacy','offset'),('v1','bidirectional','adaptive'),
                                  ('occupancy','arc_once','arc','combined')):
        x=solve_fixed_ii_with_ra(nodes,edges,links,ii,R,domain_policy=policy,c3_encoding=c3,propagation=mode)
        assert x["status"]==("PROVEN_FEASIBLE" if reference else "PROVEN_INFEASIBLE")
        if reference:
            y=x["register_allocation"]
            assert simulate_allocation(nodes,edges,links,ii,R,x["mapping"],y["assignments"],y["outregs"],convention="absolute").valid_steady_state
        counts['feasible' if reference else 'infeasible']+=1
print("A1 integration",dict(counts))
