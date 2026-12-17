"""Read-only reproduction of WP41/WP43 evidence using the pinned independent validators."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
CAMP = ROOT / 'docs/wp38_consolidation_campaign/20261217t1135z'
sys.path.insert(0, str(ROOT / 'docs/overnight/supervisor'))
sys.path.insert(0, str(ROOT / 'docs/overnight/independent_review/remediation'))
from strict_ra_validator import ProblemSpec, validate_abstract_placement
from stage6_validator import check_allocation


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def input_problem(path):
    d = read(path)
    nodes = [int(n) for n in d['nodes']]
    edges = [tuple(map(int, e)) for e in d['edges']]
    arch = d.get('architecture', {})
    raw = d.get('connections', arch.get('connections'))
    if raw is None:
        rows, cols = arch['rows'], arch['cols']
        links = {r*cols+c: {((r+dr)%rows)*cols+(c+dc)%cols for dr, dc in ((1,0),(-1,0),(0,1),(0,-1))}
                 for r in range(rows) for c in range(cols)}
    else:
        links = {int(k): set(v) for k, v in raw.items()}
        side = math.isqrt(len(links))
        rows, cols = arch.get('rows', side if side**2 == len(links) else 4), arch.get('cols', side if side**2 == len(links) else 4)
    topology = {'rows': rows, 'cols': cols, 'connections': {str(p): sorted(n) for p,n in sorted(links.items())}}
    topology_hash = hashlib.sha256(json.dumps(topology, sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return ProblemSpec(nodes=list(nodes), opcodes={n:'add' for n in nodes}, branch_nodes=[], edges=edges,
                       livein_nodes=set(), liveout_nodes=set(), livein_edges=[], liveout_edges=[],
                       constants_by_dst={}, neighbors=links), topology_hash


def main():
    manifest = (CAMP/'SHA256SUMS').read_text().splitlines()
    for item in manifest:
        h, name = item.split(maxsplit=1)
        assert sha(CAMP/name) == h, name
    totals = {'manifest_entries': len(manifest)}
    for name, dirname, expected in [('wp41','wp41_ablation',104),('wp43','wp43_linux_campaign',300)]:
        d = read(CAMP / ('results_wp41_ablation.json' if name=='wp41' else 'results_wp43_linux.json'))
        trials = d['trials']; assert len(trials)==expected
        seen=set(); raw_records=[]; verified=0
        for row in trials:
            case, variant = row['case'], row['variant']
            key = (case,variant,row.get('rep')); assert key not in seen; seen.add(key)
            trial = CAMP/dirname/'trials'/(f'{case}__{variant}' + (f"__r{row['rep']}" if name=='wp43' else ''))
            if name=='wp43':
                source=CAMP/dirname/'inputs'/f'{case}.json'
            else:
                location = ('docs/official_experimental_campaign/20261216t0443z/inputs' if case in ('high_fanout-24','long_preservation-24','scale_24') else 'docs/wp31_research_campaign/20261217t1025z/wp32_generalization/inputs')
                source=ROOT/location/f'{case}.json'
            raw=read(trial/'trial_record.json'); raw_records.append(raw)
            assert raw['input_sha256']==sha(source), key
            prob, topology_hash=input_problem(source)
            assert raw['canonical_topology_hash']==topology_hash, key
            if name=='wp43':
                for field in ('input_sha256','canonical_topology_hash','witness_sha256','independent_validation','cgroup_isolated','cgroup_worker_membership_verified','cgroup_identity','cgroup_memory_peak_mib'):
                    assert row.get(field)==raw.get(field),(key,field)
            assert row['solved_ok']==(raw.get('independent_validation') is True),key
            if row['solved_ok']:
                path=trial/'witness.json'; assert sha(path)==raw['witness_sha256'],key
                w=read(path); ii, mapping=validate_abstract_placement(prob,w,max_ii=12)
                assert ii==raw['verified_feasible_ii']==row['verified_feasible_ii'],key
                check_allocation(prob,w,mapping,ii,raw['solver_config']['register_count'])
                verified+=1
        totals[name]={'trials':len(trials), 'witnesses_revalidated':verified}
        if name=='wp43':
            assert all(r['cgroup_isolated'] and r['cgroup_worker_membership_verified'] for r in raw_records)
            assert len({r['cgroup_identity'] for r in raw_records}) == expected
            ordered=sorted(raw_records,key=lambda r:r['cgroup_peak_timestamp_utc'])
            peaks=[r['cgroup_memory_peak_mib'] for r in ordered]
            totals[name].update({'unique_isolated_scopes':expected,'peak_decreases':sum(b<a for a,b in zip(peaks,peaks[1:])),
                                 'solver_seed_applied':sum(r.get('solver_seed_applied') is True for r in raw_records)})
        for variant,s in d['summary'].items():
            cohort=[r for r in trials if r['variant']==variant]
            assert s['solved_count']==sum(r['solved_ok'] for r in cohort)
            assert abs(s['par2_mean_s']-statistics.mean(r['par2_s'] for r in cohort))<1e-5
    print(json.dumps(totals,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
