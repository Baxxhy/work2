"""Read the earliest 20 completed locks once. No feedback to generation."""
import json,hashlib,collections
from pathlib import Path
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
raw=(root/'locations.json').read_text()
pack=json.loads(raw)
assert sha(pack['agent'])==sha((root/'scenario.py').read_text())
locks=sorted((root/'out').glob('*/eval/lock.json'),key=lambda p:p.stat().st_mtime_ns)[:20]
print('sample',len(locks),'generated',len(list((root/'out').glob('*/sdk/lock.json'))))
stats=collections.Counter()
rows=[]
for lock in locks:
    folder=lock.parent.parent
    key=folder.name
    job=pack['dispatch'][key]
    ev=read(lock)
    gen=read(folder/'sdk/lock.json')
    assert ev['release']==gen['release']==sha(raw)
    assert sha(gen['code'])==ev['sha']['sdk']==gen['sha256']
    t=folder/'sdk'/gen['trace']
    log=[json.loads(v) for v in (t/'trace.jsonl').read_text().splitlines()]
    assert log[0]['role']=='spec' and log[0]['request']==job['requirement']
    assert log[1]['request']['location']==pack['slots'][key]['hint']
    assert log[1]['request']['requirement']==job['requirement']
    assert all(x['cost']['model']=='gpt-6-luna' and x['cost']['effort']=='medium' for x in log)
    assert max(x['step'] for x in log)<=80
    reviews=[x for x in log if x['role']=='challenge']
    assert all(set(x['request'])=={'requirement','contract','interface'} for x in reviews)
    metrics=ev['metrics']['sdk']
    decision=read(t/'decision.json') if (t/'decision.json').exists() else {}
    drafts=[read(f) for f in sorted(t.glob('draft*.json'))]
    if decision:
        assert drafts[decision['selected']-1]['code']==gen['code']
    probes=[d['feedback'] for d in drafts if 'lawful' in d['feedback']]
    def ok(z):return all(z[k].startswith('rc=0') and any(s in z[k] for s in ['ACCEPT','REJECT']) for k in ['lawful','violation'])
    row=dict(name=job['name'],host=gen['host'],steps=max(x['step'] for x in log),drafts=len(drafts),review=bool(reviews),history=bool(log[1]['request']['examples']),runnable=bool(decision.get('runnable')),attempt=bool(probes),executed=any(map(ok,probes)),**{k:bool(metrics[k]) for k in ['missing','broken','faith','detect','valid','gold','cross']})
    rows.append(row)
    stats.update([row['host'],row['name'][0]])
    stats.update(k for k,v in row.items() if v is True)
print(dict(stats))
if len(rows)==20:
    (root/'first20.json').write_text(json.dumps(rows,indent=2))
    print('range',min(x['steps'] for x in rows),max(x['steps'] for x in rows))
