from pathlib import Path as P
import json,random,hashlib
read=lambda p:json.loads(P(p).read_bytes())
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
base=P('../native_full_exact')
old=read(base/'locations.json')
hits=read('../../research_26_27/agent_study/full_blocks.json')
eligible=set(read('../spec_agent_v8_lite100/qmx_eligible.json'))
limits={'local':20,'qmx':40,'4x3090':16}
pack=dict(base=old['base'],limits=limits,hosts={h:[] for h in limits},dispatch={},slots={})
pack['agent']=P('scenario.py').read_text()
lookup={r['name']:s for s,r in old['dispatch'].items()}
rng=random.Random(238)
ids=sorted(map(int,hits));rng.shuffle(ids)
for i in ids:
 slots=[]
 for side in 'GM':
  k=lookup[f'{side}{i:03}_location']
  row=old['dispatch'][k];orig=old['slots'][k]
  sdk=base/'out'/k/'sdk'
  pr=(sdk/read(sdk/'lock.json')['trace']/'prompt.txt').read_text()
  assert sha(pr)==orig['after']
  name=f'{side}{i:03}_A1';s=sha('scenario-agent-238-v1-'+name)[:12]
  assert orig['hint'].strip() and row['requirement'] in pr
  pack['slots'][s]=dict(orig,history=[{k:t[k] for k in ('file','line','body')} for t in hits[str(i)]])
  pack['dispatch'][s]=dict(row,name=name,split='A1')
  slots.append(s)
 h=min((h for h in limits if h!='qmx' or (row['iid'] in eligible and not row['iid'].startswith('mlflow'))),key=lambda h:len(pack['hosts'][h])/limits[h])
 rng.shuffle(slots);pack['hosts'][h].append(slots)
for h,blocks in pack['hosts'].items():
 pack['hosts'][h]=[s for start in range(0,len(blocks),limits[h]) for col in zip(*blocks[start:start+limits[h]]) for s in col]
assert len(pack['slots'])==476
print({h:len(a) for h,a in pack['hosts'].items()})
P('locations.json').write_text(json.dumps(pack,sort_keys=True,ensure_ascii=False))
