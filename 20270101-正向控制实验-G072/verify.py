"""Offline verification for the single-case G072 positive-control experiment."""
import json,hashlib
from pathlib import Path

R=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
case=R/'cases'/'G072'
assert (R/'protocol.json').exists() and (R/'frozen.json').exists()
protocol=read(R/'protocol.json')
frozen=read(R/'frozen.json')
assert len(frozen)==1
slot=next(iter(frozen))
for name,sha in protocol['scripts'].items():
    assert digest(R/'scripts'/name)==sha, name
for key in 'ABC':
    assert digest(case/(key+'.py'))==frozen[slot][key], key
for event_file in ('online-events.json','score-events.json'):
    events=read(R/event_file)
    assert any(x.get('case')=='G072' and x.get('ok') for x in events), event_file

matrix=read(case/'matrix.json')
selected=[r for r in matrix if r.get('selected')]
for r in selected:
    assert r.get('new') and r.get('comparable') and r.get('wrong')
    assert r.get('label') in ('Allowed','Forbidden')
    assert r.get('V0') in ('Pass','Reject')
print('Selected evidence:', [r['id'] for r in selected] or 'NONE')

baseline=read(case/'baseline.json')
scores=read(case/'score.json')
def metrics(x):
    return {
        'faithfulness': bool(x.get('faith')),
        'detection': bool(x.get('detect')),
        'false_alarm': bool(x.get('gold') or x.get('cross')),
    }
print('A:', metrics(baseline))
for method in ('B','C'):
    print(method+':', metrics(scores[method]))
print('NOTE: online evidence used a synthetic runtime mutation; official scoring used the unmodified benchmark harness.')
