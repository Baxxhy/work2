"""Fresh Lite native SDK run using the original generation and scoring drivers."""
import os,json,sys,hashlib,subprocess,base64,gzip,concurrent.futures as cf,threading,time,shlex,traceback
from pathlib import Path as P
HERE=P(__file__).resolve().parent
V=HERE.parent/'spec_agent_v8_lite100'
OUT=HERE/'out'
read=lambda f:json.loads(P(f).read_bytes())
def sha(v):return hashlib.sha256(v.encode() if isinstance(v,str) else v).hexdigest()
def store(f,x):
    f.parent.mkdir(parents=True,exist_ok=True)
    t=f.with_suffix('.part')
    t.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True))
    t.replace(f)
stamp=sha((V/'out/manifest.json').read_bytes())
assert stamp=='4b811dbed0a2368f34ba1ecc319205fc6fb90c73815dafa19f0a6ca8387607aa'
m=read(V/'out/manifest.json')
d=read(HERE.parents[1]/'specduel_v34/lite100_run/dispatch.json')
lock=read(HERE.parent/'runtime_lock.json')
assert m['model']==lock['model']=='gpt-6-luna' and lock['effort']==m['effort']=='medium' and lock['cli']=='0.167.2'
assert len(m['slots'])==200 and set(m['slots'])==set(d) and m['step_limit']==80
eligible=set(read(V/'qmx_eligible.json'))
def inputs(s):return OUT/s/'sdk'
def grades(s):return OUT/s/'eval'
def check(s):
    q=inputs(s)
    b=read(q/'lock.json')
    assert b['stage']=='sdk' and b['release']==stamp and b['sha256']==sha(b['code'])
    assert b['prompt_sha']==m['prompts'][s]==sha((q/b['trace']/'prompt.txt').read_bytes())
    assert b['requirement_sha']==sha(d[s]['requirement']) and all(b[k]==v for k,v in m['entries'][s].items())
    assert b['host'] in m['hosts']
    return b
def machine(h):
    home='/home/qmx' if h=='qmx' else '/root'
    dest=str(HERE/'worker') if h=='local' else home+'/Baxxhy/work2/specguard-native-luna-1230'
    py=home+'/Baxxhy/work2/benchmarks/SpecGuardBench/.venv/bin/python'
    ssh=['bash','-c'] if h=='local' else ['ssh','-T','-o','ClearAllForwardings=yes','-o','BatchMode=yes','-o','ServerAliveInterval=30','-o','ConnectTimeout=17',h]
    return ssh,f'cd {dest} && {py} -Bu '
def invoke(h,action,payload):
    ssh,prefix=machine(h)
    return subprocess.check_output(ssh+[prefix+action],input=json.dumps(payload).encode(),timeout=7200)
def generate(s,h):
    if (inputs(s)/'lock.json').is_file():return check(s)
    print('GENERATE',h,d[s]['name'],time.strftime('%T'),flush=True)
    reply=invoke(h,'node.py work '+s+' sdk',dict(m['entries'][s],release=stamp))
    raw,=[line[10:] for line in reply.splitlines() if line.startswith(b'GENERATED ')]
    r,logs=json.loads(gzip.decompress(base64.b64decode(raw)))
    assert r['trace'].isdigit() and r['host']==h and r['release']==stamp and r['prompt_sha']==sha(logs['prompt.txt'])==m['prompts'][s]
    assert r['sha256']==sha(r['code']) and 'usage.json' in logs and 'trace.jsonl' in logs
    t=inputs(s)/r['trace']
    t.mkdir(parents=True,exist_ok=True)
    for name,v in logs.items():
        assert P(name).name==name and name.endswith(('.txt','.json','.jsonl'))
        (t/name).write_text(v)
    store(inputs(s)/'lock.json',r)
    print('GENERATED',h,d[s]['name'],len(r['code']),time.strftime('%T'),flush=True)
    return check(s)
# Preserve the original scorer and run it on one arm, using its own pristine output path.
SCORE="""import sys,json
sys.argv=['node.py','standalone_sdk']
from node import p, root, settings, sha, harness, read, save
import score
job=json.load(sys.stdin)
s=job['slot']
assert s in p.slots and job['stamp']==settings['stamp']
assert job['sha']=={'sdk':sha(job['code'])}
dest=p.OUT/s
file=dest/'sdk'/'lock.json'
if file.exists():assert read(file)['code']==job['code']
else:save(file,{'code':job['code']})
lock=dest/'eval'/'lock.json'
if not lock.exists():score.grade(s,'eval',job['sha'])
assert read(lock)['sha']==job['sha']
docs={str(f.relative_to(dest/'eval')):read(f) for f in (dest/'eval').rglob('*.json') if f.name in ('metrics.json','frozen.json','lock.json') or 'proof_results' in f.parts}
print('SCORED '+json.dumps(docs,separators=(',',':')))"""
def score(s,h,b):
    f=grades(s)
    if (f/'lock.json').exists():
        assert read(f/'lock.json')['sha']['sdk']==b['sha256']
        return
    req=dict(slot=s,stamp=stamp,code=b['code'],sha={'sdk':b['sha256']})
    print('GRADE',h,d[s]['name'],time.strftime('%T'),flush=True)
    reply=invoke(h,'-c '+shlex.quote(SCORE),req)
    raw,=[r[7:] for r in reply.splitlines() if r.startswith(b'SCORED ')]
    docs=json.loads(raw)
    rec=docs.pop('lock.json')
    assert rec['sha']==req['sha'] and set(rec['metrics'])=={'sdk'}
    assert rec['metrics']['sdk']['missing']==(not b['code'])
    for name,v in docs.items():
        assert name.startswith('official/') and '..' not in P(name).parts and name.endswith('.json')
        store(f/name,v)
    store(f/'lock.json',dict(rec,host=h,release=stamp))
    print('GRADED',h,d[s]['name'],time.strftime('%T'),flush=True)
import fcntl,collections
def report():
    lines=[]
    for side in 'GM':
        slots=[s for s in m['slots'] if d[s]['name'][0]==side]
        scores=[read(grades(s)/'lock.json')['metrics']['sdk'] for s in slots if (grades(s)/'lock.json').exists()]
        lines.append(dict(side=side,total=len(slots),generated=sum((inputs(s)/'lock.json').exists() for s in slots),graded=len(scores),**{k:sum(int(v[k]) for v in scores) for k in ['faith','detect','gold','cross','broken','missing']}))
    store(HERE/'progress.json',lines)
def run():
    os.umask(0o077)
    OUT.mkdir(exist_ok=True)
    mutex=open(OUT/'controller.lock','w')
    fcntl.flock(mutex,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert sorted(sum(m['hosts'].values(),[]))==sorted(m['slots'])
    lite=P('/root/Baxxhy/work2/benchmarks/SpecGuardBench/data/lite_set.tsv')
    assert sha(lite.read_bytes())==m['inputs']['lite_set.tsv']
    pairs={tuple(l.split('\t')[:2]) for l in lite.read_text().splitlines() if l and not l.startswith('#')}
    for side in 'GM':
        assert len(pairs)==100 and pairs=={(x['iid'],x['sid']) for x in d.values() if x['name'][0]==side}
    store(OUT/'plan.json',dict(hosts=m['hosts'],stamp=stamp,model=lock,source=sha(P(__file__).read_bytes())))
    report()
    if '--launch' not in sys.argv:return
    tunnel=subprocess.Popen(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=16','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=3','-R','127.0.0.1:18088:127.0.0.1:7890','4x3090','echo connected; cat >/dev/null'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    assert tunnel.stdout.readline().strip()==b'connected'
    guard=threading.Lock()
    def update():
        with guard:report()
    def task(s,h):
        for attempt in range(3):
            try:
                b=generate(s,h)
                update()
                break
            except Exception:
                traceback.print_exc()
                if attempt==2:raise
                time.sleep(10)
        for attempt in range(3):
            try:
                score(s,h,b)
                update()
                return
            except Exception:
                traceback.print_exc()
                if attempt==2:raise
                h='local' if h!='local' else '4x3090'
                time.sleep(5)
    pools={h:cf.ThreadPoolExecutor(max_workers=m['limits'][h][1]) for h in m['hosts']}
    try:
        futures={}
        for i in range(max(map(len,m['hosts'].values()))):
            for h,slots in m['hosts'].items():
                if i<len(slots):
                    s=slots[i]
                    futures[pools[h].submit(task,s,h)]=(h,s)
            if i<11:time.sleep(.45)
        for f in cf.as_completed(futures):
            if f.exception():print('FAILED',futures[f],repr(f.exception()),flush=True)
        update()
        print('FINAL',read(HERE/'progress.json'),flush=True)
    finally:
        for pool in pools.values():pool.shutdown()
        tunnel.stdin.close()
        tunnel.wait(30)
if __name__=='__main__':run()
