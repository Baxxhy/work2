"""Experiment-only Lite pairing, isolated from agent and evaluation logic."""
import csv
import hashlib
import json
import os
import mmap
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAB = Path(os.environ.get('RITE_LAB', ROOT.parent))
BENCH = Path('/root/Baxxhy/work2/benchmarks/SpecGuardBench')
DISPATCH = LAB.parent / 'specduel_v34/lite100_run'
SDK = LAB/'spec_agent_v8_lite100'
SEED = '20261229'
SAMPLE = ROOT / 'sample.lock.json'
os.umask(0o077)

def sha(value):
    data = value.encode() if isinstance(value,str) else value
    return hashlib.sha256(data).hexdigest()

def read(path):
    return json.loads(Path(path).read_bytes())

def canon(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def csvrows(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def save(path, data, immutable=False):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    b=canon(data).encode()
    if immutable and p.exists():
        if p.read_bytes()!=b:raise ValueError('incompatible frozen data '+str(p))
        return
    tmp=p.with_suffix(p.suffix+'.partial')
    tmp.write_bytes(b)
    tmp.replace(p)

def sample():
    dispatch=read(DISPATCH/'dispatch.json')
    rows={r for r in (BENCH/'data/lite_set.tsv').read_text().splitlines() if r.strip() and not r.startswith('#')}
    assert len(dispatch)==200 and len(rows)==100
    pairs=defaultdict(dict)
    for slot,v in dispatch.items():
        k=v['name']
        assert k[0] in 'GM' and v['iid']+'\t'+v['sid'] in rows
        pairs[k[1:]][k[0]]=slot
    assert len(pairs)==100
    def order(k):
        row=dispatch[pairs[k]['G']]
        return sha(SEED+'\t'+row['iid']+'\t'+row['sid'])
    selected=sorted(pairs,key=order)
    data=[]
    for k in selected:
        group=pairs[k]
        g,m=[dispatch[group[t]] for t in 'GM']
        assert all(g[f]==m[f] for f in ('iid','sid','requirement'))
        data.append(dict(pair=k,instance=g['iid'],spec=g['sid'],slots=group,requirement_sha=sha(g['requirement']),order=order(k)))
    return dict(seed=SEED,sampling='entire Lite list, ordered by sha256(seed,instance,spec)',
                excluded=[],eligible=len(pairs),pairs=data)

def selected():
    data=sample()
    assert read(SAMPLE)==data
    return data['pairs']

def tasks(only=None):
    """Read only allowlisted Lite records. The visible-state builder is outside the model process."""
    chosen=selected()
    if only is not None:chosen=[v for v in chosen if v['pair'] in set(only)]
    wanted={(v['instance'],v['spec']):v for v in chosen}
    assets=read(DISPATCH/'images.json')
    out={}
    kept={'instance_id','spec','spec_id','text','category','mask_patch','gold_patch','mutant_patch','case_contract','proof'}
    # Index by exact Lite keys first. Never enumerate or decode any other record.
    with (BENCH/'data/full_set.jsonl').open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        for k,p in wanted.items():
            prefix=('{"schema_version": 3, "instance_id": "'+k[0]+'", "spec": {"spec_id": "'+k[1]+'"').encode()
            pos=mm.find(prefix)
            assert pos>=0 and (pos==0 or mm[pos-1]==10)
            end=mm.find(b'\n',pos)
            b=mm[pos:end if end>=0 else len(mm)]
            x=json.loads(b,object_hook=lambda d:{t:d[t] for t in kept if t in d})
            assert (x['instance_id'],x['spec']['spec_id'])==k
            assert sha(x['spec']['text'])==p['requirement_sha']
            for side,slot in p['slots'].items():
                out[side+p['pair']]=dict(slot=slot,side=side,iid=k[0],sid=k[1],
                    requirement=x['spec']['text'],category=x['spec']['category'],image=assets[k[0]],
                    contract=(x.get('proof') or {}).get('case_contract') or x['spec'].get('case_contract',''),mode='ohmain',mask=x.get('mask_patch') or '',gold=x['gold_patch'],
                    patch=x['mutant_patch'] if side=='M' else '')
            if len(out)==2*len(chosen):break
    assert len(out)==2*len(chosen)
    return out

if __name__=='__main__':
    save(SAMPLE,sample(),True)
    pairs=selected()
    print('Locked',sha(SAMPLE.read_bytes()),len(pairs),'pairs')
    snap=tasks()
    print(len(snap),sum(bool(r['contract']) for r in snap.values()),'nonempty public contracts')
