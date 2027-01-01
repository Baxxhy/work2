"""Use Lite's exact collector and score_chunk, one attempt per trajectory."""
import concurrent.futures as cf
import os, sys, time, threading
from scope import ROOT, LAB, SAMPLE, read, save, canon, sha, selected, tasks
from fleet import HOSTS, STAMP, preflight, tunnel, log
from launch import collect, stamps, CAPACITY, snapshot_arms
from grade import score_chunk, CAPACITY as SCORERS

def lock():
    return dict(stamps(),**{k:sha((ROOT/k).read_bytes()) for k in
        ('rite_run.py','rite_report.py','rite_verify.py','test_rite_integration.py','test_rite.py','cases.csv','sample.lock.json')})

def queue(items,capacity,hosts,fn):
    guard=threading.Lock()
    pending=list(items)
    errors=[]
    def lane(host):
        while True:
            with guard:
                key=next((k for k in pending if host in hosts[k]),None)
                if key is None:return
                pending.remove(key)
            try:fn(host,key)
            except Exception as e:
                log('failure',key,str(e)[-550:])
                with guard:errors.append(key)
    with cf.ThreadPoolExecutor(sum(capacity.values())) as pool:
        threads=[pool.submit(lane,h) for i in range(max(capacity.values())) for h in HOSTS if i<capacity[h]]
        for f in threads:f.result()
    if errors or pending:raise RuntimeError((errors,pending))

def main():
    phase=sys.argv[1]
    assert phase in ('smoke','full')
    root=ROOT.parents[1]/os.environ['RITE_DIR']
    path=root/phase
    path.mkdir(parents=True,exist_ok=True)
    code=lock()
    if phase=='full':assert read(root/'freeze.json')==code
    jobs=tasks([r['pair'] for r in selected()[:5]] if phase=='smoke' else None)
    assert len(jobs)==(10 if phase=='smoke' else 200)
    prefix,meta=preflight()
    keys=[arm+k for k in jobs for arm in 'BC']
    hosts={k:[h for h in HOSTS if jobs[k[1:]]['image'][1] in meta[h]['images']] for k in keys}
    assert all(hosts.values())
    manifest=dict(code=code,grader=STAMP,steps=80,revisions=2,capacity=CAPACITY,
                  jobs={k:sha(canon(j)) for k,j in jobs.items()},phase=phase,run=root.name)
    save(path/'batch.json',manifest,True)
    batch=sha(canon(manifest))
    save(path/'fleet.json',meta)
    def gen(h,key):
        job=jobs[key[1:]]
        folder=path/'journals'/key
        if (folder/'host.json').exists():h=read(folder/'host.json')
        save(folder/'host.json',h,True)
        log('start',key,h)
        for i in range(4):
            try:
                r=collect(h,prefix[h],dict(job,batch=batch,arm=key[0]),folder)
                break
            except Exception as e:
                log('reconnect',key,h,str(e)[-350:])
                if i==3:raise
                time.sleep(4*(i+1))
        assert r['req']==sha(job['requirement']) and r['steps']<=80
        snapshot_arms(r)
        log('sealed',key,h,r['steps'],r['error'][:100])
    with tunnel(True):queue(keys,CAPACITY,hosts,gen)
    assert code==lock()
    def codes(k):
        out={}
        for arm in 'BC':
            record=read(path/'journals'/(arm+k)/'end.json')
            assert record['batch']==batch
            assert record['trace_hash']==sha((path/'journals'/(arm+k)/'trace.jsonl').read_bytes())
            for name,src in snapshot_arms(record).items():
                if name.startswith(('T','U')):out[arm+name]=src
        return out
    hashes={k:{a:sha(src) for a,src in codes(k).items()} for k in jobs}
    save(path/'frozen.json',hashes,True)
    log('all frozen',len(keys))
    def grade(h,k):
        dest=path/'scores'/k
        if not (dest/'lock.json').exists():
            for i in range(3):
                try:
                    result=score_chunk(jobs[k],hashes[k],h,codes(k),dest)
                    save(dest/'lock.json',result,True)
                    break
                except Exception as exc:
                    log('score retry',h,k,str(exc)[-250:])
                    if i==2:raise
                    h=next(x for x in hosts['B'+k] if x!=h)
        assert read(dest/'lock.json')['sha']==hashes[k]
        log('scored',k,h)
    queue(jobs,SCORERS,{k:hosts['B'+k] for k in jobs},grade)
    from rite_verify import verify
    verify(path)
    log('DONE',phase)

if __name__=='__main__':main()
