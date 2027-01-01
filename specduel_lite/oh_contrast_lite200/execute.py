"""One isolated trajectory on a fleet node. The SSH collector is replaceable,
the trajectory has a single non-reusable start marker across reconnects.
"""
import os, sys, json, gzip, io, base64, tempfile, fcntl, time, subprocess, threading, contextlib, traceback, signal
from pathlib import Path
from collections import Counter
from checkout import setup, backend, CACHE, HOST, w
from sandbox import Sandbox
from protocol import Protocol
from evidence import digest, compact
os.umask(0o077)
os.environ.update(LITELLM_LOCAL_MODEL_COST_MAP='True',DO_NOT_TRACK='1',OTEL_SDK_DISABLED='true',
             OPENHANDS_SUPPRESS_BANNER='1',LOG_LEVEL='ERROR',OPENBLAS_NUM_THREADS='1',
             MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',TOKIO_WORKER_THREADS='2',RAYON_NUM_THREADS='2',
             HF_HUB_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1')
for k in ('OPENAI_API_KEY','OPENAI_BASE_URL','OPENAI_API_BASE','ANTHROPIC_API_KEY','AZURE_OPENAI_API_KEY'):
    os.environ.pop(k,None)

def atomic(path,value):
    tmp=path.with_suffix('.partial')
    tmp.write_text(compact(value))
    tmp.replace(path)

class Journal:
    def __init__(self,path):
        self.path=path
        self.start=time.monotonic()
        self.stream=(path/'trace.jsonl').open('x',buffering=1)
        self.stats=Counter()
        self.counts=Counter()
        self.last=''
        self.step=0
        self.lock=threading.Lock()
    def __call__(self,kind,**values):
        with self.lock:
            stamp=round(time.monotonic()-self.start,2)
            self.stream.write(compact(dict(kind=kind,elapsed=stamp,**values))+'\n')
            if kind=='usage':
                for k in ('input','output','cached','reasoning'):self.stats[k]+=values[k]
                self.counts['usage_'+values['role']]+=1
            if kind=='function_call':
                self.counts[values['tool']]+=1
                self.step=values['step']
            if kind=='snapshot':self.last=values['sha']
            if kind in ('decision','refined','snapshot','role_start','located','function_call','model_stream_error','oh_event','stop','exception','H0','setup','environment','handshake','frozen'):
                atomic(self.path/'progress.json',dict(elapsed=stamp,step=self.step,kind=kind,tool=values.get('tool'),
                    role=values.get('role'),snapshot=self.last[:12],calls=dict(self.counts)))
    def finish(self):
        self.stream.close()
        n=self.stats
        return dict(usage=dict(n,net=n['input']-n['cached']+n['output'],total=n['input']+n['output']),
                    elapsed=round(time.monotonic()-self.start,2),calls=dict(self.counts),steps=self.step)

@contextlib.contextmanager
def synthetic(job):
    # Identical offline images and shell. The source is a purpose-built toy module,
    # never a Lite task. No benchmark requirements or implementations are exposed.
    import docker
    sys.path[:0]=[str(w.BENCH),str(w.BENCH/'SC-align'),str(w.BENCH/'.bootstrap/FeatureBench')]
    os.environ['DOCKER_HOST']=w.SOCKET
    client=docker.DockerClient(base_url=w.SOCKET,timeout=200)
    assert client.info()['DockerRootDir']==w.ROOT
    with w.isolated(client,job,'synthetic') as c:
        w.check(c,'test $(stat -fc %T .) = tmpfs; test ! -e /testbed/.git')
        w.put_files(c,{'toycode.py':job['toy']})
        w.check(c,'cp /tmp/toycode.py /testbed/parcel.py && unlink /tmp/toycode.py')
        yield c

def runner(folder):
    job=json.loads((folder/'input.json').read_text())
    record=Journal(folder)
    state=None
    failure=''
    try:
        record('setup')
        sys.path.insert(0,os.environ['OH_DEPS'])
        Session=backend()
        # The host login is used only by the model subprocess. OpenHands receives
        # an empty ephemeral home for profiles, caches, skills and workspace state.
        os.environ.setdefault('CODEX_HOME',str(w.HOME/'.codex'))
        with (synthetic(job) if job.get('toy') else setup(job)) as c:
            from eval_pipeline.stages.stage3_proof_execution import _factory_oracle_code_error
            box=Sandbox(c,_factory_oracle_code_error,w.BENCH/'SC-align',CACHE)
            record('environment',network='none',image=c.attrs['Image'])
            with tempfile.TemporaryDirectory() as home:
                os.environ['HOME']=home
                from oh_engine import run
                record('handshake')
                with Session() as channel:
                    from rite import Rite
                    factory=Rite if job.get('arm') else Protocol
                    state=factory(box,channel,job['requirement'],job['category'],job['contract'],record)
                    if job.get('arm'):
                        state.configure(job['arm'],dict(image=c.attrs['Image'],network='none',host=HOST))
                    output=run(state)
    except BaseException as e:
        failure=type(e).__name__+': '+str(e)[:450]
        record('exception',error=failure,trace=traceback.format_exc()[-6400:])
        if not state:
            atomic(folder/'problem.json',dict(error=failure,trace=traceback.format_exc()[-1900:]))
            return
        output=state.frozen()
    output.update(record.finish())
    output.update(slot=job['slot'],host=HOST,req=digest(job['requirement']),batch=job['batch'],error=failure,
                  trace_hash=digest((folder/'trace.jsonl').read_text()))
    atomic(folder/'end.json',output)

def fetch(job):
    wd=Path('runs')/digest([job['batch'],job['slot'],job.get('arm')])
    wd.mkdir(parents=True,exist_ok=True)
    with (wd/'claim').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        if (wd/'input.json').exists():assert json.loads((wd/'input.json').read_text())==job
        else:atomic(wd/'input.json',job)
        if not (wd/'pid').exists() and not (wd/'trace.jsonl').exists():
            with (wd/'run.log').open('ab') as log:
                child=subprocess.Popen([sys.executable,'-Bu',__file__,'child',str(wd)],stdin=subprocess.DEVNULL,
                                       stdout=log,stderr=log,close_fds=True,start_new_session=True)
            (wd/'pid').write_text(str(child.pid))
    start=time.monotonic()
    done=wd/'end.json'
    while not done.is_file():
        if (wd/'problem.json').exists():
            raise RuntimeError((wd/'problem.json').read_text()[-1700:])
        if time.monotonic()-start>5600:raise TimeoutError('Worker did not report completion')
        proc=Path('/proc')/(wd/'pid').read_text()
        if not proc.exists() or (proc/'stat').read_text().split()[2]=='Z':
            if done.is_file():break
            raise RuntimeError('Lost worker: '+(wd/'run.log').read_text(errors='replace')[-1200:])
        if (wd/'progress.json').exists():print('PROGRESS '+(wd/'progress.json').read_text(),flush=True)
        time.sleep(4)
    for name in ('trace.jsonl','run.log','end.json'):
        data=(wd/name).read_bytes()
        print('FILE '+name+' '+base64.b64encode(gzip.compress(data)).decode(),flush=True)
    print('DONE',flush=True)

if __name__=='__main__':
    if sys.argv[1]=='child':runner(Path(sys.argv[2]))
    else:fetch(json.load(sys.stdin))
