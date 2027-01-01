from snapshot import *
import shlex
def patched(a,patch):
 for part in patch.split('diff --git ')[1:]:
  key=part.split(' b/')[0][2:]
  if key not in a:continue
  lines=a[key].splitlines(True);out=[];start=0
  for block in re.split(r'(?m)^@@ -',part)[1:]:
   n=int(block.split(',')[0].split()[0]);out+=lines[start:n-1];start=n-1
   for l in block.splitlines(True)[1:]:
    if l[0] in ' -':
     assert lines[start].rstrip()==l[1:].rstrip(),(key,start)
     start+=1
    if l[0] in ' +':out.append(l[1:])
  a[key]=''.join(out+lines[start:])
def take(i):
 try:
  dst=root/'corpus'/f'{i}.gz'
  if dst.exists():return
  x=X[i];img=images[x['instance_id']][1]
  z=call(['run','--rm','--network=none','--read-only','--memory=2g','--cpus=1','-w','/root/my_repo','--entrypoint','/opt/miniconda3/envs/testbed/bin/python',img,'-B','-c',code],timeout=600)
  fs=json.loads(gzip.decompress(z))
  for k in ['mask_patch','gold_patch']:patched(fs,x[k])
  dst.write_bytes(gzip.compress(json.dumps(fs).encode(),1))
  print(i,len(fs),flush=True)
 except Exception as e:print(i,repr(e),flush=True)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(4) as pool:list(pool.map(take,[64,74,139,253,276,284,288,16,94]))
