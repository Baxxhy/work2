import json,difflib,pathlib
def read(p):return json.loads(pathlib.Path(p).read_text())
for p in sorted(pathlib.Path('results/score1').glob('*json')):
 k=p.stem;m=read(p)['metrics'];codes=read('results/code1/'+p.name)
 for a in 'BC':
  if m[a]['faith']==m['A']['faith']:continue
  print('##',k,a,int(m[a]['faith']),m[a]['gold_kind'],m[a]['mutant_kind'],m[a]['controls'])
  print(read('results/inputs/'+p.name)['requirement'])
  print(read('results/replies/'+a+p.name)['reply']['reason'])
  print('\n'.join(difflib.unified_diff(codes['A'].splitlines(),codes[a].splitlines(),n=1)))
