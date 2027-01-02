from archive import *
from scope import save
import time
f={}
for k in read('results/sample.json'):
 orig=read(f'results/inputs/{k}.json')['original']
 codes={'A':orig};notes={}
 for arm in 'BC':
  d=read(f'results/replies/{arm}{k}.json')
  q=d['reply']['code'].strip()
  if d['usage']:assert (d['usage']['model'],d['usage']['effort'])==('gpt-6-luna','medium')
  if q:
   try:
    tree=ast.parse(q);compile(tree,'candidate','exec')
    if not {'build_cases','check_case'}<={getattr(n,'name','') for n in tree.body}:raise ValueError()
    notes[arm]='generated'
   except (SyntaxError,ValueError):notes[arm]='invalid';q=''
  else:notes[arm]='keep'
  codes[arm]=q+'\n' if q else orig
 save('results/code1/'+k+'.json',codes,True)
 f[k]=dict(sha={a:sha(c) for a,c in codes.items()},notes=notes)
save('results/freeze1.json',dict(tasks=f,time=time.time()),True)
print(Counter(t for x in f.values() for t in x['notes'].values()))
