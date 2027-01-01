from pathlib import Path as P
import csv,json,math,collections
def read(p):return json.loads(p.read_bytes())
base=P('../../specduel_lite')
data={};ids={}
def dump(name,rows):
 with open(name+'.csv','w',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for directory in ('native_full_exact','native_history_238'):
 d=base/directory
 for k,x in read(d/'locations.json')['dispatch'].items():
  i=int(x['name'][1:4]);s=x['name'][0];v={'native':'B0','location':'B1'}.get(x['split'],x['split'])
  p=d/'out'/k/'eval/lock.json';r=read(p)['metrics']['sdk'] if p.exists() else {}
  status='error' if not r else 'missing' if r['missing'] else 'broken' if r['broken'] else 'faith' if r['faith'] else 'gold' if r['gold'] else 'miss' if not r['detect'] else 'cross'
  data[i,v,s]=dict(id=i,repo=x['iid'].split('.')[0],instance=x['iid'],arm=v,side=s,status=status,**{j:int(r.get(j,False)) for j in 'faith detect valid gold cross broken missing'.split()},error=int(not r),slot=k)
  ids[i]=x['iid']
I=sorted(ids);V=['B'+str(i) for i in range(6)]
assert len(data)==2856
dump('runs',list(data.values()))
def val(i,v,s,k='faith'):return all(data[i,v,t][k] for t in s)
def wins(v,s,k='faith'):return {i for i in I if val(i,v,s,k)}
def failed(v):return {i for i in I for t in 'GM' if data[i,v,t]['error']}
def exact(a,b):
 n=a+b
 return round(min(1,2*sum(math.comb(n,k) for k in range(min(a,b)+1))/2**n),5)
F=wins('B1','G')-wins('B1','M')
C=set(I)-set.union(*map(failed,V))
ok=set(I)-set.union(*map(failed,V[1:]))
print('all available',len(C),len(ok),'focus',len(F),len(F&C),collections.Counter(ids[i].split('.')[0] for i in set(I)-C))
out=[]
for label,S in [('全量',set(I)),('六组都有评分',C),('B1至B5都有评分',ok),('原57题',F),('57题中六组可评',F&C)]:
 for v in V:
  for s in ('G','M','GM'):
   A=wins('B1',s)&S;B=wins(v,s)&S
   w,l=len(B-A),len(A-B)
   row=dict(pool=label,arm=v,side=s,N=len(S),Faith=len(B),Detect=len(wins(v,s,'detect')&S),Valid=len(wins(v,s,'valid')&S),gain=w,loss=l,p=exact(w,l))
   out.append(row)
   if s=='M' and label in ('全量','六组都有评分','原57题'):print(label,v,len(wins(v,'G')&S),len(B),len(wins(v,'GM')&S),w,l,row['p'],dict(collections.Counter(data[i,v,s]['status'] for i in S)))
dump('paired',out)
dump('tasks',[dict(id=i,instance=ids[i],focus=int(i in F),common=int(i in C),**{v+s:data[i,v,s]['status'] for v in V for s in 'GM'}) for i in I])
for S in [F& C,C]:
 print('count M successes for 2345',collections.Counter(sum(val(i,v,'M') for v in V[2:]) for i in S))
