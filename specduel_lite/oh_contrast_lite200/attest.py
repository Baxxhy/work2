"""Replay decision logic on full smoke records without re-executing generated code on the host."""
import json
from scope import read,save,sha
from fleet import HOSTS
from launch import CHECK,SHARED,SMOKE,stamps
from smoke import validate,TOYS
from protocol import compare_cells,compose
def replay(demo,h,folder,ix):
    result=read(folder/'end.json')
    trace=(folder/'trace.jsonl').read_bytes()
    assert result['trace_hash']==sha(trace)==demo['success'][h]['hash']
    assert validate(result,folder)==demo['success'][h]
    assert result['batch']==demo['batch'] and result['slot']=='demo'+str(ix)
    rows=[json.loads(v) for v in trace.splitlines()]
    req,src=TOYS[ix]
    assert sha(req)==result['req']
    calls={r['call']:r['tool'] for r in rows if r['kind']=='function_call'}
    events={r['ref']:r['tool'] for r in rows if r['kind']=='oh_event' and r['event']=='ActionEvent'}
    assert all(events[k]==v for k,v in calls.items())
    assert {'locator','challenge','planner','spec'}<=set(result['roles'])
    assert not [x for x in rows if x['kind']=='unrecognized_item' and x.get('item_type') in ('fileChange','commandExecution','mcpToolCall')]
    captures={r['sha']:r for r in rows if r['kind']=='snapshot'}
    n=0
    for e in rows:
        if e['kind']!='matrix':continue
        cap=captures[e['sha']]
        assert sha(cap['source'])==e['sha'] and cap['run']==e['cells']['A']
        assert compose(cap['source'],e['proposal'])==e['contrast']
        assert json.loads(json.dumps(compare_cells(e['cells'])))==e['summary']
        n+=int(e['summary']['complete'])
    assert n
    return dict(checked=True,replayed=n)
def main():
    assert not SHARED.exists()
    code=stamps()
    assert read(CHECK)['locked']==code and read(CHECK)['passed']
    sample=read(SMOKE/'ok.json')
    assert sample['code']==code
    stats={h:replay(sample,h,SMOKE/sample['batch']/h,i) for i,h in enumerate(HOSTS)}
    save(SMOKE/'offline_replay.json',dict(exercises=stats,batch=sample['batch'],models=0,code=code,
            scope='Recomputed contrast matrices from synthetic sandbox execution records.'))
    print('Synthetic matrix replay',stats)
if __name__=='__main__':main()
