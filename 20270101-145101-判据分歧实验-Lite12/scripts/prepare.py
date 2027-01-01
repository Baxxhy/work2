import json,hashlib,os
from pathlib import Path
R=Path(__file__).resolve().parents[1]
old=Path(os.environ['OLD'])
lab=Path(os.environ['LAB'])
read=lambda p:json.loads(p.read_bytes())
lite={tuple(l.split('\t')[:2]) for l in Path(os.environ['LITE']).read_text().splitlines() if l and not l.startswith('#')}
assert len(lite)==100
prev=lab/'scenario_agent238'
full=read(prev/'worker/dispatch.json')
audit={}
for stage in ['sdk','eval']:
 ids={(v['iid'],v['sid']) for s,v in full.items() if (prev/'out'/s/stage/'lock.json').exists()}
 audit[stage]={'historical':len(ids),'lite':len(ids&lite),'outside_lite':len(ids-lite)}
(R/'audit.json').write_text(json.dumps(audit))
dispatch=read(lab/'native_luna_1230/worker/dispatch.json')
jobs={}
for s,m in read(old/'offline.json').items():
 v=dispatch[s]
 assert (v['iid'],v['sid']) in lite
 p=old/'slots'/s
 common=read(p/'input.json')
 assert common==read(p/'B1.request.json')['data'] and common['draft']==(p/'A.py').read_text()
 assert hashlib.sha256(common['draft'].encode()).hexdigest()==m['sha'] and v['requirement']==common['requirement']
 jobs[s]=dict(common=common,case=m['case'],iid=v['iid'],sid=v['sid'],B=[read(p/f'B{i}.request.json')['instruction'] for i in (1,2,3)])
assert sorted(v['case'] for v in jobs.values())==sorted('G036 M042 M079 G026 M009 G024 G086 G072 M076 G001 M034 M039'.split())
(R/'jobs.json').write_text(json.dumps(jobs))
