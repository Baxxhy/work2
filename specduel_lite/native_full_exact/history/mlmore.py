from snapshot import *
import shlex,os,time
meta=read(root/'meta.json')
def f2p(i):return meta[X[i]['instance_id']]['FAIL_TO_PASS'][0]
def runjob(g,items):
 img=images[X[g]['instance_id']][1]
 cid=call(['run','--network=none','--memory=5g','--cpus=2','--tmpfs','/testbed:size=3g,exec,mode=0755','-d','--entrypoint','sleep',img,'infinity'],timeout=500).decode().strip()
 try:
  def exe(cmd,inp=None,timeout=600):
   return call(['exec','-i','-w','/root/my_repo',cid,'bash','-ec','export PATH=/opt/miniconda3/envs/testbed/bin:/opt/miniconda3/bin:$PATH PYTHONPATH=/root/my_repo OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1; '+cmd],inp,timeout)
  exe('test -d mlflow; git init -q')
  for field in ['mask_patch','gold_patch']:exe('git apply --whitespace=fix -',(X[g][field].rstrip('\n')+'\n').encode())
  build=root.parent/'worker/build'/img.split(':')[1]/'build.tar'
  if build.exists():
   exe('tar xf -; set -- build/*/build.ninja; ninja -C "$(dirname "$1")" -j 2 >/tmp/build.log',build.read_bytes())
  exe("python -c 'import pytest,mlflow;assert mlflow.__file__.startswith(\"/root/my_repo/\"),mlflow.__file__'")
  def test(tag,cmd):
   file=root/'logs'/f'more{tag}.txt'
   z=exe('set +e; timeout 240 python -B -m pytest -o addopts= -q --tb=short --disable-warnings '+cmd+' >/tmp/result 2>&1; echo RC=$?; tail -c 100000 /tmp/result')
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


plans={98:[('traces',[98,99],"tests/tracing/test_trace_manager.py -k 'instance or register_prompt'"),('prompt',[100,101],"tests/tracing/utils/test_prompt.py"),('span',[102],"tests/entities/test_span.py -k noop")],74:[('genai',[74,75,76,77,78,79,80,81,87],"tests/metrics/genai/test_genai_metrics.py -k 'format_args_string or extract_score_and_justification or metric_details or metric_metadata or log_make_genai'")],94:[('presign',[96,97],"tests/store/artifact/test_presigned_url_artifact_repo.py -k retry"),('json',[94],"tests/utils/test_proto_json_utils.py -k message_to_json")],64:[('timeout',[64],"tests/utils/test_rest_utils.py -k explains_how_to_increase_timeout")]}
with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda g:runjob(g,plans[g]),plans))
