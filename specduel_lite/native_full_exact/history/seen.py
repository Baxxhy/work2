from index import *
def scan(l):
 i,k,p,t,n=l.split(maxsplit=4);i=int(i)
 if p=='-':return i,{}
 f,=[f for f in fs(group[i]) if f.endswith(p)]
 lines=fs(group[i])[f].splitlines()
 target=[x.strip() for x in lines[max(0,int(t)-4):int(t)+6] if len(x.strip())>=21 and not x.strip().startswith('#')]
 out={}
 for side in ['Gl','Ml','Gn','Mn']:
  row=results[str(i)][side];trace=next((root.parent/'out'/row['slot']/'sdk').glob('*/trace.jsonl'))
  js=[json.loads(z)['data'].get('item',{}) for z in trace.open()]
  cmd=[j for j in js if j.get('type')=='commandExecution']
  o='\n'.join(j.get('aggregatedOutput') or '' for j in cmd)
  out[side]=[any(f in j['command'] for j in cmd),f in o,sum(x in o for x in target),len(target)]
 return i,out
with cf.ThreadPoolExecutor(4) as pool:
 r=dict(pool.map(scan,open(root/'notes.txt')))
(root/'seen.json').write_text(json.dumps(r))
for k in ['Gl','Ml','Gn','Mn']:
 print(k,[i for i in r if r[i] and r[i][k][0]], [i for i in r if r[i] and r[i][k][2]>=2])
