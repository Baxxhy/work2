"""Offline 2x2 factorial intervention. Only edit top level functions when rest is identical."""
from archive import *
from scope import save
import time
def parts(src):
 tree=ast.parse(src)
 def get(n):return n.name if isinstance(n,ast.FunctionDef) and n.name in ('build_cases','check_case') else 'rest'
 return {tag:[ast.dump(n) for n in tree.body if get(n)==tag] for tag in ('build_cases','check_case','rest')}
def splice(a,b):
 m=ast.parse(a)
 g,=[n for n in ast.parse(b).body if isinstance(n,ast.FunctionDef) and n.name=='build_cases']
 m.body=[g if isinstance(n,ast.FunctionDef) and n.name=='build_cases' else n for n in m.body]
 code=ast.unparse(m)+'\n';compile(code,'test','exec');return code
f={};rows=[]
for k in read('results/sample.json'):
 d=read('results/code1/'+k+'.json');a=d['A'];x=parts(a);codes={}
 for arm in 'BC':
  b=d[arm];y=parts(b);delta=''.join(z for z,t in zip('GKR',x) if x[t]!=y[t])
  rows.append(dict(key=k,arm=arm,edits=delta or '-',case='absent' if not a else 'isolated' if delta=='GK' else 'shared edits' if 'R' in delta else 'single or identical'))
  if delta=='GK':
   codes[arm+'G']=splice(a,b);codes[arm+'K']=splice(b,a)
 if codes:
  save('results/code2/'+k+'.json',codes,True)
  f[k]=dict(sha={n:sha(c) for n,c in codes.items()})
dump('results/edits.csv',rows)
print(Counter((r['arm'],r['edits']) for r in rows),len(f))
save('results/freeze2.json',dict(tasks=f,time=time.time()),True)
