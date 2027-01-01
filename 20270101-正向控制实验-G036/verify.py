"""Offline verification using only archived evidence. No network or model calls."""
import ast, hashlib, itertools, json, subprocess, sys, csv
from pathlib import Path
R=Path(__file__).resolve().parent
H=R.parent/'20270101-192012-修复反例选择实验-Lite5'
S=R/'scripts'
D=R/'cases'/'G036'
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def case(k):return read(D/(k+'.json'))
protocol=read(R/'protocol.json')
slot,=protocol['slots']
assert protocol['model']=='gpt-6-luna' and protocol['effort']=='medium'
assert digest(R/'jobs.json')==protocol['jobs']
job=read(R/'jobs.json')[slot]
assert job['case']=='G036'
for name,sha in protocol['scripts'].items():
    assert digest(S/name)==sha,name
assert digest(S/'positive_control.py')==digest(R/'fixtures'/'positive_control.py')
assert digest(D/'A.py')==digest(H/'cases'/'G036'/'A.py')
assert digest(S/'test_select.py')==digest(H/'scripts'/'test_select.py')
for key in 'ABC':
    assert digest(D/(key+'.py'))==read(R/'frozen.json')[slot][key]
for script in ['check_selector','test_select']:
    assert subprocess.check_output([sys.executable,'-B',S/(script+'.py')])==(R/'logs'/(script+'.log')).read_bytes()
def functions(p):
    return {n.name:n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef)}
func=functions(S/'method.py')
assert {k:ast.dump(v) for k,v in func.items()}=={k:ast.dump(v) for k,v in functions(H/'scripts'/'method.py').items()}
exec(compile(ast.Module([func[k] for k in ['matrix','select','verify','consistency']],[]),'method.py','exec'))
events={}
for phase in ['preflight','online','paired','score']:
    event,=read(R/(phase+'-events.json'))
    assert event['case']=='G036' and event['ok']
    events[phase]=event
assert events['preflight']['end']<=events['online']['start']
assert events['online']['end']<=min(events[k]['start'] for k in ('paired','score'))
assert case('N1.request')['data']==job['common']
audit=case('N2.request')['data']
assert set(audit)=={'requirement','signature','behavior'} and audit['requirement']==job['common']['requirement']
rows=case('matrix')
matrix(rows,case('repeat'))
pool=sorted([r for r in rows if r['comparable']],key=lambda r:(not r['new'],-r['score']))
assert len(pool)==len(audit['behavior'])
for i,r in enumerate(pool):
    key='e'+str(i)
    f=r['facts']
    assert f['helper_calls']==f['o']['helper_calls']
    assert audit['behavior'][key]==dict(inputs=r['initial'][:450],observation=json.dumps(f,ensure_ascii=False)[:1300])
    assert r['judgment']==case('N2')['reply'][key]
    r['label']=verify(audit['requirement'],r,r['judgment'])
consistency(rows)
for r in rows:
    expected={'Allowed':'Pass','Forbidden':'Reject'}.get(r.get('label'))
    assert expected==r['expected'] and r['wrong']==bool(expected and expected!=r.get('V0'))
assert rows==case('matrix')
selected=select(rows)
assert set(selected)=={r['id'] for r in rows if r['selected']}
b,c=case('B3.request'),case('C3.request')
assert not b['data'].pop('evidence')
evidence=c['data'].pop('evidence')
assert b==c and b['data']==job['common']
assert evidence==[dict(id=r['id'],input=r['initial'],facts=r['facts'],V0=r['V0'],label=r['label'],reason=r['judgment'],factory=case('validated')['proposal'][r['id']]) for r in rows if r['selected']]
for k in ['N1','N2','B3','C3']:
    cost=case(k)['cost']
    if cost: assert (cost['model'],cost['effort'])==('gpt-6-luna','medium')
    else: assert k=='C3' and not selected and case(k)['reuse']=='B3'
for k in 'ABC':
    s=case('score')[k]
    assert not s['broken'] and not s['missing'] and len(s['controls'])==3
    print(k,'official',int(s['faith']),int(s['detect']),int(s['gold'] or s['cross']))
    for mode,records in case('paired')[k].items():
        print(k,mode,[(r['id'],r.get('V0')) for r in records])
print('Selected',selected)
for req in D.glob('*.request.json'):
    assert all(token not in req.read_text() for token in ['#123456','xcontrol','inline_without_helper'])
assert selected==[] and digest(D/'B.py')==digest(D/'C.py')
assert [r['id'] for r in pool]==['a0'] and pool[0]['wrong'] and pool[0]['label']=='Forbidden'
assert rows[1]['key']==rows[0]['key']
assert all(r['error'].startswith('TypeError: ThemeConfig.__init__') for r in rows[2:4])
for k,variants in case('paired').items():
    for idx in ['a0','xcontrol']:
        x,y=[next(r for r in variants[mode] if r['id']==idx) for mode in ('original','inline')]
        assert x['V0']==y['V0']=='Pass' and x['key']==y['key']
        assert x['facts']['helper_calls']==1 and y['facts']['helper_calls']==0
        assert x['facts']['html_sha256']==y['facts']['html_sha256']
with (R/'results.csv').open() as f:
    assert list(csv.reader(f))[1:]==[[k,*[str(int(v)) for v in (s['faith'],s['detect'],s['gold'] or s['cross'])]] for k,s in case('score').items()]
print('PASS')
