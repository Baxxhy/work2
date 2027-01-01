"""Check raw private runs offline and export a bounded audit, never benchmark sources."""
import json,sys
from pathlib import Path
from scope import read,save,sha,canon,ROOT,csvrows
from evidence_gate import decide
from requirement_contract import Contract
from rite_run import lock
from rite_report import report

def verify(path):
    batch=read(path/'batch.json')
    assert batch['code']==lock()
    keys=set(batch['jobs'])
    assert len(keys)==(10 if batch['phase']=='smoke' else 200)
    assert set(read(path/'frozen.json'))==keys
    audit={}
    for arm in 'BC':
        for k in sorted(keys):
            key=arm+k
            p=path/'journals'/key
            r=read(p/'end.json')
            assert r['steps']<=80 and r['batch']==sha(canon(batch))
            events=list(map(json.loads,(p/'trace.jsonl').read_text().splitlines()))
            def kind(t):return [e for e in events if e['kind']==t]
            assert sha((p/'trace.jsonl').read_bytes())==r['trace_hash']
            assert len(kind('invariant'))<=1 and len(kind('frozen'))<=1
            for ev in kind('role_start'):
                if ev['role']=='requirement':
                    assert set(ev['payload'])=={'contract','observations'}
                    assert sha(canon(ev['payload']['contract']))==r['contract']
                    for obs in ev['payload']['observations'].values():
                        assert set(obs)<={'args','calls','after','out','throws'}
            assert all(sha(src)==h for h,src in r['codes'].items())
            assert sum(u['input']+u['output']-u['cached'] for u in kind('usage'))==r['usage']['net']
            notes=[]
            for step in r['rounds']:
                d=step['decision']
                gate=d['gate']
                assert step['kept']==(step['candidate'] if d['adopt'] else step['previous'])
                assert d['adopt']==(arm=='B' or gate['adopt'])
                assert gate['adopt']==(not gate['reasons'])
                w=r['bank']
                verified={a['id']:v for cat,v in [('allowed_witnesses','P'),('forbidden_witnesses','R')] for a in w[cat]}
                assert set(verified)==set(gate['after'])==set(gate['before'])
                if gate['adopt']:
                    assert gate['fixed'] or gate['new_coverage']
                    assert all(gate['after'][i]['v']==v for i,v in verified.items())
                notes.append(dict(kept=step['kept'],candidate=step['candidate'],gate=gate))
            audit[key]=dict(host=r['host'],trace=r['trace_hash'],contract=r.get('contract'),
                         stages=r['stages'],decisions=notes,steps=r['steps'],usage=r['usage'],
                         calls=r['calls'],tool_errors=len(kind('tool_error')),exception=bool(r['error']))
    report(path)
    save(path/'audit.json',audit)
    return audit

if __name__=='__main__':verify(Path(sys.argv[1]))
