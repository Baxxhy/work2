import sys,os
from pathlib import Path
here=Path(__file__).resolve().parent
hist=here.parent/'native_full_exact/history'
sys.path.insert(0,str(hist))
from show import *
from math import log
from collections import Counter
def words(s):return set(re.findall('[a-z][a-z0-9]{2,}',s.lower()))-set('the and not for that are this true false from with return returns self assert test def none should have when raises use class list str any int will can name default value values type object data each given using provided optional'.split())
def idx(g):
 rows=[];df=Counter();files=fs(g)
 for f,v in files.items():
  if not f.endswith('.py') or not re.search(r'^(?:test.*|.*_test)\.py$',P(f).name):continue
  ls=v.splitlines()
  blocks=[(i,x) for i,x in enumerate(ls) if re.match(r'^\s*(?:async )?def test\w*\(',x)]
  for ix,(i,l) in enumerate(blocks):
   end=blocks[ix+1][0] if ix+1<len(blocks) else len(ls)
   body='\n'.join(ls[i:min(i+180,end)]);tok=words(body);df.update(tok)
   rows.append((f,i+1,l.strip().split('(')[0],body,tok))
 return rows,{k:log((len(rows)+1)/(1+n)) for k,n in df.items()}
out={}
for g in tasks:
 rows,idf=idx(g)
 for i in X:
  if group[i]!=g:continue
  file,fun=A[i]['mapping'][0];name=fun.split('.')[-1];q=words(X[i]['spec']['text']);q2=words(fun+' '+P(file).stem)
  pat=re.compile(r'(?<!\w)'+re.escape(name)+r'\s*\(')
  ranked=[]
  for f,l,t,b,w in rows:
   same=bool(pat.search(b));matches=q&w;strong=bool(re.search('assert|raises\(|warns\(|expect',b))
   score=(14*same+sum(idf[k] for k in sorted(matches))+sum(1.4*idf[k] for k in sorted(w&q2))+strong*2)/((len(w)+30)/50)**.35
   ranked.append((same or len(matches)>=2 or bool(w&q2 and matches),score,f,l,t))
  hits=[]
  for _,score,f,l,t in sorted(ranked,reverse=True)[:5]:
   lines=fs(g)[f].splitlines()
   start=l-1
   while start>0 and lines[start-1].lstrip().startswith('@'):start-=1
   end=l
   for j in range(l,len(lines)):
    if lines[j].strip() and not lines[j].lstrip().startswith('#') and len(lines[j])-len(lines[j].lstrip())<=len(lines[l-1])-len(lines[l-1].lstrip()):break
    end=j+1
   body='\n'.join(lines[start:end]).rstrip()
   if len(body)>2400:body=body[:1300]+'\n# ... excerpt omitted ...\n'+body[-1000:]
   hits.append(dict(file=f,line=l,score=score,body=body))
  assert len(hits)==5
  out[i]=hits
 print(g,len(out),flush=True)
assert len(out)==238
(here/'hits.json').write_text(json.dumps(out,sort_keys=True))
