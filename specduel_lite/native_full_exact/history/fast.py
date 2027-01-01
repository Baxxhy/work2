from snapshot import *
import shlex
def get(i):
 try:
  dst=root/'corpus'/f'{i}.gz'
  if dst.exists():return
  x=X[i];img=images[x['instance_id']][1]
  for k in ['mask_patch','gold_patch']:
   assert not [s for s in re.findall(r'^diff --git a/(.*?) b/',x[k],re.M) if re.search(r'(^|/)(tests?|testing)/',s) and s not in ('tests/helpers/helpers.py', 'sympy/testing/runtests_pytest.py')],i
  z=call(['run','--rm','--network=none','--read-only','--memory=2g','--cpus=1','-w','/root/my_repo','--entrypoint','/opt/miniconda3/envs/testbed/bin/python',img,'-B','-c',code],timeout=420)
  fs=json.loads(gzip.decompress(z));dst.write_bytes(z)
  print(i,len(fs),set(fs).intersection(re.findall(r'^diff --git a/(.*?) b/',x['test_patch'],re.M)),flush=True)
 except Exception as e:print(i,repr(e),flush=True)
with cf.ThreadPoolExecutor(5) as pool:list(pool.map(get,[207,1,53,104,128,64,74,139,164,136,263]+[i for i in tasks if i not in [207,1,53,104,128,64,74,139,164,136,263]]))
