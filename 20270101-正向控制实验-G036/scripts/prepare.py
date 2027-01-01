import sys,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
old=Path(sys.argv[1]);ref=Path(sys.argv[2])
read=lambda p:json.loads(p.read_bytes())
wanted='G036'
jobs={}
for slot,v in read(old/'jobs.json').items():
 if v['case']!=wanted:continue
 case=ref/'cases'/wanted
 src=(case/'A.py').read_bytes()
 assert src==v['common']['draft'].encode()
 assert hashlib.sha256(src).hexdigest()==read(ref/'frozen.json')[slot]['A']
 req=(case/'requirement.txt').read_text()
 assert req==v['common']['requirement']
 jobs[slot]={k:v[k] for k in ('case','common','iid','sid')}
 assert src==(R.parent/'20270101-192012-修复反例选择实验-Lite5'/'cases'/wanted/'A.py').read_bytes()
 (R/'cases'/wanted).mkdir(parents=True,exist_ok=True)
 (R/'cases'/wanted/'A.py').write_bytes(src)
 (R/'cases'/wanted/'requirement.txt').write_text(req)
assert len(jobs)==1, f'expected exactly one G036 slot, got {len(jobs)}'
(R/'jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=1))
(R/'logs').mkdir(exist_ok=True)
print('Prepared:',list(jobs),'case=G036')
