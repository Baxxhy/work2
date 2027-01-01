from diagnose import *
from collections import Counter
from statistics import median
R={int(i):v for i,v in read('scratch/diagnostic.json').items()}
def c(i,a):return R[i][a]['category']
def ok(i,k):return all(c(i,a+k)=='pass' for a in 'GM')
if __name__=='__main__':
 for a in ['Gn','Gl','Mn','Ml']:
  L=[r[a] for r in R.values()]
  print(a,Counter(r['category'] for r in L),Counter((r.get('gold'),r.get('detect'),r.get('cross')) for r in L))
  print('defs',sum(r['definition'] for r in L),'path',sum(r['path'] for r in L),'trunc',sum(any(x['truncated'] for x in r['proof'].values()) for r in L),'noctrl',sum(not r.get('controls') for r in L))
  for cat in ['pass','miss','cross','gold']:
   rs=[r for r in L if r['category']==cat]; ns=[r['proof'].get('gold',{}).get('seen') for r in rs]
   print(cat,len(rs),sum(r['definition'] for r in rs),sum(r['path'] for r in rs),median(r['commands'] for r in rs),median([n for n in ns if n!=None] or [-1]))
 for a,b in [('Gl','Ml'),('Gn','Gl'),('Mn','Ml')]:print(a,b,Counter((c(i,a),c(i,b)) for i in R))
 print('paired',Counter((ok(i,'n'),ok(i,'l')) for i in R))
 for s in 'GM':
  for k in [True,False]:
   z=[i for i in R if R[i][s+'n']['definition']==k]
   print(s,k,len(z),sum(c(i,s+'n')=='pass' for i in z),sum(c(i,s+'l')=='pass' for i in z))
 print(Counter(X[i]['instance_id'].split('__')[0] for i in R if not ok(i,'l')))
