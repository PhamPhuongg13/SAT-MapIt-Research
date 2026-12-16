import sys,json,time,tracemalloc
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import src.cgra_exact_search_marathon as ex
from src.cgra_domain_stage6 import tight_offset_time_domains as td, build_sparse_placements as bp
from src.cgra_compact_o456 import iter_compact_c3_clauses as ic
nodes=tuple(range(16)); edges=tuple([(i,i+1,0) for i in range(15)]+[(15,0,1)])
links={i:set() for i in range(4)}
for r in range(2):
 for c in range(2):
  i=r*2+c
  for dr,dc in ((0,1),(0,-1),(1,0),(-1,0)):
   j=((r+dr)%2)*2+(c+dc)%2
   if j!=i: links[i].add(j)
stats={'temporal_domain_s':0.0,'placement_build_s':0.0,'clause_generation_s':0.0,'clause_count':0,'solver_add_clause_s':0.0,'solver_add_clause_count':0,'master_solve_s':0.0,'spatial_solve_s':0.0,'ra_s':0.0,'solver_instances':0}
td_orig=ex.tight_offset_time_domains
def td_wrap(*a,**kw):
 t=time.perf_counter(); out=td_orig(*a,**kw); stats['temporal_domain_s']+=time.perf_counter()-t; return out
ex.tight_offset_time_domains=td_wrap
bp_orig=ex.build_sparse_placements
def bp_wrap(*a,**kw):
 t=time.perf_counter(); out=bp_orig(*a,**kw); stats['placement_build_s']+=time.perf_counter()-t; return out
ex.build_sparse_placements=bp_wrap
ic_orig=ex.iter_compact_c3_clauses
def ic_wrap(*a,**kw):
 while True:
  t=time.perf_counter()
  try: c=next(iter_obj)
  except NameError: iter_obj=iter(ic_orig(*a,**kw)); continue
  except StopIteration: return
  stats['clause_generation_s']+=time.perf_counter()-t; stats['clause_count']+=1
  yield c
ex.iter_compact_c3_clauses=ic_wrap
ra_orig=ex.register_allocation
def ra_wrap(*a,**kw):
 t=time.perf_counter(); out=ra_orig(*a,**kw); stats['ra_s']+=time.perf_counter()-t; return out
ex.register_allocation=ra_wrap
SolverOrig=ex.Solver
class Proxy:
 def __init__(self,inner,index): self.inner=inner; self.index=index
 def add_clause(self,*a,**kw):
  t=time.perf_counter(); z=self.inner.add_clause(*a,**kw); stats['solver_add_clause_s']+=time.perf_counter()-t; stats['solver_add_clause_count']+=1; return z
 def solve(self,*a,**kw):
  t=time.perf_counter(); z=self.inner.solve(*a,**kw); stats['master_solve_s' if self.index==1 else 'spatial_solve_s']+=time.perf_counter()-t; return z
 def __enter__(self): self.inner.__enter__(); return self
 def __exit__(self,*a): return self.inner.__exit__(*a)
 def __getattr__(self,k): return getattr(self.inner,k)
def solver(*a,**kw):
 stats['solver_instances']+=1; return Proxy(SolverOrig(*a,**kw),stats['solver_instances'])
ex.Solver=solver
tracemalloc.start(); t=time.perf_counter()
out=ex.solve_exact_temporal_min_ii(nodes,edges,links,register_count=4,min_ii=16,max_ii=16,max_temporal_checks=4,temporal_timeout_seconds=2,ra_timeout_seconds=5)
wall=time.perf_counter()-t; _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
print(json.dumps({'case':'sparse_recurrence-16-local','nodes':len(nodes),'edges':len(edges),'architecture':'2x2 torus','max_ii':16,'status':out['status'],'minimum_ii':out.get('minimum_ii'),'wall_s':wall,'python_peak_mib':peak/1048576,'breakdown':stats},sort_keys=True))
