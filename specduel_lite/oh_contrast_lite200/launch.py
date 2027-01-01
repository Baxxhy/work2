"""One production batch. A reconnect fetches the same worker, never another model trajectory."""
import concurrent.futures as cf
from collections import Counter
import contextlib, gzip, base64, json, time, os, fcntl, subprocess, traceback
from pathlib import Path
from fleet import preflight, HOSTS, files, log, command, tunnel, STAMP, env
from scope import ROOT, LAB, BENCH, SAMPLE, canon, save, sha, read, tasks, selected

CAPACITY={'local':12,'4x3090':30,'qmx':9}
SHARED=ROOT/'batch.lock.json'
OUT=ROOT/'out'
FINAL=ROOT/'frozen.json'
SMOKE=ROOT/'technical'
CHECK=ROOT/'acceptance.json'
JOURNALS=ROOT/'journals'
NATIVE=LAB/'native_sdk_lite100/cases.csv'
EXPECTED='46aae3d7d5c09006955aea8ddb31e9f58f7cb53fd72071a993665ac09a27ee75'

@contextlib.contextmanager
def exclusive(name):
    with (ROOT/(name+'.mutex')).open('a') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def stamps():
    src=files()
    for k in ('attest','scope','launch','fleet','grade','proofs','report','smoke','test_openhands','test_protocol','verify'):
        src[k+'.py']=(ROOT/(k+'.py')).read_bytes()
    for key,blob in src.items():
        if key.endswith('.py'):compile(blob,key,'exec')
    return {n:sha(data) for n,data in src.items()}

def assign(meta,jobs):
    ready={k:[h for h in HOSTS if j['image'][1] in meta[h]['images']] for k,j in jobs.items()}
    assert len(ready)==200 and all(ready.values())
    n=Counter()
    out={}
    for k in sorted(jobs,key=lambda k:(len(ready[k]),sha('assign'+k))):
        h=min(ready[k],key=lambda h:((n[h]+1)/CAPACITY[h],n[h,k[0]],sha(h+k)))
        n[h]+=1
        n[h,k[0]]+=1
        out[k]=h
    assert set(out.values())==set(HOSTS)
    return out

def manifest(meta,jobs):
    assert sha(NATIVE.read_bytes())==EXPECTED
    tests=read(CHECK)
    code=stamps()
    assert tests['passed'] and tests['locked']==code
    demos=read(SMOKE/'ok.json')
    assert set(demos['success'])==set(HOSTS)
    replay=read(SMOKE/'offline_replay.json')
    assert replay['batch']==demos['batch'] and replay['code']==code
    assert replay['models']==0 and set(replay['exercises'])==set(HOSTS)
    assert all(v['checked'] and v['replayed']>0 for v in replay['exercises'].values())
    runtime={h:{k:m[k] for k in ('model','version','effort','driver','guide','oh')} for h,m in meta.items()}
    assert len({canon(v) for v in runtime.values()})==1
    return dict(runtime=runtime,capacity=CAPACITY,assignment=assign(meta,jobs),code=code,
                job_hash={k:sha(canon(j)) for k,j in jobs.items()},sample=sha(SAMPLE.read_bytes()),
                grader=STAMP,baseline=EXPECTED,steps=80,revisions=2,plan=sha((ROOT/'PLAN.md').read_bytes()),
                live_smoke=sha((SMOKE/'ok.json').read_bytes()),replay=sha((SMOKE/'offline_replay.json').read_bytes()),
                method='one OpenHands trajectory per Lite checkout, no replacement sampling')

def snapshot_arms(rec):
    assert len(rec['rounds'])<=2
    stages=rec['stages']
    assert stages['final']==stages['T2']
    assert all(sha(c)==h for h,c in rec['codes'].items())
    assert set(rec['history'])==set(rec['codes'])
    order=['final','T0','T1','T2']+sorted(k for k in stages if k.startswith('U'))
    arms={k:rec['codes'][stages[k]] for k in order}
    arms.update({f'F{i:02d}':rec['codes'][h] for i,h in enumerate(rec['history'])})
    return arms

def collect(h,prefix,job,folder):
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/'end.json').is_file():
        r=read(folder/'end.json')
        assert (r['batch'],r['slot'],r['host'])==(job['batch'],job['slot'],h)
        assert r['trace_hash']==sha((folder/'trace.jsonl').read_bytes())
        return r
    with (folder/'transport.log').open('ab') as errors:
        with subprocess.Popen(command(h,prefix+'execute.py fetch'),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=errors) as proc:
            proc.stdin.write(canon(job).encode())
            proc.stdin.close()
            completed=False
            for row in proc.stdout:
                if row.startswith(b'PROGRESS '):
                    save(folder/'progress.json',json.loads(row[9:]))
                elif row.startswith(b'FILE '):
                    _,raw,data=row.rstrip().split(b' ',2)
                    assert raw in [b'trace.jsonl',b'end.json',b'run.log']
                    full=gzip.decompress(base64.b64decode(data))
                    path=folder/raw.decode()
                    if path.exists():assert full==path.read_bytes()
                    else:
                        tmp=path.with_suffix('.incomplete')
                        tmp.write_bytes(full);tmp.replace(path)
                elif row.strip()==b'DONE':completed=True
            if proc.wait() or not completed:
                raise RuntimeError((folder/'transport.log').read_text(errors='replace')[-1300:])
    return collect(h,prefix,job,folder)

def process(h,prefix,key,job,batch):
    dst=OUT/(key+'.json')
    if dst.exists():
        z=read(dst)
        assert z['slot']==job['slot'] and z['batch']==batch
        return z
    log('start',key,h)
    for n in range(4):
        try:
            r=collect(h,prefix,{**job,'batch':batch},JOURNALS/key)
            assert r['req']==sha(job['requirement'])
            snapshot_arms(r)
            save(dst,r,True)
            log('sealed',key,h,'steps',r['steps'],'snapshots',len(r['history']),'checked',r['challenges'],'rounds',len(r['rounds']),'error',r['error'][:230])
            return r
        except Exception as e:
            log('collector',key,h,repr(e)[:440])
            if n>=3:raise
            time.sleep(6*(1+n))

def freeze(jobs,shared):
    assert stamps()==shared['code']
    assert set(p.stem for p in OUT.glob('*.json'))==set(jobs)
    frozen={}
    for k,j in jobs.items():
        r=read(OUT/(k+'.json'))
        assert r['slot']==j['slot'] and r['batch']==sha(SHARED.read_bytes())
        assert r['trace_hash']==sha((JOURNALS/k/'trace.jsonl').read_bytes())
        frozen[k]={a:sha(c) for a,c in snapshot_arms(r).items()}
    save(FINAL,frozen,True)
    log('BARRIER all frozen',len(frozen),'unique drafts',sum(len(set(v.values())) for v in frozen.values()))

def generate():
    with exclusive('generation'):
        jobs=tasks()
        prefix,meta=preflight()
        shared=manifest(meta,jobs)
        save(SHARED,shared,True)
        batch=sha(SHARED.read_bytes())
        where=shared['assignment']
        log('one locked batch',batch,'allocation',dict(Counter(where.values())),'capacity',CAPACITY)
        with tunnel(True),contextlib.ExitStack() as stack:
            pools={h:stack.enter_context(cf.ThreadPoolExecutor(CAPACITY[h])) for h in HOSTS}
            work={}
            for k in sorted(jobs,key=lambda k:sha(batch+k)):
                h=where[k]
                work[pools[h].submit(process,h,prefix[h],k,jobs[k],batch)]=k
            lost=[]
            for n,f in enumerate(cf.as_completed(work),1):
                try:f.result()
                except Exception:
                    lost.append(work[f])
                    log('collection failed',work[f],traceback.format_exc()[-640:])
                if n%5==0:
                    log('collected',n,'unavailable',len(lost))
                    progress()
            if lost:raise RuntimeError(lost)
        freeze(jobs,shared)

def progress():
    try:
        import report
        report.update()
    except Exception as e:
        log('progress report error',str(e)[:300])

def main():
    if not FINAL.exists():generate()
    import grade, proofs, report
    grade.main()
    proof=proofs.check()
    save(ROOT/'integrity.json',proof,True)
    report.update()
    log('DONE',proof)

if __name__=='__main__':main()
