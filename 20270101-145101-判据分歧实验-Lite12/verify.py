"""Offline audit. No model, repository execution, or hidden test is needed."""
import ast,csv,hashlib,json,re
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def records(name):
 with (R/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
rows=records('results.csv')
frozen=read(R/'frozen.json')
protocol=read(R/'protocol.json')
events=read(R/'events.json')
assert len(rows)==len(frozen)==12 and set(frozen)==set(protocol['slots'])=={r['slot'] for r in rows}
assert set(r['case'] for r in rows)==set('G036 M042 M079 G026 M009 G024 G086 G072 M076 G001 M034 M039'.split())
assert max(v['end'] for v in events if v['phase']=='online')<=min(v['start'] for v in events if v['phase']=='score')
for n in ['method.py','probe.py','worker.py','schedule.py']:
 assert sha(R/'scripts'/n)==protocol['scripts'][n]
assert len(records('calls.csv'))==72
for r in rows:
 p=R/'cases'/r['case'];metrics=read(p/'scores.json')
 for k in ['A','B','Cold','N']:
  assert sha(p/(k+'.py'))==frozen[r['slot']][k]
  m=metrics[k]
  for a in ['faith','detect','gold','cross','broken','missing']:assert int(r[k+'_'+a])==m[a]
  assert int(r[k+'_alarm'])==(m['gold'] or m['cross'])
  cost=0
  if k!='A':
   for i in (1,2,3):
    c=read(p/f'Cold{i}-cost.json') if k=='Cold' else read(p/f'{k}{i}.json')['cost']
    assert c['model']=='gpt-6-luna' and c['effort']=='medium'
    cost+=c['input']-c['cached']+c['output']
  assert cost==int(r[k+'_extra']) and cost+metrics['A']['net']==int(r[k+'_net'])
 common=read(p/'N1.request.json')['data']
 assert common==read(p/'B1.request.json')['data'] and common['draft']==(p/'A.py').read_text()
 assert set(read(p/'N2.request.json')['data'])=={'requirement','signature','behavior'}
 assert common['requirement']==(p/'requirement.txt').read_text()
 rr=read(p/'matrix.json')
 chosen=[];seen=set()
 for x in rr:
  pairs=[a+'-'+b for a,b in [('V0','V1'),('V0','V2'),('V1','V2')] if x['comparable'] and {x.get(a),x.get(b)}=={'Pass','Reject'}]
  assert pairs==x['pairs'] and x['score']==len(pairs)/x['cost']
  if x.get('label') in ['Allowed','Forbidden']:
   assert x['judgment'].split('|')[1].strip() in common['requirement']
  if x['fixed']:assert x['matched'] and x['wrong'] and x['after']==x['expected']
 for _ in range(3):
  pool=[x for x in rr if x['new'] and x.get('label') in ('Allowed','Forbidden') and set(x['pairs'])-seen]
  if not pool:break
  x=max(pool,key=lambda z:len(set(z['pairs'])-seen)/z['cost'])
  chosen.append(x['id']);seen.update(x['pairs'])
 assert chosen==read(p/'replay.json')['selected'] and len(chosen)==int(r['selected'])
 assert len([x for x in rr if x['id'].startswith('x')])<=6
 assert sum(x['fixed'] for x in rr)==int(r['fixed'])
 assert sum(bool(x['pairs']) and x['new'] for x in rr)==int(r['split'])
 assert sum(x.get('label')=='Allowed' for x in rr)==int(r['allowed'])
 assert sum(x.get('label')=='Forbidden' for x in rr)==int(r['forbidden'])
 def factory(k):
  node=next(f for f in ast.parse((p/(k+'.py')).read_text()).body if getattr(f,'name',None) in ['_old_factory','build_cases'])
  node.name='build_cases';return ast.dump(node)
 assert factory('N')==factory('A')
for k in ['A','B','Cold','N']:
 print(k,{n:sum(int(r[k+'_'+n]) for r in rows) for n in ['faith','detect','alarm','net']})
assert sum(int(r['net']) for r in records('calls.csv'))==sum(int(r['net']) for r in records('servers.csv'))==sum(int(r['N_extra'])+int(r['B_extra']) for r in rows)
for path in R.glob('*.md'):
 for href in re.findall(r'\]\(([^)]+)\)',path.read_text()):
  if not href.startswith('https://'):assert (R/href).is_file(),href
print('PASS: 12 slots / 48 frozen tests / 72 successful formal calls')
