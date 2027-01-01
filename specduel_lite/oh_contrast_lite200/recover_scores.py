"""Restore only uncollected, frozen slots using the original SDK grading code.

The legacy scorer deliberately retains a structured 'execution_failed:' response
as a certificate failure. Fail closed for incomplete results, uncovered data or
anything else tagged infra_error. Never change a metric or choose a candidate.
"""
import base64
import concurrent.futures as cf
import gzip
import json
import re
import shlex
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from scope import ROOT, SDK, selected, save, sha, read
from launch import SHARED, OUT, FINAL, snapshot_arms, stamps, exclusive
from fleet import env, command, STAMP, log
from grade import SCODE
import report

SCORES = ROOT/'scores'
CONTROL = ROOT/'scoring.lock.json'
CHECK = ROOT/'score_recovery'
FACTORY = '__FACTORY_ORACLE_DRIVER_RESULT__'
FIRED = {'assertion','test_exception'}


def protected():
    locked=read(SHARED)
    checks=read(CONTROL)
    assert locked['code']==stamps()
    assert checks['evaluator']==STAMP==locked['grader']
    assert checks['scoring']==sha((ROOT/'grade.py').read_bytes())
    assert checks['frozen']==sha(FINAL.read_bytes())
    sdk=(SDK/'worker_out/run.py').read_text()
    assert "error.startswith('execution_failed:') and 'coverage_save_failed:' not in error" in sdk
    seal=read(FINAL)
    assert len(seal)==200 and set(seal)==set(locked['assignment'])
    return seal


def certificate_failure(result):
    """Same last marker and exact error predicate as the locked SDK scorer."""
    if result['kind']!='infra_error':return False
    for line in reversed((result.get('proof_output') or '').splitlines()):
        if not line.startswith(FACTORY):continue
        try:body=json.loads(line[len(FACTORY):])
        except json.JSONDecodeError:return False
        if not isinstance(body,dict):return False
        error=body.get('error') or ''
        return isinstance(error,str) and error.startswith('execution_failed:') and 'coverage_save_failed:' not in error
    return False


def repeated_process_exit(k,doc):
    """Strict audit of a test that stopped the runner before the JSON marker.

    Never promote a raw error to a test rejection, or accept a lone transport error.
    """
    if doc['kind']!='infra_error' or doc.get('error') or doc.get('exit_code')!=2:
        return False
    output=(doc.get('proof_output') or '').strip()
    if not output or FACTORY in output or 'usage: ' not in output or ': error: ' not in output.splitlines()[-1]:
        return False
    fields=('instance_id','spec_id','model','baseline','target_state','control_spec_id','error','kind','exit_code','triggered')
    for src in (CHECK/k).glob('*/raw_records.json'):
        copies=[r for path,r in read(src).items() if '.infra' in path and
                all(r.get(f)==doc.get(f) for f in fields) and
                (r.get('proof_output') or '').strip().splitlines()[-1:]==output.splitlines()[-1:]]
        if len(copies)==3 and doc in copies:
            return True
    return False


def check_slot(k, item, archive, where):
    lock=read(where/'lock.json')
    assert lock['sha']==archive and lock['stamp']==STAMP
    assert set(lock['metrics'])==set(archive)
    assert len(lock['labels'])==len(set(archive.values()))
    assert set(lock['labels'].values())==set(archive.values())
    profile=Counter(slots=1)
    failures=[]
    for name,digest in lock['labels'].items():
        prefix,_,letter=name.rpartition('_')
        base=(where/('batch'+prefix) if prefix else where)/'official'/k[0]/'outputs'
        stages=[a for a,h in archive.items() if h==digest]
        m=read(base/letter/'metrics.json')[item['slots'][k[0]]]
        assert all(m==lock['metrics'][a] and lock['locations'][a]==['eval',letter] for a in stages)
        cert,=read(base/letter/'frozen.json')
        assert cert['instance_id']==item['instance']
        docs=[read(p) for p in sorted((base/'unique/proof_results'/(letter+'_gpt-6-luna')).glob('*.json'))]
        profile['unique']+=1
        if m['missing']:
            assert not cert['certificates'] and not docs and digest==sha('') and not m['faith']
            profile['missing']+=1
            continue
        assert sha(cert['certificates'][item['spec']]['code'])==digest
        for r in docs:
            assert (r['instance_id'],r['spec_id'],r['baseline'])==(item['instance'],item['spec'],letter)
            if r['kind']=='infra_error':
                marker=certificate_failure(r)
                assert marker or repeated_process_exit(k,r), ('unconfirmed infrastructure error',k,name,r.get('error'))
                failures.append(dict(key=k,sha=digest,stage=stages,target=r['target_state'],control=r.get('control_spec_id'),
                                     official_kind=r['kind'],official_broken=m['broken'],official_faith=m['faith']))
                profile['structured_factory_errors' if marker else 'repeated_process_exit']+=1
            profile[r['target_state']]+=1
        gold,=[r['kind'] for r in docs if r['target_state']=='gold']
        mutant,=[r['kind'] for r in docs if r['target_state']=='mutant']
        controls=[r['kind'] for r in docs if r['target_state']=='control']
        assert (gold,mutant)==(m['gold_kind'],m['mutant_kind'])
        assert 0<=len(controls)<=3 and len(controls)+2==len(docs)
        assert sorted(controls)==sorted(m['controls'])
        assert m['cross']==any(c in FIRED for c in controls)
        assert bool(m['faith'])==(bool(m['valid']) and not m['cross'])
        if m['valid']:assert not m['broken'] and gold=='passed' and mutant in FIRED
        if m['broken']:assert not m['faith']
        if gold=='infra_error':assert m['broken']
        if mutant=='infra_error':assert not m['valid']
        profile['evaluated']+=1
    return profile,failures


def pending():
    logged=(ROOT/'full.log').read_text(errors='replace')
    exhausted={m.group(1) for m in re.finditer(r' UTC ERROR ([GM]\d+) ',logged)}
    return sorted(k for k in exhausted if not (SCORES/k/'lock.json').exists())


def rerun(k, where, item, archive, host):
    result=read(OUT/(k+'.json'))
    assert result['batch']==sha(SHARED.read_bytes())
    assert result['slot']==item['slots'][k[0]] and result['req']==item['requirement_sha']
    codes=snapshot_arms(result)
    assert {a:sha(t) for a,t in codes.items()}==archive
    assert len(set(archive.values()))<=26
    payload=dict(slot=result['slot'],stamp=STAMP,code=codes,sha=archive,req=result['req'])
    # The exact existing SCODE calls score.grade in its original, hash-checked environment.
    # Collect retained driver logs only if the SDK cannot form its official aggregate.
    diag="""try:
        score.grade(s,'eval',job['sha'])
    except Exception:
        context=p.OUT/s/'eval'
        partial={str(f.relative_to(context)):read(f) for f in context.rglob('*') if f.is_file()
                 and ('proof_results' in f.parts or f.name=='frozen.json') and (f.name.endswith('.json') or '.infra' in f.name)}
        print('PARTIAL '+base64.b64encode(gzip.compress(json.dumps(partial).encode())).decode(),flush=True)
        for f in sorted((p.OUT/s/'eval').rglob('*.infra*')):
            rec=read(f)
            print('DIAGNOSTIC',f.name,rec.get('kind'),str(rec.get('error'))[:120],str(rec.get('proof_output'))[-250:],flush=True)
        raise"""
    assert SCODE.count("score.grade(s,'eval',job['sha'])")==1
    script=SCODE.replace("score.grade(s,'eval',job['sha'])",diag)
    py,wd=env(host,grade=True)
    log('recovering locked grades',k,host)
    p=subprocess.run(command(host,f'cd {wd} && {py} -Bu -c '+shlex.quote(script)),
                     input=json.dumps(payload,ensure_ascii=False).encode(),capture_output=True,timeout=2400)
    if p.returncode:
        for blob in p.stdout.splitlines():
            if blob.startswith(b'PARTIAL '):
                partial=json.loads(gzip.decompress(base64.b64decode(blob[8:])))
                save(where/'raw_records.json',partial,True)
        details=[row[:580] for row in p.stdout.decode(errors='replace').splitlines() if row.startswith('DIAGNOSTIC')]
        save(where/'incomplete.json',dict(host=host,stderr=p.stderr.decode(errors='replace')[-1150:],details=details),True)
        raise RuntimeError((k,p.returncode,p.stderr.decode(errors='replace')[-330:],len(details)))
    encoded,=[s[7:] for s in p.stdout.splitlines() if s.startswith(b'SCORED ')]
    data=json.loads(gzip.decompress(base64.b64decode(encoded)))
    lock=data.pop('lock.json')
    assert lock['sha']==archive
    for name,doc in data.items():
        assert name.startswith('official/') and '..' not in name.split('/')
        save(where/name,doc,True)
    save(where/'lock.json',dict(lock,stamp=STAMP,host=host),True)
    meta,failures=check_slot(k,item,archive,where)
    save(where/'validation.json',dict(count=meta,structured=failures,code=sha(Path(__file__).read_bytes())),True)
    assert not (SCORES/k/'lock.json').exists()
    for filename in sorted((where/'official').rglob('*.json')):
        save(SCORES/k/filename.relative_to(where),read(filename),True)
    save(SCORES/k/'lock.json',read(where/'lock.json'),True)
    log('verified original SDK proof',k,dict(meta))


def recover():
    with exclusive('missing-official'):
        archive=protected()
        by_pair={p['pair']:p for p in selected()}
        to_run=pending()
        if not to_run:
            print('No exhausted unlocked slots');return
        fails=[]
        with cf.ThreadPoolExecutor(max_workers=4) as pool:
            work={}
            for k in to_run:
                req=by_pair[k[1:]]
                assert len(list((SCORES/k).glob('error_*.json')))>=3
                last=list((CHECK/k).glob('*/incomplete.json'))
                host='4x3090' if len(last)%2==0 else 'local'
                target=CHECK/k/str(time.time_ns())
                work[pool.submit(rerun,k,target,req,archive[k],host)]=k
            for fut in cf.as_completed(work):
                try:fut.result()
                except Exception as e:
                    log('pending verification',work[fut],repr(e)[:420]);fails.append(work[fut])
        if fails:raise RuntimeError(fails)


def verify_all():
    archive=protected()
    info=Counter()
    failures=[]
    for pair in selected():
        for side in 'GM':
            k=side+pair['pair']
            a,b=check_slot(k,pair,archive[k],SCORES/k)
            info.update(a)
            failures.extend(b)
    assert info['slots']==200 and info['evaluated']==info['gold']==info['mutant']
    assert info['unique']==sum(len(set(v.values())) for v in archive.values())
    assert info['evaluated']+info['missing']==info['unique']
    source=sha(Path(__file__).read_bytes())
    # Keep this second audit distinct if the original validator finished without exceptions.
    data=dict(info,verifier=source,recovered=sorted(p.parent.parent.name for p in CHECK.glob('*/*/validation.json')),
              original_metrics_unchanged=True,episodes=failures)
    save(ROOT/'recovery_audit.json',data,True)
    if not (ROOT/'integrity.json').exists():
        save(ROOT/'integrity.json',dict(info,verifier='recover_scores.py',details='recovery_audit.json'),True)
    report.update()
    print(info)

if __name__=='__main__':
    if sys.argv[1:]==['--recover']:recover()
    elif sys.argv[1:]==['--final']:verify_all()
    else:print('Missing after three collector attempts:', pending())
