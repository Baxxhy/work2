"""Invoke the pinned official stages 4 and 5 on the exact retained stage-3 files.

Only applies if the SDK's retry wrapper retired three identical process exits
before it could run aggregation. Reproduces the SDK metric assertions verbatim.
It never re-executes the generated test, changes an exit kind or generates code.
"""
import json
import subprocess
import time
from pathlib import Path
from recover_scores import (CHECK, SHARED, SCORES, OUT, STAMP, ROOT, read, sha, save, selected,
    exclusive, snapshot_arms, protected, pending, check_slot, env, repeated_process_exit, certificate_failure)

AGGREGATION = r"""
import sys,json,tempfile
from pathlib import Path
sys.argv=['node.py','standalone_sdk']
from node import p,settings,harness
from eval_pipeline.models import (BaselineResult, ProofExecResult, TARGET_STATE_CONTROL,
                                   SEMANTIC_FAILURE_KINDS)
from eval_pipeline.stages.stage3_proof_execution import select_control_mutants
job=json.load(sys.stdin)
s=job['slot']
assert job['stamp']==settings['stamp'] and s in p.slots
assert job['req']==p.sha(p.dispatch[s]['requirement'])
with tempfile.TemporaryDirectory(prefix='sg-proof-only-') as td:
    p.OUT=harness.HERE=Path(td)
    h,_,_=p.setup_modules()
    tags=''.join(sorted(job['proofs']))
    cfg,loader,tasks,runner=h.setup([s],job['side'],s+'/eval/official',arms=tags,jobs=2)
    assert cfg.container_isolation=='arm' and cfg.control_arm_k==3
    metrics={}
    for tag in tags:
        cert=job['certs'][tag]
        br=h.r.result(job['iid'],job['sid'],tag,cert[0]['certificates'][job['sid']]['code'])
        assert br.to_dict()==cert[0]
        raw=job['proofs'][tag]
        proofs=[ProofExecResult.from_dict(v) for v in raw]
        assert all(pr.kind==v['kind'] and pr.exit_code==v['exit_code'] and
                   pr.target_state==v['target_state'] and pr.proof_output==v['proof_output'] and
                   pr.baseline==tag and pr.model==br.model and pr.spec_id==job['sid']
                   and pr.instance_id==job['iid'] for pr,v in zip(proofs,raw))
        task,=[t for t in tasks if t.instance_id==job['iid'] and any(ss.spec_id==job['sid'] for ss in t.surviving_specs)]
        ctrl=[pr for pr in proofs if pr.target_state==TARGET_STATE_CONTROL]
        selected=select_control_mutants(job['sid'],task.surviving_specs,cfg.control_arm_k)
        assert len(proofs)==2+len(ctrl) and len(ctrl)==len(selected)
        assert {getattr(x,'spec_id',x) for x in selected}=={p.control_spec_id for p in ctrl}
        cfg.output_dir=h.r.output/tag
        cfg.output_dir.mkdir(exist_ok=True,parents=True)
        cfg.baselines=[h.r.BaselineConfig(tag,h.r.MODEL,'codex',h.r.VERSION)]
        diffs=h.r.DifferentialAnalyzer(cfg).analyze(tasks,[br],proofs)
        summary=h.r.MetricsReporter(cfg).compute_and_save(tasks,[br],diffs,proof_results=proofs)
        outcome=next(d.per_spec[job['sid']] for d in diffs if d.instance_id==job['iid'])
        cross=any(pr.kind in SEMANTIC_FAILURE_KINDS for pr in ctrl)
        row=dict(detect=outcome.missed is False,gold=bool(outcome.gold_firing),cross=cross,
                 valid=bool(outcome.valid_cert),faith=bool(outcome.valid_cert) and not cross,
                 broken=bool(outcome.cert_broken),missing=not outcome.has_certificate,
                 gold_kind=outcome.gold_kind,mutant_kind=outcome.mutant_kind,controls=[pr.kind for pr in ctrl])
        for k,name in zip(('detect','gold','cross','valid','faith'),('detected','gold_firings','cross_firings','valid','sound')):
            assert int(row[k])==summary['counts'][name]
        metrics[tag]=row
    print('METRICS '+json.dumps(metrics))
"""


def complete(k, record, archive, item):
    receipt = read(OUT/(k+'.json'))
    assert receipt['batch']==sha(SHARED.read_bytes()) and receipt['req']==item['requirement_sha']
    assert {n:sha(t) for n,t in snapshot_arms(receipt).items()}==archive
    raw=read(record)
    groups={}
    certs={}
    for name,doc in sorted(raw.items()):
        assert name.startswith('official/'+k[0]+'/outputs/') and '..' not in name.split('/')
        if name.endswith('/frozen.json'):
            tag=name.split('/')[-2]
            assert tag not in certs and len(doc)==1 and doc[0]['instance_id']==item['instance']
            certs[tag]=doc
        elif '/proof_results/' in name:
            key=doc['baseline'], doc['target_state'], doc.get('control_spec_id')
            groups.setdefault(key,[]).append((name,doc))
    labels={a:sha(v[0]['certificates'][item['spec']]['code']) for a,v in certs.items()}
    assert len(labels)==len(set(archive.values())) and set(labels.values())==set(archive.values())
    chosen={}; proofs={a:[] for a in labels}
    retired=0
    for (tag,state,cid),group in groups.items():
        path,doc=group[0]
        if '.infra' in path:
            assert len(group)==3 and all(repeated_process_exit(k,r) for n,r in group)
            retired+=1
            path=path.rsplit('.infra',1)[0]+'.json'
        else:
            assert len(group)==1 and (doc['kind']!='infra_error' or certificate_failure(doc))
        assert path not in chosen
        chosen[path]=doc
        proofs[tag].append(doc)
    assert retired and all(len(v)>=2 for v in proofs.values())
    job=dict(slot=receipt['slot'],req=receipt['req'],stamp=STAMP,iid=item['instance'],
             side=k[0],sid=item['spec'],certs=certs,proofs=proofs)
    py,wd=env('local',grade=True)
    proc=subprocess.run([py,'-B','-c',AGGREGATION],cwd=wd,input=json.dumps(job).encode(),
                        capture_output=True,timeout=180)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode(errors='replace')[-1000:])
    parsed,=[json.loads(x[8:]) for x in proc.stdout.splitlines() if x.startswith(b'METRICS ')]
    lookup={h:a for a,h in labels.items()}
    lock=dict(stamp=STAMP,host='local',sha=archive,labels=labels,
              metrics={a:parsed[lookup[h]] for a,h in archive.items()},
              locations={a:['eval',lookup[h]] for a,h in archive.items()},
              mode='official stages 4-5 from unmodified stored stage-3 results',evidence=sha(record.read_bytes()))
    validation=CHECK/k/str(time.time_ns())
    for tag in certs:
        sub=validation/'official'/k[0]/'outputs'/tag
        save(sub/'frozen.json',certs[tag],True)
        save(sub/'metrics.json',{receipt['slot']:parsed[tag]},True)
    for name,doc in chosen.items():save(validation/name,doc,True)
    save(validation/'lock.json',lock,True)
    info,notes=check_slot(k,item,archive,validation)
    save(validation/'validation.json',dict(count=info,structured=notes,source=sha(record.read_bytes()),
                                         code=sha(Path(__file__).read_bytes())),True)
    assert not (SCORES/k/'lock.json').exists()
    for path in (validation/'official').rglob('*.json'):
        save(SCORES/k/path.relative_to(validation),read(path),True)
    save(SCORES/k/'lock.json',lock,True)
    print(k,dict(info),'retired records',retired,'officially broken tags',[a for a,m in parsed.items() if m['broken']])


if __name__=='__main__':
    with exclusive('missing-official'):
        archive=protected()
        pairs={p['pair']:p for p in selected()}
        for k in pending():
            records=sorted((CHECK/k).glob('*/raw_records.json'))
            if records:complete(k,records[0],archive[k],pairs[k[1:]])
