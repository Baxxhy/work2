from replay_stats import *
from decision import good
def relax(k):
 g=read('results/visible/'+k+'.json')['matrix']
 for t in g.values():
  for r in t['rows']:r['bind']=None
 return choose(g)['keep']
for k in keys:
 n=relax(k) if k in d else 'A'
 m[k]['relaxed']=m[k][n]
print('binding sensitivity',sum(relax(k)!=d[k]['keep'] for k in d),sum(v['relaxed']['faith'] for v in m.values()))
diff('relaxed','keep')
for a in ['A','T2','B','C','keep','control','relaxed']:
 t=[z[a] for z in m.values()]
 print('detail',a,'fa',sum(x['cross'] or x['gold'] for x in t),'clean miss',sum(not(x['missing'] or x['broken'] or x['cross'] or x['gold'] or x['detect']) for x in t),'new outside originals',sum(not z['A']['faith'] and not z['T2']['faith'] and z[a]['faith'] for z in m.values()))
for a in ['B','C']:
 print('edit outcomes',a,Counter((edits[k,a],int(m[k][a]['faith'])-int(m[k]['A']['faith'])) for k in keys))
 print('by side',a,Counter((k[0],int(m[k][a]['faith'])-int(m[k]['A']['faith'])) for k in keys))
