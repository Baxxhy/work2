"""Technical-only integration exercises. Three synthetic packages in offline Lite-compatible images.
No benchmark solution, score or test from evaluation is opened. No result is used for selection.
"""
import json,time,uuid
from concurrent.futures import ThreadPoolExecutor,as_completed
from scope import ROOT,read,save,sha,canon,DISPATCH
from fleet import preflight,tunnel,HOSTS,log
from launch import stamps,collect,CHECK,SMOKE,SHARED
TOYS=[
('The public quote function adds the service charge to the base price only when express delivery is selected. It must not change the given price list.',
'''def _sum(prices):
    return sum(prices)

def quote(prices, *, express=False, charge=4):
    total=_sum(prices)
    return total+charge if express else total
'''),
('The public unpack operation removes exactly one leading marker if present. If the text lacks that prefix the input is returned unchanged. The marker is a nonempty string.',
'''def _strip(text, marker):
    return text.replace(marker,"")

def unpack(text, marker="!"):
    if text.startswith(marker):
        return _strip(text, marker)
    return text
'''),
('Ledger.post credits the account once per new identifier, leaves the balance unchanged for a repeated identifier and returns the resulting balance on all calls.',
'''class Ledger:
    def __init__(self, initial=0):
        self.balance=initial
        self._done=set()
    def post(self, identifier, amount):
        if identifier not in self._done:
            self._done.add(identifier)
            self.balance+=amount
        return self.balance
''')]
def validate(r,folder):
    assert not r['error'],r['error']
    logbook=[json.loads(line) for line in (folder/'trace.jsonl').open()]
    live=[e for e in logbook if e['kind']=='native_handshake']
    assert len(live)==1
    names=[e['tool'] for e in logbook if e['kind']=='oh_event' and e['event']=='ObservationEvent']
    assert set(names)>={'locate_and_probe','challenge_test'} and set(names)&{'terminal','file_editor'},names
    assert all(r['roles'].get(k,0)>0 for k in ('spec','locator','planner','challenge'))
    assert r['executable'] and r['locator'] and r['challenges'] and 0<r['steps']<=80
    assert r['usage']['net']>0 and r['calls']['usage_test']>0
    assert not [e for e in logbook if e['kind'] in ('transport_denied','exception','tool_error','stream_close_timeout')]
    matrices=[e['summary'] for e in logbook if e['kind']=='matrix']
    assert any(x['complete'] for x in matrices),matrices
    assert all(sha(t)==d for d,t in r['codes'].items())
    return dict(steps=r['steps'],mechanisms=sorted(set(names)),hash=r['trace_hash'],calls=r['calls'],
                snapshots=len(r['codes']),disposable=True)
def run():
    assert not SHARED.exists()
    code=stamps()
    audit=read(CHECK)
    assert audit['passed'] and audit['locked']==code
    prefixes,meta=preflight()
    imgs=read(DISPATCH/'images.json')
    assets=[(tag,id_) for tag,id_ in sorted(imgs.values()) if all(id_ in meta[h]['images'] for h in HOSTS)]
    assert assets
    batch='synthetic-'+uuid.uuid4().hex
    results={}
    def check(h,i):
        # Reuse only the public, invariant case adapter.
        msg,body=TOYS[i]
        job=dict(toy=body,requirement=msg,contract='Exactly args (tuple or list) and kwargs (dict).',category='behavior',
                 image=assets[i%len(assets)],batch=batch,slot='demo'+str(i),side='demo')
        folder=SMOKE/batch/h
        log(h,'starting synthetic integration',i,folder)
        r=collect(h,prefixes[h],job,folder)
        return validate(r,folder)
    with tunnel(True),ThreadPoolExecutor(3) as ex:
        futures={ex.submit(check,h,i):h for i,h in enumerate(HOSTS)}
        for f in as_completed(futures):
            h=futures[f]
            try:
                results[h]=f.result()
                log(h,'technical pass',results[h])
            except Exception as e:log(h,'INTEGRATION FAILED',repr(e)[:1300])
    assert len(results)==3,results.keys()
    save(SMOKE/'ok.json',dict(code=code,success=results,batch=batch))
    log('Three technical checks complete. No hidden scoring.')
if __name__=='__main__':run()
