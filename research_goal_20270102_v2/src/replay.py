"""Controller prepares one stock Lite checkout. Only traces inside this checkout are returned."""
from scope import tasks,read,save,sha,Path
from fleet import HOSTS,command,deploy,log
from rite_run import queue
import subprocess,time,os,json,shlex,concurrent.futures as cf
body="""
import checkout,worker,sandbox,json,sys
job,a,b=json.load(sys.stdin)
with checkout.setup(job) as c:
 box=sandbox.Sandbox(c,lambda s:None,worker.BENCH/'SC-align',checkout.CACHE)
 def clean(x):
  return dict(error=bool(x.get('error')),capped=x.get('capped',False),rows=[{z:r.get(z) for z in ('i','v','checks','path_id','calls','bind','caught','exception','raised_from')} for r in x['rows']])
 out=dict(aa=clean(box.trial(a)),bb=clean(box.trial(b)),ba=clean(box.recheck(b,a)),ab=clean(box.recheck(a,b)))
 print('MATRIX '+json.dumps(out))
"""
import csv
keys=[r['key'] for r in csv.DictReader(open('results/edits.csv')) if r['arm']=='C' and r['edits']!='-']
jobs=tasks(sorted(set(k[1:] for k in keys)))
meta=read('results/fleet.json')
f=read('results/freeze1.json')['tasks']

hosts={k:[h for h in HOSTS if jobs[k]['image'][1] in meta[h]['images']] for k in keys}
with cf.ThreadPoolExecutor(3) as ex:prefix=dict(zip(HOSTS,ex.map(deploy,HOSTS)))
def run(h,k):
 dest=Path('results/visible')/(k+'.json')
 if dest.exists():return
 code=read('results/code1/'+k+'.json')
 assert all(sha(c)==f[k]['sha'][n] for n,c in code.items())
 data=json.dumps([jobs[k],code['A'],code['C']]).encode()
 tries=[]
 for i in range(2):
  t=time.time()
  try:
   p=subprocess.run(command(h,prefix[h]+' -c '+shlex.quote(body)),input=data,capture_output=True,timeout=720)
   if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-380:])
   line,=[s[7:] for s in p.stdout.splitlines() if s.startswith(b'MATRIX ')]
   tries.append([h,t,time.time()-t,True])
   save(dest,dict(matrix=json.loads(line),tries=tries),True);log(k,h,'ok',round(time.time()-t));return
  except Exception as e:
   tries.append([h,t,time.time()-t,False])
   save(Path('private/errors')/(k+'.json'),dict(err=str(e)[-450:],tries=tries))
   if i:raise
   h=next((x for x in hosts[k] if x!=h),h)
queue(keys,{'local':4,'4x3090':8,'qmx':6},hosts,run)
