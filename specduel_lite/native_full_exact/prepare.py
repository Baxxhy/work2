import hashlib,json,random,jinja2
from pathlib import Path as P
sha=lambda x:hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
read=lambda f:json.loads(P(f).read_bytes())
old=P('../native_luna_1230')
d=read(old/'worker/dispatch.json')
before={(r['iid'],r['sid'],r['name'][0]):s for s,r in d.items()}
m=read('../spec_agent_v8_lite100/out/manifest.json')
imgs=read(old/'worker/images.json')
eligible=set(read('../spec_agent_v8_lite100/qmx_eligible.json'))
pack=dict(base=sha(P('../spec_agent_v8_lite100/out/manifest.json').read_bytes()),slots={},dispatch={},hosts={h:[] for h in m['hosts']})
template=jinja2.Environment(loader=jinja2.FileSystemLoader('../../dataset/SpecGuardBench/SC-align/eval_pipeline/prompts'),undefined=jinja2.StrictUndefined).get_template('baseline_factory_oracle_task.j2')
rows=[r for r in read('mapping.json') if r['status']=='exact']
tasks=list(zip(rows,map(json.loads,open('exact.jsonl')),strict=True))
assert len(tasks)==238
random.Random(291).shuffle(tasks)
matches=0
for r,x in tasks:
 f,g=r['mapping'][0];spec=x['spec'];iid=r['iid'];sid=r['sid']
 assert (iid,sid)==(x['instance_id'],spec['spec_id'])
 h=min((h for h in pack['hosts'] if h!='qmx' or iid in eligible),key=lambda h:len(pack['hosts'][h])/m['limits'][h][1])
 for side in 'GM':
  pr=template.render(spec=dict(spec,case_contract=x['proof']['case_contract']),previous_violations=[],max_agent_steps=80,reference_is_mutant=side=='M')
  if (iid,sid,side) in before:
   assert sha(pr)==m['prompts'][before[iid,sid,side]],(iid,sid)
   matches+=1
  assert pr.count('## Case contract')==1
  for variant in ('native','location'):
   hint='' if variant=='native' else f'## Target function location(s)\n\n- /testbed/{f} :: {g}\n\n'
   name=side+str(r['line']).zfill(3)+'_'+variant
   s=sha('full-exact-'+name)[:12]
   pack['dispatch'][s]=dict(name=name,iid=iid,sid=sid,requirement=spec['text'],split=variant)
   pack['slots'][s]=dict(before=sha(pr),after=sha(pr.replace('## Case contract',hint+'## Case contract',1)),hint=hint)
   pack['hosts'][h].append(s)
assert matches==172 and len(pack['slots'])==952,matches
for h,a in pack['hosts'].items():
 pack['hosts'][h]=[a[i+j] for i in range(0,len(a),4) for j in ([0,3,1,2] if i%8 else [1,2,0,3])]
print(matches,{k:len(v) for k,v in pack['hosts'].items()})
P('locations.json').write_text(json.dumps(pack,sort_keys=True,ensure_ascii=False))
