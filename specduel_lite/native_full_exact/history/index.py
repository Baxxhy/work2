from show import *
from collections import Counter
from math import log
import csv
meta=read(root/'meta.json')
results=read(root.parent/'scratch/diagnostic.json')
focus={int(i) for i,r in results.items() if r['Gl']['faith'] and not r['Ml']['faith']}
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
def build():
 res={};invent={}
 for g in tasks:
  rows,idf=idx(g);z=meta[X[g]['instance_id']];f2=z['FAIL_TO_PASS'][0];f2body=fs(g)[f2].encode()
  sha=hashlib.sha1(b'blob '+str(len(f2body)).encode()+b'\0'+f2body).hexdigest()
  m=X[g]['mask_patch'];changed='diff --git a/'+f2 in m
  expected=m.split('diff --git a/'+f2)[1].splitlines()[1].split('..')[1].split()[0] if changed else X[g]['test_patch'].splitlines()[2].split('..')[0].split()[1]
  assert sha.startswith(expected)
  invent[g]=dict(instance=X[g]['instance_id'],files=len(set(r[0] for r in rows)),blocks=len(rows),f2p=f2,changed=changed,blob=sha)
  for i in X:
   if group[i]!=g:continue
   file,fun=A[i]['mapping'][0];name=fun.split('.')[-1];q=words(X[i]['spec']['text']);q2=words(fun+' '+P(file).stem)
   pat=re.compile(r'(?<!\w)'+re.escape(name)+r'\s*\(')
   ranked=[];cnt=0;extra=0
   for f,l,t,b,w in rows:
    same=bool(pat.search(b));cnt+=same;extra+=same and f!=f2
    matches=q&w;strong=bool(re.search('assert|raises\\(|warns\\(|expect',b))
    if not same and len(matches)<2 and not (w&q2 and matches):continue
    score=(14*same+sum(idf[k] for k in matches)+sum(1.4*idf[k] for k in w&q2)+strong*2)/((len(w)+30)/50)**.35
    ranked.append((score,f,l,t,sorted(matches,key=lambda k:(-idf[k],k))[:6],strong))
   ranked.sort(reverse=True)
   res[i]=dict(same=cnt,extra=extra,top=ranked[:4],without=[r for r in ranked if r[1]!=f2][:3])
 (root/'index.json').write_text(json.dumps(res));(root/'inventory.json').write_text(json.dumps(invent))
 for pool in (set(X),focus):
  print(len(pool),sum(bool(res[i]['same']) for i in pool),sum(bool(res[i]['extra']) for i in pool),sum(invent[group[i]]['changed'] for i in pool))
 print(min(v['files'] for v in invent.values()),max(v['files'] for v in invent.values()))
if __name__=='__main__':build()
