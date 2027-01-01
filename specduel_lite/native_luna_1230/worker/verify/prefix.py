"""Serialize only generation-side evidence, never any metrics, identifiers or evaluation artifacts."""
import json,hashlib
from pathlib import Path
def read(path):return json.loads(path.read_bytes())
def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
def prefix(root,slot,parent):
    d=root/'out'/slot/'full'
    frozen=read(d/'lock.json')
    assert frozen['release']==parent
    t=d/frozen['trace']
    actions=[read(f) for f in sorted(t.glob('D_[0-9][0-9].json'))]
    attacks=[a['response'] for a in actions if a['stage']=='challenge']
    assert not (t/'D_interrupt.json').exists()
    cycles=[]
    for turn,a in enumerate(attacks,1):
        r=read(t/f'D_round{turn}.json')
        cycles.append(dict(plan=a,h=r['H_before'],status=r['status'],extension=r['extension'],
          tried=[u['code'] for u in r['tried']],projected=r['projected'],judgments=r['judgments'],
          issues=[q['error'] for q in r['trials'] if q.get('error')],
          edits=r['edits'],extra=r['extra'],start=r['start'],end=r['end']))
    return dict(frozen=frozen['code'],cycles=cycles,calls=len(actions))
