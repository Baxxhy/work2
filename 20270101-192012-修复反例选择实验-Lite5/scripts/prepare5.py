import sys,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
old=Path(sys.argv[1]);ref=Path(sys.argv[2])
read=lambda p:json.loads(p.read_bytes())
wanted='G024 G036 M042 M039 G086'.split()
jobs={}
for s,v in read(old/'jobs.json').items():
 if v['case'] not in wanted:continue
 src=(ref/'cases'/v['case']/'A.py').read_bytes()
 assert src==v['common']['draft'].encode() and hashlib.sha256(src).hexdigest()==read(ref/'frozen.json')[s]['A']
 jobs[s]={k:v[k] for k in ('case','common','iid','sid')}
assert sorted(x['case'] for x in jobs.values())==sorted(wanted)
(R/'jobs.json').write_text(json.dumps(jobs))
