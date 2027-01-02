from archive import *
from scope import canon
from collections import defaultdict
import random,ast
f=read('results/freeze1.json')
keys=read('results/sample.json')
old=csvrows('results/audit.csv')
edits={(r['key'],r['arm']):r['edits'] for r in csvrows('results/edits.csv')}
class Drop(ast.NodeTransformer):
 def visit_Assert(self,n):return None
 def visit_Raise(self,n):return None
def norm(c):return ast.dump(Drop().visit(ast.parse(c)))
def testerr(r):return any(v not in ['passed',None,'assertion'] for v in [r['mutant_kind'],r['gold_kind'],*r['controls']])
def loadrun(v):
 d={};hosts=defaultdict(list);lock=read(f'results/freeze{v}.json')
 for k,item in lock['tasks'].items():
  p=Path(f'results/score{v}/{k}.json')
  if not p.exists():continue
  r=read(p);cs=read(f'results/code{v}/{k}.json')
  assert r['sha']==item['sha']=={a:sha(c) for a,c in cs.items()}
  assert r['start']>=lock['time']
  for a,s in r['metrics'].items():
   assert s['faith']==(s['valid'] and not s['cross'])
   if a not in r['new']:
    assert any(score(k,b)[t]==s and (load(k,b)['codes'].get(load(k,b)['stages'][t],'') or '')==cs[a] for b in 'ABC' for t in ['T0','T2'])
  t=r['start']
  for h,dt,status in r['tries']:hosts[h].append((t,t+dt,status));t+=dt
  d[k]=r['metrics']
 print('eval',v,len(d),len(lock['tasks']))
 for h,ev in hosts.items():print(h,len(ev),max(sum(a<=t<b for a,b,_ in ev) for t,_,_ in ev),round(sum(b-a for a,b,_ in ev)),sum(s!='ok' for _,_,s in ev))
 assert len(d)==len(lock['tasks'])
 return d
def diff(a,b):
 d=defaultdict(int);wins=[];loss=[]
 for k in keys:
  v=int(m[k][a]['faith'])-int(m[k][b]['faith']);d[k[1:]]+=v
  if v:wins.append(k) if v>0 else loss.append(k)
 rng=random.Random(20270102);boot=sorted(sum(rng.choices(list(d.values()),k=30))*100/60 for _ in range(10000))
 dist=Counter({0:1})
 for z in d.values():
  c=Counter()
  for t,n in dist.items():c[t+z]+=n;c[t-z]+=n
  dist=c
 print(a,b,len(wins),len(loss),round(sum(d.values())*100/60,2),round(boot[249],2),round(boot[9749],2),round(sum(n for t,n in dist.items() if abs(t)>=abs(sum(d.values())))/2**30,4),wins,loss)
rows=[];hosts=defaultdict(list)
for a in 'BC':
 usage=Counter()
 for k in keys:
  d=read(f'results/replies/{a}{k}.json');u=d['usage'];q=read(f'results/inputs/{k}.json')
  if a=='B':q.pop('analysis')
  assert sha(canon(q))==d['input_hash']
  if u:
   hosts[d['host']].append((d['start'],d['start']+d['elapsed'],u['input']+u['output']-u['cached']))
   for n in ['input','output','cached','reasoning']:usage[n]+=u[n]
   usage['calls']+=1;usage['seconds']+=d['elapsed']
 print(a,usage,usage['input']+usage['output']-usage['cached'])
for h,ev in hosts.items():print('model',h,len(ev),max(sum(a<=t<b for a,b,_ in ev) for t,_,_ in ev),sum(n for _,_,n in ev))
m=loadrun(1)
for k,r in m.items():
 x=next(i for i in old if i['key']==k);c=read(f'results/code1/{k}.json')
 r['T2']=score(k,'A')['T2']
 for a,v in r.items():
  rows.append(dict(key=k,arm=a,repo=x['repo'],persistent=x['none'],edits=edits.get((k,a),''),assert_only=a in 'BC' and edits.get((k,a))=='K' and norm(c[a])==norm(c['A']),**v,fa=v['gold'] or v['cross'],error=testerr(v),goldpass=v['gold_kind']=='passed',gain=int(v['faith'])-int(r['A']['faith'])))
dump('results/results.csv',rows)
for a in ('A','T2','B','C'):
 s=[x for x in rows if x['arm']==a]
 print(a,{n:sum(t[n] for t in s) for n in 'faith detect gold cross fa valid broken missing error goldpass'.split()},'persistent',sum(t['faith'] for t in s if t['persistent']=='1'),sum(t['persistent']=='1' for t in s))
 print('G/M',Counter(t['key'][0] for t in s if t['faith']),'changes',Counter((t['edits'],t['assert_only'],t['gain']) for t in s if t['gain']))
for a,b in [('C','B'),('C','A'),('B','A'),('C','T2')]:diff(a,b)
print('pool',sum(any(s[a]['faith'] for a in 'ABC') for s in m.values()))
p=loadrun(2);r=[]
for k,mm in p.items():
 for a in 'BC':
  if a+'G' not in mm:continue
  v=[m[k]['A'],mm[a+'G'],mm[a+'K'],m[k][a]]
  r.append(dict(key=k,arm=a,error=any(testerr(x) or x['broken'] for x in v),faith=''.join(str(int(t['faith'])) for t in v),detect=''.join(str(int(t['detect'])) for t in v),fa=''.join(str(int(t['gold'] or t['cross'])) for t in v)))
dump('results/factor.csv',r);print('factor',Counter((z['error'],z['faith']) for z in r))
