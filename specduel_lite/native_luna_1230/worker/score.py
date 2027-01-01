"""Score exact frozen bytes in an isolated process. Never import during generation."""
from context import p,configure,launch,HERE
from pathlib import Path
import sys,string,time


def inventory(arms):
    records={}
    for s in p.slots:
        d=p.OUT/s
        material={a:p.read(d/a/'lock.json') for a in arms}
        assert len({(v['requirement_sha'],v['contract_sha'],v['image']) for v in material.values()})==1
        row=p.dispatch[s]
        for a,v in material.items():
            assert v['image']==p.images[row['iid']][1]
            assert v['requirement_sha']==p.sha(row['requirement'])
            assert p.sha(v['code'])==v['sha256']
        records[s]={a:v['sha256'] for a,v in material.items()}
    return records


def freeze(arms,stage):
    info=inventory(arms)
    path=p.OUT/(stage+'.json')
    manifest=dict(arms=arms,sha=info,scorer=p.sha(Path(__file__).read_bytes()),data=p.DATA_HASH)
    if not path.exists():p.save(path,manifest)
    assert p.read(path)==manifest
    return info


def grade(s,stage,hashes):
    assert s in p.slots
    folder=p.OUT/s
    codes={a:p.read(folder/a/'lock.json')['code'] for a in hashes}
    metrics={}
    labels={}
    locations={}
    # Same-side exact T0 reuse across the two barriers. Do not mix other tasks.
    if stage=='eval':
        prior=folder/'eval_draft/lock.json'
        if prior.is_file():
            prev=p.read(prior)
            assert prev['sha']['draft']==p.read(p.OUT/'eval_draft.json')['sha'][s]['draft']==hashes['draft']
            metrics[hashes['draft']]=prev['metrics']['draft']
            locations[hashes['draft']]=prev['locations']['draft']
    todo=dict(zip(string.ascii_uppercase,dict.fromkeys(c for c in codes.values() if p.sha(c) not in metrics)))
    if todo:
        h,w,_=p.setup_modules()
        row=p.dispatch[s]
        img,iid=p.images[row['iid']]
        w.mount(img,iid,p.OUT/'dotfiles','triad3-score-'+s)
        cfg,loader,tasks,runner=h.setup([s],row['name'][0],s+'/'+stage+'/official',arms=''.join(todo),jobs=2)
        assert cfg.container_isolation=='arm' and cfg.control_arm_k==3
        matches=[task for task in tasks if task.instance_id==row['iid'] and any(k.spec_id==row['sid'] for k in task.surviving_specs)]
        assert len(matches)==1 and matches[0].image_name==img
        runner._extract_coverage=lambda container:None
        h.r.load=lambda directory,key:todo[key]
        h.r.score(cfg,loader,tasks,runner)
        for k,code in todo.items():
            cert,=p.read(h.r.output/k/'frozen.json')
            assert cert['instance_id']==row['iid']
            if code:assert cert['certificates'][row['sid']]['code']==code
            else:assert not cert['certificates']
            m=p.read(h.r.output/k/'metrics.json')[s]
            assert m['missing']==(not code)
            paths=list((h.r.output/'unique/proof_results'/(k+'_gpt-6-luna')).glob('*.json'))
            assert len(paths)==(2+len(m['controls']) if code else 0)
            for path in paths:
                record=p.read(path)
                assert (record['instance_id'],record['spec_id'],record['baseline'])==(row['iid'],row['sid'],k)
            digest=p.sha(code)
            metrics[digest]=m
            labels[k]=digest
            locations[digest]=[stage,k]
    p.save(folder/stage/'lock.json',dict(sha=hashes,labels=labels,metrics={a:metrics[key] for a,key in hashes.items()},
                                           locations={a:locations[key] for a,key in hashes.items()}))


if __name__=='__main__':
    group,stage=sys.argv[1:3]
    assert stage in ('eval_draft','eval')
    configure(group)
    arms=['draft'] if stage=='eval_draft' else ['draft','final']
    if len(sys.argv)==3:
        timeout=time.monotonic()+2100
        while not all((p.OUT/s/a/'lock.json').is_file() for s in p.slots for a in arms):
            assert time.monotonic()<timeout
            time.sleep(4)
        freeze(arms,stage)
        sys.exit(launch(__file__,group,stage,p.slots,6))
    s=sys.argv[3]
    grade(s,stage,freeze(arms,stage)[s])
