import json,glob
from pathlib import Path as P
for i in [147,168,219,265]:
 r={}
 for f in P('replay',str(i)).rglob('*.json'):
  if 'proof_results' not in f.parts:continue
  x=json.load(open(f))
  k=f.stem.rsplit('_',1)[1]
  r[k]=x['kind']
 print(i,r,'final',bool(list(P('replay',str(i)).glob('*/eval/lock.json'))))
