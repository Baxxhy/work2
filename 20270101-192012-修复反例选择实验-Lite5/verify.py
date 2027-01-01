"""Offline integrity and paired-design checks. Does not execute generated code."""
import csv,json,ast,hashlib,sys
from pathlib import Path
from replay_select import names,read,audit,select,previous
R=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
f=read(R/'frozen.json')
proto=read(R/'protocol.json')
assert len(f)==5 and set(f)==set(proto['slots'])
for k,v in proto['scripts'].items():assert digest(R/'scripts'/k)==v,k
ev=read(R/'online-events.json');sc=read(R/'score-events.json')
for items in [ev,sc]:
 assert {x['case'] for x in items if x['ok']}==set(names)
 assert {x['host'] for x in items}=={'4x3090','local','qmx'}
assert max(x['end'] for x in ev)<min(x['start'] for x in sc)
data=list(csv.DictReader((R/'results.csv').open(encoding='utf-8-sig')))
assert sorted(r['case'] for r in data)==sorted(names)
calls=net=0
for row in data:
 p=R/'cases'/row['case'];s=row['slot']
 for k in 'ABC':
  assert digest(p/(k+'.py'))==f[s][k]
  m=read(p/'baseline.json') if k=='A' else read(p/'score.json')[k]
  assert int(row[k+'_faith'])==m['faith'] and int(row[k+'_detect'])==m['detect']
  assert int(row[k+'_alarm'])==(m['gold'] or m['cross'])
  if k=='A':assert m['sha']==f[s]['A']
  t=ast.parse((p/(k+'.py')).read_text())
  assert any(getattr(x,'name','')=='check_case' for x in t.body)
  fac=next(x for x in t.body if getattr(x,'name','') in ('build_cases','_old_factory'))
  fac.name='build_cases'
  if k=='A':original=ast.dump(fac)
  else:assert ast.dump(fac)==original
 a=audit(p/'matrix.json',False)
 assert a==read(R/'logs/current.json')[row['case']]
 b=read(p/'B3.request.json');c=read(p/'C3.request.json')
 assert b['data'].pop('evidence')==[]
 evidence=c['data'].pop('evidence')
 assert b==c
 assert set(x['id'] for x in evidence)==set(a['after'])
 assert read(p/'N1.request.json')['data']==b['data']
 assert b['data']['draft']==(p/'A.py').read_text()
 assert set(read(p/'N2.request.json')['data'])=={'signature','behavior','requirement'}
 if not evidence:
  assert f[s]['B']==f[s]['C'] and read(p/'C3.json')['reuse']=='B3'
 for k in ['N1','N2','B3','C3']:
  l=read(p/(k+'.json'))['cost']
  if not l:continue
  assert l['model']=='gpt-6-luna' and l['effort']=='medium'
  calls+=1;net+=l['input']-l['cached']+l['output']
print('Verified:',len(f),'slots,',calls,'unique calls,',net,'net tokens')
for k in 'ABC':
 print(k,[sum(int(x[k+'_'+key]) for x in data) for key in ['faith','detect','alarm']])
hist=read(R/'logs/historical.json')
for case,v in hist.items():
 assert v['before']==previous(v['rows']) and v['after']==select(v['rows'])
assert hist['M039']['before']==['x2'] and not hist['M039']['after']
print('PASS')
