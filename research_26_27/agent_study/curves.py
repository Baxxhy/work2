import csv,collections
rows=list(csv.DictReader(open('checked_prefixes.csv',encoding='utf-8-sig')))
out=[]
for arm in sorted({x['arm'] for x in rows}):
 for side in 'GM':
  s=[x for x in rows if x['arm']==arm and x['side']==side and x['usable']=='1']
  def active(x,k):return bool(x['mutant']) and int(x['mutant'])<k and not (x['first_false'] and int(x['first_false'])<k)
  assert all(active(x,10**12)==(x['status']=='faith') for x in s)
  for k in list(range(1,33))+[10**12]:
   wins=sum(active(x,k) and x['status']!='faith' for x in s)
   losses=sum(not active(x,k) and x['status']=='faith' for x in s)
   out.append(dict(arm=arm,side=side,n=len(s),k=k if k<100 else '全部',faith=sum(active(x,k)for x in s),gained=wins,lost=losses,detect=sum(bool(x['mutant']) and int(x['mutant'])<k for x in s),misreject=sum(bool(x['first_false']) and int(x['first_false'])<k for x in s),possible=sum(int(x['candidate'])for x in s)))
with open('curves.csv','w',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for x in out:
 if x['k'] in [1,3,5,8,12,'全部']and x['arm']=='B1':print(*x.values())
