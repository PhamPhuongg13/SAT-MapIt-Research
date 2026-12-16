import json, sys
from time import perf_counter
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii
from src.cgra_portfolio_marathon import solve_portfolio_min_ii
case=json.loads(Path(sys.argv[1]).read_text()); variant=sys.argv[2]
nodes=tuple(case['nodes']); edges=tuple(tuple(e) for e in case['edges']); conns={int(k):set(v) for k,v in case['connections'].items()}; rc=4; hi=case.get('max_ii',16)
start=perf_counter(); common=dict(min_ii=1,max_ii=hi,ra_timeout_seconds=5.0)
if variant=='O0': result=v3.solve_v3_adaptive_min_ii(nodes,edges,conns,rc,policy_override='always_eager',**common)
elif variant=='O6': result=solve_compact_min_ii(nodes,edges,conns,rc,variant='O6',**common)
elif variant=='O6-Prog': result=solve_o6_progressive_min_ii(nodes,edges,conns,rc,**common)
elif variant=='O9': result=solve_progressive_min_ii(nodes,edges,conns,rc,promotion='threshold',**common)
elif variant=='temporal+O6': result=solve_exact_temporal_min_ii(nodes,edges,conns,rc,max_ii=hi,max_temporal_checks=4,temporal_timeout_seconds=2.0,ra_timeout_seconds=5.0)
elif variant=='adaptive': result=solve_portfolio_min_ii(nodes,edges,conns,rc,max_ii=hi,max_temporal_checks=4,temporal_timeout_seconds=2.0,ra_timeout_seconds=5.0,fallback='adaptive')
else: raise ValueError(variant)
print(json.dumps({'case':case['case_id'],'variant':variant,'elapsed_s':round(perf_counter()-start,6),'status':result.get('status'),'minimum_ii':result.get('minimum_ii'),'trace':result.get('portfolio_trace') or result.get('runtime_feature_trace') or {},'metrics':{k:result.get(k) for k in ('mappings_tested','mappings_blocked','sat_time_seconds','ra_time_seconds','temporal_checks','reason')}}))
