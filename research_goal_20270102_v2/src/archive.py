import csv,os,json,ast
from pathlib import Path
from collections import Counter
from scope import DISPATCH,read,sha,csvrows
X=Path(os.environ['X'])
Z=Path(os.environ['Z'])/'repaired/full'
dispatch=read(DISPATCH/'dispatch.json')
def load(k,a):
 return read(X/f'out/{k}.json' if a=='A' else Z/f'journals/{a}{k}/end.json')
def score(k,a):
 lock=read((X if a=='A' else Z)/f'scores/{k}/lock.json')
 return {s if a=='A' else s[1:]:v for s,v in lock['metrics'].items() if a=='A' or s.startswith(a)}
def dump(p,r):
 with open(p,'w') as f:
  w=csv.DictWriter(f,list(r[0]));w.writeheader();w.writerows(r)
if __name__=='__main__':
 m={}; u=[]; gates=[];tr=Counter()
 for slot,row in dispatch.items():
  k=row['name']
  for a in 'ABC':
   j=load(k,a);assert j['slot']==slot
   sc=score(k,a);m[k,a]=sc
   for t in ['T0','T2']:
    h=j['stages'][t];info=j['summaries'].get(h,{})
    u.append(dict(k=k,arm=a,t=t,repo=row['iid'].split('.')[0],entry=info.get('entry'),outcome=info.get('outcome'),flags=info.get('flags'),hash=h,**sc[t],**j['usage'],calls=sum(n for key,n in j['calls'].items() if key.startswith('usage_')),elapsed=j['elapsed']))
   if a=='A':continue
   for step in j['rounds']:
    g=step['decision']['gate'];p,q=g['before'],g['after']
    before=step['previous'];cand=step['candidate']
    val=lambda d: {key:v.get('v') for key,v in d.items()}
    old=next(v['faith'] for s,v in sc.items() if j['stages'].get(s)==before)
    win=sc['U'+str(step['round'])]['faith']
    gates.append(dict(k=k,arm=a,r=step['round'],before=old,after=win,hard=len(p),different=val(p)!=val(q),fixed=len(g['fixed']),regressed=len(g['regressed']),adopt=step['decision']['adopt']))
    if p and not tr['seen']:print('sample',str(p)[:230]);tr['seen']=1
 dump('results/archive.csv',u);dump('results/gates.csv',gates)
 for a in 'ABC':
  for t in ('T0','T2'):
   rows=[r for r in u if r['arm']==a and r['t']==t]
   print(a,t, {z:sum(r[z] for r in rows) for z in 'faith detect valid gold cross missing broken'.split()},Counter(('ok' if r['faith'] else ('invalid' if not r['valid'] else 'miss')) for r in rows),Counter((r['gold_kind'],r['mutant_kind']) for r in rows if not r['faith']).most_common(4))
   keys=[r['k'] for r in rows if not any(r[z] for z in ('missing','broken','detect','gold','cross'))]
   for others in [''.join(x for x in 'ABC' if x!=a),'ABC']:
    print(others,len(keys),*[sum(any(v['faith'] for b in others for s,v in m[k,b].items() if pred(s)) for k in keys) for pred in [lambda s:s=='T0',lambda s:s.startswith(('T','U')),lambda s:True]])
  print('recover/lose',Counter((r['before'],r['after'],r['different'],bool(r['hard'])) for r in gates if r['arm']==a and r['before']!=r['after']))
 print('gates',len(gates),Counter((r['arm'],r['different']) for r in gates))
 ids={(v['iid'],v['sid']) for v in dispatch.values()}
 # Only ID and eligibility metadata. Never load Full requirements, code or scores.
 meta=read(X.parent/'native_full_exact/mapping.json')
 print('full',Counter((v['status'],(v['iid'],v['sid']) in ids) for v in meta))
 mat=csvrows(X.parents[1]/'evidence/百题干预/矩阵.csv')
 print('offline',len(mat),Counter(r['match'] for r in mat))
 for side in 'GM':
  print(side, {col:sum(r['id'].startswith(side) and r['match']=='同' and r[col]=='恢复' for r in mat) for col in ('E','I','J','O','EI','IO')})
 te=read('/root/Baxxhy/work2/benchmarks/testexplora-local/lite517/merged.json')
 print('TestExplora',len(te),len(set(r['repo'] for r in te)),Counter(r.get('score',{}).get('change').__class__.__name__ for r in te),Counter((str(r.get('head_env')),str(r.get('base_env'))) for r in te).most_common(3))
 print('score',str(te[0]['score'])[-240:])
