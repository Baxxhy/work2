import pathlib,json,hashlib,ast
from collections import Counter
root=pathlib.Path('.')
f=json.load(open('frozen.json'));p=json.load(open('protocol.json'))
for h in ('4x3090','qmx','local'):
 actual={v.split()[1]:v.split()[0] for v in (root/'logs'/(h+'.deploy')).read_text().splitlines() if len(v.split())==2}
 assert len(actual)==3 and all(p['scripts'][k]==v for k,v in actual.items())
 print(h,'PASS identical worker, method, probe')
for task in (root/'cases').iterdir():
 b=json.load(open(task/'B3.request.json')); c=json.load(open(task/'C3.request.json'))
 assert b==c and not b['data']['evidence']
 assert set(b['data']) in ({'draft','requirement',key,'execution','evidence'} for key in ('visible_source','source_sha256'))
 assert (task/'C.py').read_bytes()==(task/'B.py').read_bytes()
 assert json.load(open(task/'B-replay.json'))['verdicts']==json.load(open(task/'C-replay.json'))['verdicts']
 print(task.name,'PASS request equality, code equality, replay equality')
