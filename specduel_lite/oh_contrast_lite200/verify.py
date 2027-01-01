"""Static checks, isolated component replay, native OpenHands model-double and ledger verification."""
import os,subprocess,ast,sys,re,time
from scope import ROOT, LAB, SAMPLE, read, sha, tasks, save, BENCH
from launch import stamps,CHECK,SHARED,assign,snapshot_arms
from fleet import files
from report import history

def run():
    assert not SHARED.exists()
    before=stamps()
    worker=files()
    assert len([n for n in worker if n.startswith('roles/')])==10
    for k,v in worker.items():
        text=v.decode()
        for term in (r'code_mapping',r'\b[GM]\d{3}\b',r'cases\.csv',r'proof_results',r'full_set\.jsonl',r'gold_patch_path'):
            assert not re.search(term,text),(k,term)
        if k.endswith('.py'):
            tree=ast.parse(text)
            for n in ast.walk(tree):
                if isinstance(n,ast.ImportFrom):assert n.module not in ('scope','report','grade','proofs','launch')
    # No official outcomes, patches or handles can enter the role logic.
    for k in ('protocol.py','review.py','transport.py','bridge.py','oh_engine.py'):
        assert not re.search(r"\b(?:sid|iid|side|mutant_patch|gold_patch|slot|code_mapping|bench_score)\b",worker[k].decode()),k
    jobs=tasks()
    assert len(jobs)==200 and len({v['contract'] for v in jobs.values()})==1
    assert set(jobs)==set(history())
    a=assign(read(ROOT/'fleet.info.json'),jobs)
    assert len(a)==200 and len(set(a.values()))==3
    for k in set(v[1:] for v in jobs):
        left,right=jobs['G'+k],jobs['M'+k]
        assert all(left[f]==right[f] for f in ('requirement','category','contract','image','mask','gold'))
    env=dict(os.environ,LITELLM_LOCAL_MODEL_COST_MAP='True',OPENHANDS_SUPPRESS_BANNER='1',DO_NOT_TRACK='1',
             OTEL_SDK_DISABLED='true',LOG_LEVEL='ERROR',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',
             PYTHONPATH=str(LAB/'oh_duel2/deps')+':'+str(LAB/'spec_agent_v11/worker_out'))
    py=BENCH/'.venv/bin/python'
    for name in ('test_protocol','test_openhands'):
        with (ROOT/(name+'.log')).open('wb') as out:
            subprocess.run([str(py),'-Bu',name+'.py'],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT,
                           env=env,timeout=280,check=True)
        print(name,'OK',flush=True)
    assert before==stamps()
    save(CHECK,dict(passed=True,locked=before,pairs=100,at=time.time(),checks=['static','slots','protocol','openhands']))
    print('Static, data scope, official baseline and offline integration verified.')
if __name__=='__main__':run()
