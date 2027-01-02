from archive import *
from scope import save
from collections import defaultdict
prev=Path('../research_goal_20270102/results')
rows=csvrows(prev/'pools.csv');meta=csvrows(prev/'archive.csv')
tr={(x['k'],x['arm']):x for x in csvrows(prev/'first_trace.csv')}
for x in rows:
 k=x['key'];a=next(j for j in meta if j['k']==k and j['arm']=='A' and j['t']=='T0')
 x['none']=int(not(int(x['any_stage']) or any(t['faith'] for arm in 'BC' for s,t in score(k,arm).items() if s.startswith(('T','U')))))
 x['phenotype']='ok' if int(x['first']) else 'missing' if a['missing']=='True' else 'FA' if 'True' in (a['gold'],a['cross']) else 'miss'
 x['observed']=int(tr[k,'A']['reached'])>0
 x['complexity']=len(next(v['requirement'] for v in dispatch.values() if v['name']==k))
dump('results/audit.csv',rows)
print(Counter((x['phenotype'],x['observed'],x['entry_ABC']) for x in rows if x['none']))
pairs=defaultdict(list)
for x in rows:
 if x['trial']=='0':pairs[x['key'][1:]].append(x)
bins=defaultdict(list)
for n,p in pairs.items():bins[(p[0]['repo'],sum(int(x['first']) for x in p))].append(n)
take=[]
for _ in range(30):
 b=max(bins,key=lambda b:(len(bins[b])*30/70-sum(k in take for k in bins[b]),sha(str(b))))
 take.append(min((k for k in bins[b] if k not in take),key=lambda n:sha('20270102v2'+n)))
keys=[s+k for k in take for s in 'GM']
print(len(keys),len(set(x['repo'] for x in rows if x['key'] in keys)),Counter(x['phenotype'] for x in rows if x['key'] in keys))
save('results/sample.json',keys,True)
