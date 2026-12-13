"""External read-only audit. Run from the ColdWorlds repository root with
    python /path/to/coldworlds_review.py
Requires NumPy and the HOSTS-04 version of src.alias_engine. No network,
production jobs, or held-out observations. No files written.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd()))
from src import alias_engine as ae


def read(path):
    return json.loads(Path(path).read_text())


def roster():
    hosts = set(read('shards/P1-HOSTS-targets.json')['host_ids'])
    used = set()
    for kind in ['known', 'fp', 'panel']:
        group = set(map(int, Path(f'docs/reports/CAL-V/{kind}-targets.txt').read_text().split()))
        used |= group
        print(kind, 'listed', len(group), 'overlap', len(hosts & group),
              'remaining if excluded cumulatively', len(hosts - used))


def budget():
    rows = read('docs/reports/GATE-03/r4-budget.json')['rows']
    for r in rows:
        y = (2 if r['yield'].startswith('low') else 4)*.9*r['vetting_keep']*r['main_share']
        u = (2*y-r['A'])/3521
        need = math.ceil(math.log(.05)/math.log1p(-u))
        assert math.isclose(y,r['Y']) and math.isclose(r['U'],u)
        assert r['hosts_needed']==need and r['C2']==(need>3275) and r['C3']==(need>3521)
    print('Budget rows reproduced',len(rows))
    print('Maximum A at 3521 for Y=1.539', 2*1.539-3521*(1-.05**(1/3521)))


def planted():
    rows = read('docs/reports/HOSTS-04/planted.json')['rows']
    true = [next(a for a in x['aliases'] if abs(a['period']/x['planted_period']-1)<=.01)
            for x in rows]
    print('True aliases',len(true), 'extra absent/present/no data',
          [sum(a[k] for a in true) for k in ('n_absent','n_present','n_no_data')])
    wrong = [a for x in rows for a in x['aliases'] if abs(a['period']/x['planted_period']-1)>.01]
    print('Wrong aliases',len(wrong),'with zero reported miss probability',
          sum(a['p_no_detections']==0 for a in wrong))


def stress(n=1500):
    # Three supplied events fix P=400. The fourth is in the flux but withheld
    # from the event list. Only its local window matters for the true period.
    # p_min=300 skips shorter aliases to isolate the true-period decision.
    # True nominal box SNR uses known white noise, not the estimated local MAD.
    duration, dt, sigma = .4, .0204, 1e-4
    observed = [100.,500.,900.]
    centres = np.array(observed+[1300.])
    for snr in (3.,4.,5.):
        rng = np.random.default_rng(125)
        depth = snr*sigma/math.sqrt(duration/dt)
        absent = rejected = 0
        for i in range(n):
            t = np.arange(96.,1304.,dt) + rng.uniform(0,dt)
            f = 1+rng.normal(0,sigma,len(t))
            for c in centres:
                f[abs(t-c)<=duration/2] -= depth
            candidates = ae.judge(t,f,observed,duration,depth,depth/5,seed=i,p_min=300)
            a = next(a for a in candidates if abs(a['period']-400)<1e-6)
            assert len(a['predicted'])==1
            absent += a['n_absent']
            rejected += int(a['status']=='disfavoured')
        print('Nominal SNR',snr,'trials',n,'fourth missed',absent,
              'true period disfavoured',rejected,'fraction',rejected/n)


if __name__=='__main__':
    print('NumPy',np.__version__,'alias_engine SHA256',
          hashlib.sha256(Path(ae.__file__).read_bytes()).hexdigest())
    roster()
    budget()
    planted()
    print('Feasible P=400, epoch=100.175, max residual=0.175 d, tolerance=0.2 d.')
    print('Enumerated periods', [a['period'] for a in ae.enumerate_aliases([100.,500.35,900.],.4)])
    stress()
