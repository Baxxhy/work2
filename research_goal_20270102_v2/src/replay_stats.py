from report import *
from decision import choose
d=read('results/decisions.json')
assert set(d)=={k for k in keys if edits[k,'C']!='-'}
print('replay',Counter((v['ok'],v['drop']) for v in d.values()))
for k,v in d.items():
 assert v==choose(read('results/visible/'+k+'.json')['matrix'])
out=[]
for arm in ['keep','control']:
 for k in keys:
  n=d.get(k,{}).get(arm,'A')
  m[k][arm]=m[k][n]
  out.append(dict(key=k,policy=arm,selected=n,sha=f['tasks'][k]['sha'][n],**m[k][n]))
 print(arm,Counter(x['selected'] for x in out if x['policy']==arm),{j:sum(s[arm][j] for s in m.values()) for j in ['faith','detect','gold','cross','valid']},sum(s[arm]['gold'] or s[arm]['cross'] for s in m.values()))
 for b in ['C','A','B']:diff(arm,b)
diff('keep','control')
dump('results/policies.csv',out)
print('AC pool',sum(s['A']['faith'] or s['C']['faith'] for s in m.values()))
print('default',loadrun(3))
for v in [1,2,3]:
 print('new scores',v,sum(len(read(p)['new']) for p in Path('results/score'+str(v)).glob('*.json')))
