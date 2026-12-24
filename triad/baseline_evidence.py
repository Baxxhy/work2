"""Offline motivation data. This file never runs inside the experiment."""
from pathlib import Path
import json,csv,collections

root=Path(__file__).resolve().parent.parent
with (root/'evidence/失败分析/逐题指标.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
groups={}
for g in ('G','M','H'):
    r=[x for x in rows if x['group']==g]
    assert len(r)==len({(x['instance'],x['spec_id']) for x in r})==100
    panels={
        'sound':[x for x in r if x['sound']=='True'],
        'miss':[x for x in r if x['miss']=='True'],
        'both_reject':[x for x in r if x['gold_fire']==x['detected']=='True'],
        'false_alarm':[x for x in r if x['false_alarm']=='True'],
        'miss_despite_full_hits':[x for x in r if x['miss']=='True' and x['edge']=='100.0' and x['patch_hit']=='1.0'],
    }
    def count(items,k):return dict(collections.Counter(x[k] for x in items))
    groups[g]={name:dict(n=len(items),n_repo=len(count(items,'repo')),repos=count(items,'repo'),
                        categories=count(items,'category'),ids=[int(x['id']) for x in items])
              for name,items in panels.items()}
print(json.dumps(groups,indent=2))
