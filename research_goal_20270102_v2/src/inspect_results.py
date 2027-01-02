from archive import *
d=Counter()
for p in sorted(Path('results/score1').glob('*.json')):
 t=read(p)['metrics']
 for a,v in t.items():d[a]+=int(v['faith'])
 if len(set(v['faith'] for v in t.values()))>1:
  a='C' if t['C']['faith']!=t['A']['faith'] else 'B'
  print(p.stem,''.join(str(int(t[n]['faith'])) for n in 'ABC'),a,read('results/replies/'+a+p.name)['reply']['reason'][:125])
print(d)
