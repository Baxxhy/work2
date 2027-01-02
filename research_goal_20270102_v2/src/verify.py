"""Verify model boundaries, code, official scores and replay policy without inference."""
from archive import *
from scope import canon
import sys
from decision import choose
p=read('results/prompt.json')
for n,d in p['sha'].items():assert sha((Path('src')/n).read_bytes())==d,n
keys=read('results/sample.json')
assert set(keys)==set(read('results/freeze1.json')['tasks'])
n=calls=0
for k in keys:
 j=load(k,'A');q=read('results/inputs/'+k+'.json')
 assert set(q)=={'phase','requirement','original','execution','source','analysis'}
 assert dispatch[j['slot']]['requirement']==q['requirement']
 assert q['original']==(j['codes'].get(j['stages']['T0'],'') or '')==read('results/code1/'+k+'.json')['A']
 for a in 'CB':
  if a=='B':q.pop('analysis')
  r=read('results/replies/'+a+k+'.json')
  assert r['input_hash']==sha(canon(q))
  u=r['usage'];assert bool(u)==bool(q['original'])
  if u:
   assert u['model']=='gpt-6-luna' and u['effort']=='medium'
   calls+=1
  code=r['reply']['code'].strip()
  assert (code+'\n' if code else q['original'])==read('results/code1/'+k+'.json')[a]
for v in (1,2,3):
 f=read(f'results/freeze{v}.json')
 for k,d in f['tasks'].items():
  r=read(f'results/score{v}/{k}.json')
  assert r['start']>=f['time'] and set(r['metrics'])==set(d['sha'])
  assert d['sha']==r['sha']=={a:sha(t) for a,t in read(f'results/code{v}/{k}.json').items()}
  for a in r['new']:
   if '--private' in sys.argv:
    files=Path(f"private/{v}/{k}").glob("*/official/*/outputs/*/metrics.json")
    file,={p for p in files for doc in read(p.with_name("frozen.json")) for cert in doc["certificates"].values() if sha(cert["code"])==d["sha"][a]}
    m,=read(file).values()
    assert m==r['metrics'][a],(k,a)
   n+=1
for k,o in read('results/decisions.json').items():assert o==choose(read(f'results/visible/{k}.json')['matrix'])
assert calls==118
print('PASS',calls,'model responses;',n,'new scores; private check', '--private' in sys.argv)
