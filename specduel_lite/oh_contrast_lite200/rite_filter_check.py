"""Re-run the mechanical evidence filter on saved judgments without re-generating or rescoring."""
import json,sys
from pathlib import Path
from scope import read,save,canon,sha
from evidence_gate import Bank,probe_fault
from requirement_contract import Contract

def check(path):
    outputs={}
    frozen=read(path/'batch.json')['code']
    for name,h in frozen.items():
        if name in {'evidence_gate.py','test_rite.py'}:continue
        if name=='runtime_lock.json':continue
        assert sha(Path(name).read_bytes())==h,name
    for f in sorted(path.glob('journals/*/end.json')):
        r=read(f)
        data=list(map(json.loads,(f.parent/'trace.jsonl').read_text().splitlines()))
        init,=[x['contract'] for x in data if x['kind']=='invariant']
        answers=[x['result'] for x in data if x['kind']=='role_result' and x['role']=='requirement']
        old={w['id']:w for rows in r['bank'].values() for w in rows}
        fresh=Bank(Contract(canon(init),r['contract']))
        raw=[dict(w) for w in old.values()]
        fresh.add(raw,[dict(v,id=k) for a in answers for k,v in a.items()])
        delta=[]
        for w in raw:
            before=old[w['id']]['adjudication']['label']
            after=w['adjudication']['label']
            if before!=after:
                assert after=='Unknown' and probe_fault(w['observation'])
                delta.append([w['id'],before,after])
            if probe_fault(w['observation']):assert after=='Unknown'
        outputs[f.parent.name]=dict(changes=delta,counts={k:len(v) for k,v in fresh.export().items()})
    assert len(outputs)==20
    save(path.parent/'filter_replay.json',outputs)
    print('Validated',len(outputs),'traces;',sum(len(v['changes']) for v in outputs.values()),'demotions')
if __name__=='__main__':check(Path(sys.argv[1]))
