"""Use the native SDK experiment's exact scoring program, in new temporary workspaces."""
import subprocess, base64, gzip, shlex, json, contextlib, time
import concurrent.futures as cf
from pathlib import Path
from fleet import HOSTS, STAMP, log, env, command
from scope import ROOT, read, sha, save, tasks, canon
from launch import snapshot_arms, OUT, FINAL, SHARED, exclusive
CAPACITY={'local':6,'qmx':12,'4x3090':12}
SCODE="""import sys,json,tempfile,base64,gzip
from pathlib import Path
sys.argv=['node.py','standalone_sdk']
from node import p, root, settings, sha, harness, read, save
import score
job=json.load(sys.stdin)
s=job['slot']
assert s in p.slots and job['stamp']==settings['stamp']
assert {a:sha(src) for a,src in job['code'].items()}==job['sha']
assert p.sha(p.dispatch[s]['requirement'])==job['req']
with tempfile.TemporaryDirectory(prefix='sg-roles-score-') as td:
    p.OUT=harness.HERE=Path(td)
    for a,src in job['code'].items():save(p.OUT/s/a/'lock.json',{'code':src})
    score.grade(s,'eval',job['sha'])
    dest=p.OUT/s/'eval'
    docs={str(f.relative_to(dest)):read(f) for f in dest.rglob('*.json') if f.name in ('metrics.json','frozen.json','lock.json') or 'proof_results' in f.parts}
    print('SCORED '+base64.b64encode(gzip.compress(json.dumps(docs).encode())).decode())"""

def evaluate(k,item,hashes,host):
    result=read(OUT/(k+'.json'))
    assert result['slot']==item['slot'] and result['batch']==sha(SHARED.read_bytes())
    codes=snapshot_arms(result)
    assert {a:sha(s) for a,s in codes.items()}==hashes
    p=ROOT/'scores'/k
    if (p/'lock.json').exists():
        assert read(p/'lock.json')['sha']==hashes
        return
    chunks={}
    groups={}
    for a,c in codes.items():
        digest=hashes[a]
        owner=groups.setdefault(digest,len(groups)//26)
        chunks.setdefault(owner,{})[a]=c
    combined=dict(sha=hashes,labels={},metrics={},locations={})
    for group,chunk in chunks.items():
        this={a:hashes[a] for a in chunk}
        base=p if group==0 else p/('batch'+str(group))
        lock=score_chunk(item,this,host,chunk,base)
        for letter,digest in lock['labels'].items():
            tag=str(group)+'_'+letter if group else letter
            combined['labels'][tag]=digest
        combined['metrics'].update(lock['metrics'])
        combined['locations'].update(lock['locations'])
    save(p/'lock.json',dict(combined,stamp=STAMP,host=host),True)
    log(k,host,'scored',len(combined['labels']),'unique tests')

def score_chunk(item,hashes,host,codes,p):
    cmd_py,workdir=env(host,grade=True)
    cmd=f'cd {workdir} && {cmd_py} -Bu -c '+shlex.quote(SCODE)
    payload=dict(slot=item['slot'],stamp=STAMP,code=codes,sha=hashes,req=sha(item['requirement']))
    proc=subprocess.run(command(host,cmd),input=json.dumps(payload,ensure_ascii=False).encode(),capture_output=True,timeout=2400)
    if proc.returncode:
        raise RuntimeError((proc.returncode,proc.stderr.decode(errors='replace')[-900:],proc.stdout.decode(errors='replace')[-400:]))
    encoded,=[line[7:] for line in proc.stdout.splitlines() if line.startswith(b'SCORED ')]
    data=json.loads(gzip.decompress(base64.b64decode(encoded)))
    lock=data.pop('lock.json')
    assert lock['sha']==hashes and set(lock['metrics'])==set(codes)
    for a,m in lock['metrics'].items():
        assert bool(m['missing'])==(not codes[a])
        if 'infra_error' in str([m['gold_kind'],m['mutant_kind'],m['controls']]).lower():
            raise RuntimeError('grader infrastructure '+str(m)[:420])
    for name,doc in data.items():
        assert name.startswith('official/') and '..' not in name.split('/')
        save(p/name,doc)
    return lock

def score(k,job,hashes):
    host=read(OUT/(k+'.json'))['host']
    for attempt in range(3):
        try:
            evaluate(k,job,hashes,host)
            return
        except Exception as exc:
            msg=repr(exc)[:1150]
            log(k,host,'scoring exception',msg)
            save(ROOT/'scores'/k/('error_%d.json'%time.time_ns()),dict(host=host,reason=msg))
            if attempt==2:raise
            host='local' if host=='4x3090' else '4x3090'
            time.sleep(2)

def main():
    with exclusive('scoring'):
        tasks_by_key=tasks()
        frozen=read(FINAL)
        assert set(frozen)==set(tasks_by_key)
        assert read(SHARED)['grader']==STAMP
        for k,hashes in frozen.items():
            r=read(OUT/(k+'.json'))
            assert {a:sha(s) for a,s in snapshot_arms(r).items()}==hashes
        save(ROOT/'scoring.lock.json',dict(frozen=sha(FINAL.read_bytes()),evaluator=STAMP,
                scoring=sha(Path(__file__).read_bytes()),capacity=CAPACITY),True)
        assigned=read(SHARED)['assignment']
        with contextlib.ExitStack() as stack:
            pools={h:stack.enter_context(cf.ThreadPoolExecutor(CAPACITY[h])) for h in HOSTS}
            futures={pools[assigned[k]].submit(score,k,tasks_by_key[k],frozen[k]):k for k in sorted(frozen,key=lambda x:sha('score-'+x))}
            failures=[]
            for i,f in enumerate(cf.as_completed(futures),1):
                try:f.result()
                except Exception as exc:
                    failures.append(futures[f])
                    log('ERROR',futures[f],repr(exc)[:360])
                if i%5==0 or i==1:
                    from launch import progress
                    progress()
                    log('scored',i,'/',len(frozen),'errors',len(failures))
            if failures:raise RuntimeError(failures)
        log('All scored',len(frozen))
if __name__=='__main__':
    main()
