"""Only project/spec identifiers enter the audit; no solution fields are exported."""
import json,os
from pathlib import Path
base=Path(os.environ['LITE']).parent
old=Path(os.environ['LAB'])/'scenario_agent238'
def ids():
 for line in (base/'full_set.jsonl').open():
  e=json.loads(line)
  yield e['instance_id'],e['spec']['spec_id']
full=set(ids())
lite={tuple(s.split('\t')[:2]) for s in (base/'lite_set.tsv').read_text().splitlines() if s and not s.startswith('#')}
assert len(full)==291 and lite<=full and len(lite)==100
dispatch=json.loads((old/'worker/dispatch.json').read_text())
result={'full':len(full),'lite':len(lite),'reserved':len(full-lite)}
for stage in ['sdk','eval']:
 d=[(x['iid'],x['sid']) for s,x in dispatch.items() if (old/'out'/s/stage/'lock.json').is_file()]
 assert set(d)<=full
 result[stage]=dict(historical=len(set(d)),locks=len(d),lite=len(lite&set(d)),outside_lite=len((full-lite)&set(d)),unseen_in_this_run=len(full-lite-set(d)))
print(json.dumps(result,indent=1))
