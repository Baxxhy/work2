"""Check each unique certificate against its frozen executable and official proof records."""
from collections import Counter
from scope import ROOT,read,sha,selected
def check_slot(path,key,pair,submitted):
    lock=read(path/'lock.json')
    assert lock['sha']==submitted
    assert len(lock['labels'])==len(set(submitted.values()))
    assert set(lock['labels'].values())==set(submitted.values())
    d=path/'official'/key[0]/'outputs'
    ok=Counter()
    for tag,digest in lock['labels'].items():
        group,_,letter=tag.rpartition('_')
        d=(path/('batch'+group) if group else path)/'official'/key[0]/'outputs'
        slot=pair['slots'][key[0]]
        cert,=read(d/letter/'frozen.json')
        assert cert['instance_id']==pair['instance']
        m=read(d/letter/'metrics.json')[slot]
        arms=[a for a,h in submitted.items() if h==digest]
        assert all(lock['metrics'][a]==m and lock['locations'][a]==['eval',letter] for a in arms)
        docs=[read(p) for p in sorted((d/'unique'/'proof_results'/(letter+'_gpt-6-luna')).glob('*.json'))]
        ok['unique']+=1
        if m['missing']:
            assert not docs and not cert['certificates'] and digest==sha('')
            ok['missing']+=1
            continue
        assert digest==sha(cert['certificates'][pair['spec']]['code'])
        for r in docs:
            assert (r['instance_id'],r['spec_id'],r['baseline'])==(pair['instance'],pair['spec'],letter)
            assert 'infra_error' not in str(r['kind'])
            ok[r['target_state']]+=1
        gold,=[e['kind']for e in docs if e['target_state']=='gold']
        mutant,=[e['kind']for e in docs if e['target_state']=='mutant']
        controls=[e['kind']for e in docs if e['target_state']=='control']
        assert gold==m['gold_kind'] and mutant==m['mutant_kind']
        assert len(docs)==len(controls)+2 and 0<=len(controls)<=3
        assert sorted(controls)==sorted(m['controls'])
        assert bool(m['faith'])==bool(gold=='passed' and mutant=='assertion' and all(v=='passed' for v in controls))
        ok['evaluated']+=1
    return ok
def check(directory=ROOT,partial=False):
    seal=read(directory/'frozen.json')
    summary=Counter()
    for pair in selected():
        for side in 'GM':
            k=side+pair['pair']
            base=directory/'scores'/k
            if partial and not (base/'lock.json').exists():continue
            summary.update(check_slot(base,k,pair,seal[k]))
            summary['slots']+=1
    if not partial:assert summary['slots']==200
    assert summary['gold']==summary['mutant']==summary['evaluated']
    assert summary['unique']==summary['evaluated']+summary['missing']
    return dict(summary)
if __name__=='__main__':
    print(check())
