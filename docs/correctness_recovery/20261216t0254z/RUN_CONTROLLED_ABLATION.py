import csv, json, subprocess, sys, hashlib, importlib.util, random
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from src.cgra_challenge_v3 import generate_suite
root=Path.cwd(); py='/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python'; cap=12
helper=Path('docs/overnight_optimization/20261215t165621z/tables/run_o456_bench.py')
spec=importlib.util.spec_from_file_location('prior_o456_fixture_loader',helper); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
bm=Path('/private/tmp/stage6-sat-mapit-original/benchmarks/SHA2')
def enc(c, case_id, split):
 return {'case_id':case_id,'split':split,'nodes':list(c[0]),'edges':[list(e) for e in c[1]],'connections':{str(k):sorted(v) for k,v in c[2].items()},'max_ii':30,'register_count':4}
selected=[]
for cid in ('long_preservation-24','high_fanout-24','sparse_recurrence-24'):
 c=next(x for x in generate_suite()['cases'] if x['case_id']==cid and x['split']=='dev')
 def mesh(r,c,top):
  out={i:set() for i in range(r*c)}
  for y in range(r):
   for x in range(c):
    i=y*c+x
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
     yy,xx=y+dy,x+dx
     if top=='torus': yy%=r;xx%=c
     if 0<=yy<r and 0<=xx<c and yy*c+xx!=i:out[i].add(yy*c+xx)
  return out
 selected.append({'case_id':cid,'split':'dev','nodes':c['nodes'],'edges':c['edges'],'connections':{str(k):sorted(v) for k,v in mesh(c['architecture']['rows'],c['architecture']['cols'],c['architecture']['topology']).items()},'max_ii':30,'register_count':4})
for cid in ('sha11','long_pres_16','high_fanout','scale_24'):
 if cid=='high_fanout':
  n=12; inp=(tuple(map(str,range(n))),tuple(("0",str(i),0) for i in range(1,n)),mod.torus_connections(4,4))
  split='local_synthetic'
 else:
  inp=mod.load(cid,bm if cid=='sha11' else None); split='local_original' if cid=='sha11' else 'local_synthetic'
 selected.append(enc(inp,cid,split))
out=Path('/private/tmp/wp23_runs2');out.mkdir(exist_ok=True); rows=[]
for c in selected:
 payload=out/(c['case_id']+'.json');payload.write_text(json.dumps(c))
 for v in ('O0','O6','O6-Prog','O9','temporal+O6','adaptive'):
  try:
   cp=subprocess.run([py,'/private/tmp/wp23_worker.py',str(payload),v],text=True,capture_output=True,timeout=cap,cwd=root)
   if cp.returncode==0: row=json.loads(cp.stdout.strip().splitlines()[-1]);row.update(wall_limit_s=cap,runner_exit=cp.returncode)
   else: row={'case':c['case_id'],'variant':v,'status':'WORKER_ERROR','stderr':cp.stderr[-1000:],'wall_limit_s':cap,'runner_exit':cp.returncode}
  except subprocess.TimeoutExpired: row={'case':c['case_id'],'variant':v,'status':'WALL_TIMEOUT','minimum_ii':None,'wall_limit_s':cap,'runner_exit':'timeout'}
  rows.append(row);print(json.dumps(row,sort_keys=True),flush=True)
with (out/'ablation.jsonl').open('w') as f:
 for r in rows:f.write(json.dumps(r,sort_keys=True)+'\n')
with (out/'ablation.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['case','variant','status','minimum_ii','elapsed_s','wall_limit_s','runner_exit']);w.writeheader()
 for r in rows:w.writerow({k:r.get(k) for k in w.fieldnames})
