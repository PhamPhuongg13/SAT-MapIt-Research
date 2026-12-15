import argparse
import hashlib
import json
from pathlib import Path
from itertools import combinations
import subprocess, time
import z3

p=argparse.ArgumentParser()
p.add_argument("original", type=Path)
p.add_argument("--ii", type=int, default=3)
p.add_argument("--timeout-ms", type=int, default=15000)
p.add_argument("--retention", action="store_true")
p.add_argument("--smt2", type=Path)
a=p.parse_args()
rev=subprocess.check_output(("git", "-C", str(a.original), "rev-parse", "HEAD"), text=True).strip()
assert rev=="4c2b09452f6cfccd708449da9a2630a39fd32833"
prefix=a.original/"benchmarks/GSM"
source=[prefix/"gsm1_nodes", prefix/"gsm1_edges"]
content=[s.read_bytes() for s in source]
nodes=tuple(int(s.split()[0]) for s in content[0].decode().splitlines())
edges=tuple(tuple(map(int,s.split())) for s in content[1].decode().splitlines())
assert len(nodes)==14 and len(edges)==20 and all(latency==1 for _,_,_,latency in edges)
ii=a.ii
x={n:z3.Int(f"x_{n}") for n in nodes}
y={n:z3.Int(f"y_{n}") for n in nodes}
t={n:z3.Int(f"t_{n}") for n in nodes}
solver=z3.Solver()
solver.set(timeout=a.timeout_ms)
same=lambda u,v:z3.And(x[u]==x[v],y[u]==y[v])
# A common shift of all operation times and a common 2-D torus translation preserve every constraint.
first=nodes[0]
solver.add(x[first]==0,y[first]==0,t[first]==0)
for n in nodes:
 solver.add(0<=x[n],x[n]<4,0<=y[n],y[n]<4)
for u,v in combinations(nodes,2):
 solver.add(z3.Or(z3.Not(same(u,v)),t[u]%ii!=t[v]%ii))
for u,v,d,_ in edges:
 diff=t[v]+d*ii-t[u]
 solver.add(diff>=1,diff<=ii)
 dx,dy=x[u]-x[v],y[u]-y[v]
 solver.add(z3.Or(same(u,v),
                  z3.And(dx==0,z3.Or(*(dy==k for k in (-3,-1,1,3)))),
                  z3.And(dy==0,z3.Or(*(dx==k for k in (-3,-1,1,3))))))
 if a.retention:
  for w in nodes:
   if w not in (u,v):
    for step in range(1,ii):
     solver.add(z3.Implies(z3.And(z3.Not(same(u,v)),diff>step,same(u,w)),
                          (t[w]-t[u]-step)%ii!=0))
if a.smt2:
 a.smt2.write_text(solver.to_smt2())
start=time.monotonic()
result=solver.check()
print("revision",rev,"inputs",*[hashlib.sha256(x).hexdigest() for x in content],
      "z3",z3.get_version_string(),"II",ii,"retention",a.retention,"result",result,
      "seconds",round(time.monotonic()-start,4),"timeout_ms",a.timeout_ms)
if result==z3.sat:
 model=solver.model()
 mapping={n:(4*model[x[n]].as_long()+model[y[n]].as_long(),model[t[n]].as_long()) for n in nodes}
 print(json.dumps(mapping,sort_keys=True))
elif result==z3.unknown:
 print(solver.reason_unknown())
