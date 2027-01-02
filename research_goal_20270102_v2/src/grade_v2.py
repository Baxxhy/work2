from collections import defaultdict
import time,sys
from archive import *
from grade import score_chunk,CAPACITY,HOSTS,save,log,STAMP
from rite_run import queue
v=sys.argv[1];path=Path('results')
meta=read('results/fleet.json');images=read(DISPATCH/'images.json')
jobs={row['name']:dict(row,slot=k) for k,row in dispatch.items()}
f=read(path/f'freeze{v}.json')['tasks']
hosts={k:[h for h in HOSTS if images[jobs[k]['iid']][1] in meta[h]['images']] for k in f}
def run(h,k):
 out=path/f'score{v}'/(k+'.json');codes=read(path/f'code{v}'/(k+'.json'))
 hashes=f[k]['sha'];assert {n:sha(c) for n,c in codes.items()}==hashes
 if out.exists():assert read(out)['sha']==hashes;return
 old={z['hash'] or sha(''):score(k,z['arm'])[z['t']] for z in archive[k]}
 todo={n:c for n,c in codes.items() if hashes[n] not in old}
 t0=time.time();tries=[]
 if todo:
  for i in range(2):
   t=time.time()
   try:
    lock=score_chunk(jobs[k],{a:hashes[a] for a in todo},h,todo,Path('private')/v/k/str(i))
    old.update({hashes[a]:m for a,m in lock['metrics'].items()})
    tries.append([h,time.time()-t,'ok']);break
   except Exception as e:
    tries.append([h,time.time()-t,str(e)[-430:]])
    save(Path('private')/v/(k+'.err'),tries)
    if i:raise
    h=next((x for x in hosts[k] if x!=h),h)
 save(out,dict(sha=hashes,metrics={n:old[u] for n,u in hashes.items()},new=list(todo),start=t0,elapsed=time.time()-t0,tries=tries,stamp=STAMP),True)
 log(k,h,'done',len(todo),round(time.time()-t0,1))
archive=defaultdict(list)
for z in csvrows('../research_goal_20270102/results/archive.csv'):archive[z['k']].append(z)
queue(list(f),CAPACITY,hosts,run)
