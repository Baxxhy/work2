from pathlib import Path as P
import json,re,subprocess,concurrent.futures as cf,sys,gzip,hashlib
root=P(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
images=read(root.parent/'worker/images.json')
A={r['line']:r for r in read(root.parent/'mapping.json') if r['status']=='exact'}
X=dict(zip(A,map(json.loads,(root.parent/'exact.jsonl').open()),strict=True))
group={i:min(j for j in X if X[j]['instance_id']==x['instance_id']) for i,x in X.items()}
tasks=sorted(set(group.values()))
D=['docker','-H','unix:///run/mutate-docker.sock']
def call(args,inp=None,timeout=180):
 p=subprocess.run(D+args,input=inp,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
 if p.returncode:raise RuntimeError((p.stderr+p.stdout)[-480:])
 return p.stdout
def run(i,func):
 x=X[i];img=images[x['instance_id']][1]
 cid=call(['run','--network=none','--memory=4g','--cpus=2','--tmpfs','/testbed:size=2g,exec,mode=0755','-d','--entrypoint','sleep',img,'infinity']).decode().strip()
 try:
  def exe(cmd,inp=None,timeout=180):
   return call(['exec','-i','-w','/testbed',cid,'bash','-ec','export PATH=/opt/miniconda3/envs/testbed/bin:/opt/miniconda3/bin:$PATH PYTHONPATH=/testbed OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg; '+cmd],inp,timeout)
  exe('cp -rp /root/my_repo/* /testbed/; git init -q')
  for field in ['mask_patch','gold_patch']:exe('git apply --whitespace=fix -',(x[field].rstrip('\n')+'\n').encode())
  return func(i,exe)
 finally:call(['rm','-f',cid])
code="""import json,gzip,os,re,sys
a={}
for d,dirs,files in os.walk('.'):
 dirs[:]=[n for n in dirs if n not in ['.git','node_modules','build','__pycache__']]
 for name in files:
  f=os.path.join(d,name)[2:]
  if not name.endswith(('.py','.pyi','.test','.rst','.txt','.md','.ipynb','.sh','.yaml','.yml','.toml','.json')) or not re.search(r'(^|/)(?:tests?|testing|test_[^/]*|[^/]*_test.py)(?:/|$)',f) or os.path.islink(f) or os.path.getsize(f)>3000000:continue
  a[f]=open(f,'rb').read().decode('utf8','replace')
sys.stdout.buffer.write(gzip.compress(json.dumps(a).encode(),1))
"""
def snapshot(i,exe):
 data=exe('python -c '+__import__('shlex').quote(code));fs=json.loads(gzip.decompress(data))
 forbidden=re.findall(r'^diff --git a/(.*?) b/',X[i]['test_patch'],re.M)
 assert forbidden; print('visible',i,set(fs).intersection(forbidden),flush=True)
 (root/'corpus'/f'{i}.gz').write_bytes(data)
 print(i,len(fs),len(forbidden),flush=True)
def worker(i):
 try:
  if not (root/'corpus'/f'{i}.gz').exists():run(i,snapshot)
 except Exception as e:print(i,'ERROR',repr(e),flush=True)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(6) as pool:list(pool.map(worker,tasks))
