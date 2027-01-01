from snapshot import *
import shlex,os,time
meta=read(root/'meta.json')
def f2p(i):return meta[X[i]['instance_id']]['FAIL_TO_PASS'][0]
def runjob(g,items):
 img=images[X[g]['instance_id']][1]
 cid=call(['run','--network=none','--memory=5g','--cpus=2','--tmpfs','/testbed:size=3g,exec,mode=0755','-d','--entrypoint','sleep',img,'infinity'],timeout=500).decode().strip()
 try:
  def exe(cmd,inp=None,timeout=600):
   return call(['exec','-i','-w','/testbed',cid,'bash','-ec','export PATH=/opt/miniconda3/envs/testbed/bin:/opt/miniconda3/bin:$PATH PYTHONPATH=/testbed:/testbed/src:/testbed/lib OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1; '+cmd],inp,timeout)
  exe('cp -rp /root/my_repo/* /testbed/; git init -q')
  for field in ['mask_patch','gold_patch']:exe('git apply --whitespace=fix -',(X[g][field].rstrip('\n')+'\n').encode())
  build=root.parent/'worker/build'/img.split(':')[1]/'build.tar'
  if build.exists():
   exe('tar xf -; set -- build/*/build.ninja; ninja -C "$(dirname "$1")" -j 2 >/tmp/build.log',build.read_bytes())
  exe("python -c 'import pytest;print(pytest.__version__)'")
  def test(tag,cmd):
   file=root/'logs'/f'{tag}.txt'
   z=exe('set +e; timeout 150 python -B -m pytest -o addopts= -q --tb=short --disable-warnings '+cmd+' >/tmp/result 2>&1; echo RC=$?; tail -c 100000 /tmp/result')
   file.write_bytes(z);print(tag,z[:6],z[-118:],flush=True)
  for tag,ids,cmd in items:
   test(tag,cmd)
   for i in ids:
    assert group[i]==g
    p=(X[i]['mutant_patch'].rstrip('\n')+'\n').encode()
    exe('git apply --whitespace=nowarn -',p)
    try:test(str(i),cmd)
    finally:exe('git apply --whitespace=nowarn -R -',p)
 except Exception as err:print('error',g,repr(err)[:500],flush=True)
 finally:call(['rm','-f',cid],timeout=300)
jobs={207:[('hcfg',[215,216,218,219,213],"tests/project/test_config.py -k 'TestEnv or TestMatrices or TestMatrix or TestEnvs'"),('hcore',[235,225],'tests/project/test_core.py'),('hplat',[238,239],'tests/utils/test_platform.py')],104:[('plot',[112,125],f2p(104)+" -k 'legend or layout or suppression'")],128:[('hist',[129,130],f2p(128)+" -k 'Histogram'")],53:[('mpl',[53],f2p(53))],263:[('predict',[265,270],f2p(263))],1:[('stub',[5,8,13],f2p(1))]}
if __name__=='__main__':
 with cf.ThreadPoolExecutor(4) as pool:list(pool.map(lambda g:runjob(g,jobs[g]),jobs))
