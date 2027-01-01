from index import *
import ast
from replay import jobs,f2p
inst=read(root/'inventory.json')
top=read(root/'index.json')
seen=read(root/'seen.json')
mapping={}
def merge(d,pre=''):
 for g,sets in d.items():
  for tag,ids,cmd in sets:
   for i in ids:
    assert group[i]==int(g)
    mapping[i]=(pre+tag,pre+str(i),cmd)
merge(jobs)
for script in ['more','extra','supplement','ml','mlmore']:
 node=next(z for z in ast.parse((root/(script+'.py')).read_text()).body if isinstance(z,ast.Assign) and getattr(z.targets[0],'id','')=='plans')
 plans=eval(compile(ast.Expression(node.value),'<plans>','eval'),{'__builtins__':{},'f2p':f2p})
 merge(plans,dict(ml='check',mlmore='more').get(script,''))
merge(read(root/'plans.json'))
for i,(g,k,cmd) in list(mapping.items()):
 if (root/"logs"/("retry"+g+".txt")).exists() and (root/"logs"/("retry"+k+".txt")).exists():mapping[i]=("retry"+g,"retry"+k,cmd)
for i in [104,248,250]:
 for j,(a,b,cmd) in list(mapping.items()):
  if a=="base"+str(i) and (root/"logs"/("clean"+a+".txt")).exists():
   mapping[j]=("clean"+a,b if i==104 else "clean"+b,f2p(248)+" -p pytester" if i==248 else cmd)
for i,(a,b,cmd) in list(mapping.items()):
 if a in ("base253","base263"):
  a="arff" if a=="base253" else "predict"
  assert cmd==f2p(group[i])
  mapping[i]=(a,b,cmd)
def log(k):
 p=root/'logs'/(str(k)+'.txt')
 if not p.exists():return None,'',''
 s=p.read_text(errors='replace')
 rc=int(s.splitlines()[0][3:]);return rc,s.strip().splitlines()[-1][:130],s
def state(g,m):
 a,b=log(g),log(m)
 if None in (a[0],b[0]):return '未完成'
 if a[0]!=0 or b[0] not in [0,1]:return '未判定'
 if b[0]==1 and re.search(r'\d+ failed',b[2]):return '原测检出'
 if b[0]==0 and 'passed' in b[2] and 'passed' in a[2]:return '本组未检出'
 return '未判定'
def note():
 notes={}
 for row in (root/'notes.txt').read_text().splitlines():
  i,k,p,l,s=row.split(maxsplit=4);notes[int(i)]=(k,p,int(l),s)
 assert set(notes)==focus
 for row in (root/'rest_notes.txt').read_text().splitlines():
  ids,p,l,s=row.split(maxsplit=3)
  for rg in ids.split(','):
   v=list(map(int,rg.split('-')))
   for i in range(v[0],v[-1]+1):
    assert i not in notes;notes[i]=('',p,int(l),s)
 assert set(notes)==set(X)
 return notes
notes=note()
def evidence(i):
 k,p,l,s=notes[i];g=group[i]
 if p=='-':return '',0,'',s
 f,=[f for f in fs(g) if f.endswith(p)]
 lines=fs(g)[f].splitlines()
 assert l<=len(lines),(i,l)
 return f,l,'\n'.join(f'{j+1}  {lines[j]}'for j in range(max(0,l-4),min(len(lines),l+6))),s
def stats():
 print('unplanned',set(X)-set(mapping))
 for pool in [X,sorted(focus)]:
  z={i:state(*mapping[i][:2]) for i in pool if i in mapping}
  print(len(z),Counter(z.values()))
  for status in ['原测检出','未判定','未完成']:print(status,[i for i in z if z[i]==status])
 print('adapted',[(i,state('adaptbase'+str(i),'adapt'+str(i))) for i in (53,112,164,167,168,219,265)])
 for i in X:evidence(i)
if __name__=='__main__':stats()
