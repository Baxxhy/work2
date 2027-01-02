"""Verify public control sums and the decision/official tables without raw trajectories."""
import csv,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent
def load(f):return json.loads(f.read_bytes())
def rows(f):return list(csv.DictReader(f.open()))
for path in [R/'smoke',R/'repaired/smoke',R/'repaired/full']:
    n=200 if path.name=='full' else 10
    batch=load(path/'batch.json')
    audits=load(path/'audit.json')
    frozen=load(path/'frozen.json')
    assert set(frozen)==set(batch['jobs']) and len(frozen)==n
    data=rows(path/'results.csv')
    assert len(data)==4*n
    for g in rows(path/'summary.csv'):
        group=[r for r in data if r['arm']==g['group']]
        assert {r['key'] for r in group}==set(frozen) and len(group)==int(g['n'])==n
        for k in ['faith','detect','gold','cross','broken','missing']:
            assert sum(int(r[k]) for r in group)==int(g[k])
    for row in data:
        arm=row['arm']
        if arm not in ('B','C'):continue
        key=row['key']
        info=audits[arm+key]
        assert info['trace']==row['trace'] and info['contract']==row['contract']
        assert info['stages']['final']==frozen[key][arm+'T2']==row['source']
        for d in info['decisions']:
            if arm=='C' and d['gate']['adopt']:
                assert d['kept']==d['candidate'] and not d['gate']['reasons']
                assert d['gate']['fixed'] or d['gate']['new_coverage']
    if n==200:
        assert batch['code']==load(R/'repaired/freeze.json')
        assert all(s['CT2']==s['CT0'] for s in frozen.values())
        assert len(audits)==400
        assert len(rows(path/'revisions.csv'))==378
    print(path.relative_to(R),'OK')
for name,expected in load(R/'repaired/freeze.json').items():
    f=R.parent/'specduel_lite/oh_contrast_lite200'/name
    if name=='runtime_lock.json':f=R/name
    assert hashlib.sha256(f.read_bytes()).hexdigest()==expected,name
print('Frozen implementation OK')
