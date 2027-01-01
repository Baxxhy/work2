"""Deploy exactly the pinned controller dependencies. Workers have local login and network-disabled testbeds."""
import contextlib, concurrent.futures as cf, io, subprocess, tarfile, threading, time
from scope import ROOT, SDK, LAB, BENCH, read, save, sha, canon, selected, DISPATCH
HOSTS=('4x3090','qmx','local')
STAMP=sha((SDK/'out/manifest.json').read_bytes())
assert STAMP=='4b811dbed0a2368f34ba1ecc319205fc6fb90c73815dafa19f0a6ca8387607aa'
GEN_STAMP=read(LAB/'spec_agent_v11/worker_out/machine.json')['stamp']
assert GEN_STAMP.startswith('f70267c584ec93a2')
ROLES=('transport','checkout','retrieve','rank_bm25','extract','cards','sandbox','probe','worker','protocol','review','evidence','bridge','oh_engine','execute','requirement_contract','evidence_gate','rite')
guard=threading.Lock()

def log(*a):
    with guard:print(time.strftime('%F %T UTC',time.gmtime()),*a,flush=True)

def command(host,cmd):
    assert host in HOSTS
    if host=='local':return ['bash','-c',cmd]
    return ['ssh','-T','-o','BatchMode=yes','-o','ClearAllForwardings=yes','-o','ConnectTimeout=20','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=6',host,cmd]

def env(host,grade=False):
    home='/home/qmx' if host=='qmx' else '/root'
    cache=home+'/Baxxhy/work2/duel-independent-'+(STAMP if grade else GEN_STAMP)[:16]
    if host=='local':cache=str((SDK if grade else LAB/'spec_agent_v11')/'worker_out')
    py=home+'/Baxxhy/work2/benchmarks/SpecGuardBench/.venv/bin/python'
    return py,cache

def files(preflight=False):
    names=('transport','checkout','worker') if preflight else ROLES
    inputs={k+'.py':(ROOT/(k+'.py')).read_bytes() for k in names}
    inputs['runtime_lock.json']=(LAB/'runtime_lock.json').read_bytes()
    inputs['task_template.txt']=(ROOT/'task_template.txt').read_bytes()
    inputs.update({str(p.relative_to(ROOT)):p.read_bytes() for p in sorted((ROOT/'roles').glob('*/*.txt'))})
    assert len([k for k in inputs if k.startswith('roles/')])==14
    for k,v in inputs.items():
        if k.endswith('.py'):compile(v,k,'exec')
    return inputs

def deploy(h,preflight=False):
    src=files(preflight)
    hashes={k:sha(v) for k,v in src.items()}
    folder='/tmp/sg-oh-one-'+sha(canon(hashes))[:20]
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w') as tg:
        for k,v in src.items():
            e=tarfile.TarInfo(k)
            e.size=len(v)
            tg.addfile(e,io.BytesIO(v))
    check=' && '.join('test "$(sha256sum '+k+' | cut -d" " -f1)" = '+digest for k,digest in hashes.items())
    cmd=f'umask 077 && mkdir -p {folder} && cd {folder} && tar -xf - && '+check
    p=subprocess.run(command(h,cmd),capture_output=True,input=buf.getvalue(),timeout=80)
    if p.returncode:raise RuntimeError((h,p.stderr[-500:]))
    py,cache=env(h)
    deps=str(LAB/'oh_duel2/deps') if h=='local' else ('/home/qmx' if h=='qmx' else '/root')+'/Baxxhy/work2/oh-duel-1731/deps'
    return f'cd {folder} && OH_DEPS={deps} RIPR_CACHE={cache} {py} -Bu '

@contextlib.contextmanager
def tunnel(use):
    if not use:yield;return
    child=subprocess.Popen(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=16','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=6','-R','127.0.0.1:18088:127.0.0.1:7890','4x3090','echo connected; cat >/dev/null'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        assert child.stdout.readline().strip()==b'connected'
        yield
    finally:
        child.stdin.close()
        child.wait(timeout=40)

def check(h,preflight=False):
    prefix=deploy(h,preflight)
    imgs=read(DISPATCH/'images.json')
    job={'images':list({v['instance']:imgs[v['instance']] for v in selected()}.values())}
    p=subprocess.run(command(h,prefix+'checkout.py'),capture_output=True,input=canon(job).encode(),timeout=100)
    if p.returncode:raise RuntimeError((h,p.stderr[-650:]))
    meta=__import__('json').loads(p.stdout.splitlines()[-1])
    lock=read(LAB/'runtime_lock.json')
    assert meta['host']==h and (meta['model'],meta['version'],meta['effort'])==(lock['model'],lock['cli'],lock['effort'])
    assert meta['driver']==sha((BENCH/'SC-align/eval_pipeline/factory_oracle_driver.py').read_bytes())
    assert meta['guide']==sha((BENCH/'SC-align/factory_oracle_harness_guide.md').read_bytes())
    assert meta['oh']==['1.73.1','1.73.1']
    log('verified',h,len(meta['images']),'images',meta['version'],meta['model'],meta['effort'],meta['cpu'],'cpus',meta['free_gib'],'available GiB')
    return prefix,meta

def preflight(prelim=False):
    with cf.ThreadPoolExecutor(3) as ex:
        workers=dict(zip(HOSTS,ex.map(lambda h:check(h,prelim),HOSTS)))
    meta={h:r[1] for h,r in workers.items()}
    save(ROOT/'fleet.info.json',meta)
    return {h:r[0] for h,r in workers.items()}, meta

if __name__=='__main__':preflight(True)
