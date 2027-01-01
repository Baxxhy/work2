from snapshot import *
from functools import lru_cache
@lru_cache(4)
def fs(i):return json.loads(gzip.decompress((root/'corpus'/f'{i}.gz').read_bytes()))
def show(i,fp,pat,limit=30):
 n=0
 for f,s in sorted(fs(group[i]).items()):
  if not re.search(fp,f):continue
  hit=[]
  for l,x in enumerate(s.splitlines(),1):
   if re.search(pat,x,re.I):hit.append(str(l)+' '+x.strip()[:110])
  if hit:
   print(f, *hit[:max(limit-n,1)],sep='\n');n+=len(hit)
   if n>=limit:break
if __name__=='__main__':show(int(sys.argv[1]),*sys.argv[2:4],int(sys.argv[4]) if len(sys.argv)>4 else 30)
