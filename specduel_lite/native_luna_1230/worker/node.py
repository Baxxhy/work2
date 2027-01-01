import tempfile, socket, subprocess, threading,time
import sys,json,types,hashlib,os,shutil,io,zipfile,base64
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
os.umask(0o077)
def read(f):return json.loads(f.read_bytes())
def sha(data):return hashlib.sha256(data if isinstance(data,bytes) else data.encode()).hexdigest()
def save(path,v):
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix('.'+str(time.time_ns())+'.tmp')
    tmp.write_text(json.dumps(v,ensure_ascii=False))
    tmp.replace(path)
files=read(root/'bundle.json')
stage=sys.argv[3] if sys.argv[1]=='work' else 'admin'
revision={'sdk':'native','base':'base','dynamic':'dynamic','fixed':'dynamic','dynamic_r':'verify','fixed_r':'verify','admin':'dynamic'}[stage]
def integrity():
    assert all(sha((root/k).read_bytes())==v for k,v in files.items())
if sys.argv[1]=='check':integrity()
else:
    for k,v in files.items():
        if k.endswith('.py'):assert sha((root/k).read_bytes())==v
bench=Path('/root/Baxxhy/work2/benchmarks/SpecGuardBench')
for name,digest in read(root/'bench.json').items():assert sha((bench/name).read_bytes())==digest
import harness,ram,docker
def offline(*a,**kw):raise RuntimeError('image download forbidden')
docker.api.client.APIClient.pull=docker.models.images.ImageCollection.pull=offline
harness.HERE=root/'results'/stage/'out'
images=read(root/'images.json')
p=types.SimpleNamespace(OUT=harness.HERE,slots=list(harness.dispatch),dispatch=harness.dispatch,images=images,sha=sha,read=read,save=save,setup_modules=lambda:(harness,ram,None))
worker=types.ModuleType('worker')
worker.mount=ram.mount
worker.BASE=worker.ROOT=root
worker.read=read
sys.modules['worker']=worker
import prebuilt
prebuilt.install('eval')
ram.mount=worker.mount
sys.path.insert(0,str(root/revision))
settings=read(root/'machine.json')
HOST=settings['host']
CLI=Path(settings['cli'])
MODEL='gpt-6-luna'
def verify():
    for name,expected in read(root/'runtime_lock.json')['sha256'].items():assert sha(CLI.with_name(name).read_bytes())==expected
    assert subprocess.check_output([CLI,'--version'],text=True).strip()=='codex-cli 0.167.2'
    subprocess.run([CLI,'login','status'],check=True)

os.environ['PATH']=str(root)+':'+str(CLI.parent)+':'+os.environ['PATH']
if HOST!='local':
    proxy='http://127.0.0.1:'+('7892' if HOST=='qmx' else '18088')
    os.environ.update({k:proxy for k in ['HTTPS_PROXY','HTTP_PROXY','http_proxy','https_proxy']})
    os.environ.update(NO_PROXY='localhost,127.0.0.1',no_proxy='localhost,127.0.0.1')
assert Path(shutil.which('codex')).resolve()==CLI.resolve()
ARGS=settings['args']
RELAY="""import os,select,socket
import time
for _ in range(60):
    try:
        s=socket.create_connection(('127.0.0.1',19871),timeout=20);break
    except ConnectionRefusedError:time.sleep(.1)
else:raise RuntimeError('exec-server did not start')
s.settimeout(None)
while True:
 for f in select.select([0,s],[],[])[0]:
    b=os.read(0,65536) if f==0 else s.recv(65536)
    if not b:quit()
    if f==0:s.sendall(b)
    else:
        while b:b=b[os.write(1,b):]
"""
def execute(c,prompt,d):
    env={k:v for k,v in os.environ.items() if k.lower() in ('path','home','user','lang','https_proxy','http_proxy','no_proxy')}
    if HOST!='local':
        proxy='http://127.0.0.1:'+('7892' if HOST=='qmx' else '18088')
        env.update({k:proxy for k in ['HTTPS_PROXY','HTTP_PROXY','http_proxy','https_proxy']})
        env.update(NO_PROXY='localhost,127.0.0.1',no_proxy='localhost,127.0.0.1')
    assert c.attrs['HostConfig']['NetworkMode']=='none'
    with tempfile.TemporaryDirectory(prefix='sg-native-') as tmp,socket.socket() as listener:
        assert c.exec_run(['ln','-s','/testbed',tmp])[0]==0
        c.exec_run(['/opt/sg-codex','exec-server','--listen','ws://127.0.0.1:19871'],environment={'PATH':'/opt/miniconda3/envs/testbed/bin:/opt/miniconda3/bin:/usr/local/bin:/usr/bin:/bin'},detach=True)
        listener.bind(('127.0.0.1',0))
        listener.listen()
        listener.settimeout(.5)
        stop=threading.Event()
        relays=[]
        def serve():
            while not stop.is_set():
                try:conn,_=listener.accept()
                except socket.timeout:continue
                with conn:
                    conn.setblocking(True)
                    relays.append(subprocess.Popen(['docker','-H','unix:///run/mutate-docker.sock','exec','-i',c.id,'/opt/miniconda3/envs/testbed/bin/python','-u','-c',RELAY],stdin=conn,stdout=conn))
        th=threading.Thread(target=serve,daemon=True)
        th.start()
        env['CODEX_EXEC_SERVER_URL']='ws://127.0.0.1:'+str(listener.getsockname()[1])
        try:
            os.environ['CODEX_EXEC_SERVER_URL']=env['CODEX_EXEC_SERVER_URL']
            from native_api import run
            run(CLI,tmp,prompt,d,relays)
        finally:
            stop.set()
            th.join(3)
            for q in relays:
                if q.poll() is None:q.terminate()
                q.wait(timeout=10)
        return ''
def generate(s):
    import fcntl,gzip
    d=p.OUT/s/'full'
    d.mkdir(exist_ok=True,parents=True)
    job=json.load(sys.stdin)
    stamp=settings['stamp']
    row=harness.dispatch[s]
    img,iid=images[row['iid']]
    assert s in settings['slots'] and row['iid'] in settings['eligible']
    assert job['image']==iid and job['requirement_sha']==sha(row['requirement'])
    assert job['release']==stamp
    parent=stage.removesuffix('_r')
    if stage.endswith('_r'):
        from prefix import prefix
        job['prefix']=prefix(root/'results'/parent,s,stamp)
        assert sha(job['prefix']['frozen'])==job['first_sha']
    if stage not in ('sdk','base'):
        assert sha(job['seed'])==job['seed_sha'] and job['seed'].strip()
    def compute():
        ram.mount(img,iid,p.OUT/'dotfiles','lite8-'+stage+'-'+s)
        if stage=='sdk':
            original=harness.r.native_run
            def mount(collection,image,*args,**kwargs):
                kwargs.setdefault('volumes',{})[str(CLI)]={'bind':'/opt/sg-codex','mode':'ro'}
                kwargs['volumes'][str(CLI.with_name('codex-exec-server'))]={'bind':'/opt/codex-exec-server','mode':'ro'}
                return original(collection,image,*args,**kwargs)
            harness.r.native_run=mount
        def invoke(work,prompt,c,put,arms):
            assert c.image.id==iid and row['requirement'] in prompt
            assert sha(prompt)==settings['prompts'][s] and c.attrs['HostConfig']['NetworkMode']=='none'
            path=d/str(time.time_ns())
            path.mkdir()
            (path/'prompt.txt').write_text(prompt)
            guide=(bench/'SC-align/factory_oracle_harness_guide.md').read_bytes()
            assert sha(guide)=='9d271e1c966102cf4eb3543e3ef369ebb0cde7f9f368d7dfd4319c720e24b591'
            dest='/testbed/factory_oracle_harness_guide.md'
            if c.exec_run(['cat',dest])[1]!=guide:
                put(guide.decode(),'/tmp/sg-guide.md')
                assert c.exec_run(['mv','/tmp/sg-guide.md',dest])[0]==0
            assert c.exec_run(['cat',dest])[1]==guide
            contract=prompt.split('## Case contract',1)[1].split(chr(96)+'/tmp/eval_output.json'+chr(96),1)[0].strip()
            if stage=='sdk':
                from eval_pipeline.adapters.codex import CodexAdapter
                raw=execute(c,prompt,path)
                adapter=CodexAdapter('local_codex',MODEL,'0.167.2',{}, {},max_steps=80)
                certs,_=adapter._parse_output(c,raw)
                code=certs[row['sid']].code if row['sid'] in certs else ''
                draft=code
                reason='sdk'
            else:
                assert c.exec_run(['test','!','-e','/opt/sg-codex'])[0]==0
                put((bench/'SC-align/eval_pipeline/factory_oracle_driver.py').read_text(),'/tmp/driver.py')
                import experiment
                job['sid']=row['sid']
                draft,code,reason=experiment.work(stage,row['requirement'],c,put,harness,path,contract,prompt,job)
                if stage!='base':assert draft==job['seed']
                if reason=='interrupted':
                    err=read(path/'D_interrupt.json')
                    if any(w in err['trace'] for w in ('transport.py','openai_codex','timed out','Thread closed')):
                        raise RuntimeError('SDK interrupted during generation')
            save(d/'lock.json',dict(stage=stage,code=code,sha256=sha(code),draft_sha=sha(draft),reason=reason,
                release=stamp,host=HOST,trace=path.name,prompt_sha=sha(prompt),requirement_sha=sha(row['requirement']),
                contract_sha=sha(contract),image=iid))
            (work/'A').mkdir(exist_ok=True)
            harness.r.dump(work/'A/done.json',dict(code=code))
            return code
        harness.r.generate=invoke
        cfg=harness.setup([s],row['name'][0],s+'/visible/'+str(time.time_ns()),arms='A',jobs=1)
        harness.r.create(*cfg)
    with (d/'worker.mutex').open('a') as mutex:
        fcntl.flock(mutex,fcntl.LOCK_EX)
        if not (d/'lock.json').exists():compute()
        rec=read(d/'lock.json')
        assert rec['stage']==stage and rec['release']==stamp and rec['prompt_sha']==settings['prompts'][s]
        trace=d/rec['trace']
        logs={f.name:f.read_text(errors='replace') for f in trace.iterdir() if f.is_file()}
        # Preserve any metered attempts prior to a successful infra retry.
        extra=[]
        for a in d.iterdir():
            if a.is_dir() and a!=trace:
                for log in sorted(a.glob('D_[0-9][0-9].json')):
                    extra.append(read(log)['cost'])
                if (a/'usage.json').exists():
                    u=read(a/'usage.json')
                    extra.append(dict(input=u['inputTokens'],cached=u['cachedInputTokens'],output=u['outputTokens']))
        if extra:logs['retry_usage.json']=json.dumps(extra)
        blob=json.dumps([rec,logs],ensure_ascii=False).encode()
        print('GENERATED '+base64.b64encode(gzip.compress(blob,1)).decode())

if __name__=='__main__':
    if sys.argv[1]=='check':
        import transport
        version=read(root/'runtime_lock.json')
        assert version['model']==transport.MODEL_ID==MODEL and version['effort']==transport.MODEL_EFFORT=='medium'
        verify()
        dc=docker.DockerClient(base_url='unix:///run/mutate-docker.sock',timeout=120)
        assert dc.info()['DockerRootDir']=='/root/lby-docker'
        ok=[k for k,(name,i) in images.items() if k in settings['eligible'] and dc.images.get(name).id==i]
        assert sorted(ok)==sorted(settings['eligible'])
        print('READY',HOST,len(ok),len(p.slots),flush=True)
        transport.ping()
    elif sys.argv[1]=='work':generate(sys.argv[2])
    elif sys.argv[1]=='score':
        import score
        job=json.load(sys.stdin)
        s=job['slot']
        assert s in p.slots and set(job['code'])=={'sdk','base','fixed','dynamic'}
        assert job['sha']=={k:sha(v) for k,v in job['code'].items()}
        d=p.OUT/s
        for arm,code in job['code'].items():
            f=d/arm/'lock.json'
            if f.exists():assert read(f)['code']==code
            else:save(f,dict(code=code))
        lock=d/'eval/lock.json'
        if not lock.exists():score.grade(s,'eval',job['sha'])
        assert read(lock)['sha']==job['sha']
        docs={str(f.relative_to(d/'eval')):read(f) for f in (d/'eval').rglob('*.json') if f.name in ('metrics.json','frozen.json','lock.json') or 'proof_results' in f.parts}
        print('SCORED '+json.dumps(docs,separators=(',',':')))
