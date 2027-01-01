"""Summarize frozen outputs only. Only emit a final paired comparison at controller completion."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def arm(folder,split):
    pack=read(folder/'locations.json')
    out={}
    for key,x in pack['dispatch'].items():
        if x['split']!=split:continue
        f=folder/'out'/key/'eval/lock.json'
        val=read(f)['metrics']['sdk'] if f.exists() else {}
        ident=x['name'][0],x['iid'],x['sid']
        assert ident not in out
        out[ident]=val
    assert len(out)==476
    return out
old=arm(root.parent/'native_full_exact','location')
new=arm(root,'A1')
assert old.keys()==new.keys()
done=any(s.startswith('FINAL ') for s in (root/'run.log').read_text(errors='replace').splitlines())
for side in 'GM':
    keys=[k for k in new if k[0]==side]
    assert len(keys)==238
    paired=[k for k in keys if done or new[k]]
    print(side,'final' if done else 'provisional on graded subset',len(paired),'of 238')
    for name,a in [('B1',old),('A1',new)]:
        counts={m:sum(bool(a[k].get(m)) for k in paired) for m in 'faith detect valid gold cross broken missing'.split()}
        print(name,counts,'error',sum(not a[k] for k in paired))
    passed=lambda a:{k for k in paired if a[k].get('faith')}
    print('gained',len(passed(new)-passed(old)),'lost',len(passed(old)-passed(new)))
