from itertools import product
from random import Random
from src import cgra_min_ii_verified as mm
from src.cgra_fixed_ii_verified import build_fixed_ii_problem, sufficient_horizon, solve_fixed_ii
from src.fixed_ii_reference import validate_mapping
from tests.minimum_ii.oracle import fixed_ii_witness
from tests.register_allocation.simulator import simulate_allocation
from pysat.solvers import Solver

def test_all_policy(paths, choices):
    rng=Random(415)
    count={"feasible":0,"infeasible":0}
    for i in range(60):
        nodes=tuple(range(rng.randrange(1,4)))
        edges=tuple((u,v,rng.randrange(2) if u<v else 1)
                    for u,v in product(nodes,repeat=2) if rng.random()<.25)
        links={0:{1} if i%2 else set(),1:{0} if i%3 else set()}
        if i%7==0:
            links={0:set()}
        ii=1+rng.randrange(3)
        R=i%3
        reference=fixed_ii_witness(nodes,edges,links,ii,R) is not None
        for policy in paths:
            for c3 in choices:
                x=mm.solve_fixed_ii_with_ra(nodes,edges,links,ii,R,domain_policy=policy,c3_encoding=c3)
                assert x["status"]==(mm.STATUS_PROVEN_FEASIBLE if reference else mm.STATUS_PROVEN_INFEASIBLE),(i,policy,c3,x)
                if reference:
                    assert validate_mapping(nodes,edges,links,ii,x["mapping"])==(True,[])
                    y=x["register_allocation"]
                    assert simulate_allocation(nodes,edges,links,ii,R,x["mapping"],y["assignments"],y["outregs"],convention="absolute").valid_steady_state
                count["feasible" if reference else "infeasible"]+=1
    print("tiny calls, independent RA feasibility and simulator",count)

def test_same_ii(paths,choices):
    # Same-PE pairs overlap in bad ordering, while each dependency is direct in good ordering.
    nodes=("a","b","x","y")
    edges=(("a","b",0),("x","y",0))
    links={0:set()}
    ii=4
    bad={"a":(0,0),"b":(0,2),"x":(0,1),"y":(0,3)}
    good={"a":(0,0),"b":(0,1),"x":(0,2),"y":(0,3)}
    for policy,c3 in product(paths,choices):
        problem=build_fixed_ii_problem(nodes,edges,links,ii,domain_policy=policy,c3_encoding=c3)
        # For each component, normalize its root phase exactly the same way as the offset proof.
        # In this topology a forward spanning tree spans lower endpoints -3+4=1, so no extra shift.
        H=problem["horizon"]
        lookup={v:k for k,v in problem["var_info"].items()}
        def encode(m):
            return [lookup[n,pe,(t-H)%ii,(H-1-t)//ii] for n,(pe,t) in m.items()]
        bad_lits,good_lits=encode(bad),encode(good)
        calls=[]
        real_solver=mm.Solver
        class SteeringSolver(Solver):
            def solve(self):
                setup=bad_lits if not calls else good_lits
                if calls:
                    assert not super().solve(assumptions=bad_lits),"first RA failure not blocked"
                calls.append(tuple(setup))
                return super().solve(assumptions=setup)
        mm.Solver=SteeringSolver
        try:
            x=mm.solve_minimum_ii(nodes,edges,links,1,max_II=4,domain_policy=policy,c3_encoding=c3)
        finally:
            mm.Solver=real_solver
        assert x["minimum_ii"]==4 and x["examined_ii"]==[4] and x["mapping"]==good,(policy,c3,x)
        assert x["mappings_tested"]==2 and x["mappings_blocked"]==1,(policy,c3,x)
    print("forced bad→good same-II with exact RA and real incremental SAT",len(paths)*len(choices))

def test_a0_defaults():
    # Restricted historic critical-path horizon loses these four fan-out placements at II=2.
    # Stage 6 A0 uses the Stage 2/4 abstract model, not a claim of author equality.
    nodes=("A","B","C","D","E")
    edges=tuple(("A",v,0) for v in nodes[1:])
    links={0:{1,2},1:{0},2:{0}}
    out=solve_fixed_ii(nodes,edges,links,2)
    assert out["sat"] and out["domain"]=="legacy"
    assert out["horizon"]==sufficient_horizon(nodes,edges,2)
    assert validate_mapping(nodes,edges,links,2,out["mapping"])==(True,[])
    for p,c in product(PATHS,CHOICES):
        ans=solve_fixed_ii(nodes,edges,links,2,domain_policy=p,c3_encoding=c)
        assert ans["sat"] and validate_mapping(nodes,edges,links,2,ans["mapping"])==(True,[])
    print("A0 default legacy selector and 20 forced/adaptive variants recover full-domain fan-out.")

PATHS=("v1","legacy","offset","adaptive")
CHOICES=("v1","forbidden","support","bidirectional","adaptive")
test_all_policy(PATHS,CHOICES)
test_same_ii(PATHS,CHOICES)
test_a0_defaults()
