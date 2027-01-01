"""Offline verification for the single-case G036 positive-control experiment."""
import ast,json,hashlib
from pathlib import Path

R=Path(__file__).resolve().parent
REPO=R.parent
read=lambda p:json.loads(p.read_bytes())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
case=R/'cases'/'G036'
assert (R/'protocol.json').exists() and (R/'frozen.json').exists()
protocol=read(R/'protocol.json')
frozen=read(R/'frozen.json')
assert len(frozen)==1
slot=next(iter(frozen))
for name,sha in protocol['scripts'].items():
    assert digest(R/'scripts'/name)==sha, name
for key in 'ABC':
    assert digest(case/(key+'.py'))==frozen[slot][key], key

# The core selector must remain identical to the frozen Lite5 implementation.
def function_ast(path, name):
    tree=ast.parse(path.read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.dump(node, include_attributes=False)
assert function_ast(R/'scripts'/'method.py','select') == function_ast(
    REPO/'20270101-192012-修复反例选择实验-Lite5'/'scripts'/'method.py','select'
)

preflight_log=case/'positive-control-preflight.log'
assert preflight_log.exists()
assert 'status' in preflight_log.read_text() and 'PASS' in preflight_log.read_text()

for event_file in ('online-events.json','score-events.json'):
    events=read(R/event_file)
    assert any(x.get('case')=='G036' and x.get('ok') for x in events), event_file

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
print('NOTE: online evidence used a synthetic inline-HTML mutation; official scoring used the unmodified benchmark harness.')
