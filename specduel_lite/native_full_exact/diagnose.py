from pathlib import Path as P
import json,collections,concurrent.futures,re,hashlib,csv
def read(f):return json.loads(P(f).read_bytes())
D=read('worker/dispatch.json')
A={r['line']:r for r in read('mapping.json') if r['status']=='exact'}
X=dict(zip(A,map(json.loads,open('exact.jsonl')),strict=True))
def load(k):
 v=D[k];i=int(v['name'][1:4]);a=v['name'][0]+v['split'][0];p=P('out')/k
 f,g=A[i]['mapping'][0]
 lock=read(p/'sdk/lock.json');t=p/'sdk'/lock['trace']
 q=p/'eval/lock.json';r=read(q)['metrics']['sdk'] if q.exists() else {'faith':False}
 category='error' if not q.exists() else 'broken' if r['broken'] else 'pass' if r['faith'] else 'gold' if r['gold'] else 'miss' if not r['detect'] else 'cross'
 proofs={}
 for file in (p/'eval/official'/a[0]/'outputs/unique/proof_results/A_gpt-6-luna').glob('*.json'):
  z=read(file);s=z['proof_output'] or '';key=file.stem.split('_'+v['sid']+'_')[-1]
  try:b=json.JSONDecoder().raw_decode(s.split('__FACTORY_ORACLE_DRIVER_RESULT__')[-1])[0]
  except Exception:b={}
  proofs[key]=dict(kind=z['kind'],seen=b.get('cases_seen'),failed=b.get('cases_failed'),truncated=b.get('cases_truncated_by_budget'),error=(b.get('error') or '')[:500])
 items=[json.loads(l)['data'].get('item',{}) for l in (t/'trace.jsonl').open()]
 cmds=[j for j in items if j.get('type')=='commandExecution']
 out='\n'.join((j.get('aggregatedOutput') or '') for j in cmds)
 cmd='\n'.join(str(j.get('command','')) for j in cmds)
 pat=r'\bdef\s+'+re.escape(g.split('.')[-1])+r'\s*\('
 return i,a,dict(slot=k,category=category,proof=proofs,commands=len(cmds),path=f in cmd,definition=bool(re.search(pat,out)),code=lock['code'],**r)
if __name__=='__main__':
 results={i:{} for i in A}
 with concurrent.futures.ThreadPoolExecutor(16) as pool:
  for i,a,r in pool.map(load,D):results[i][a]=r
 P('scratch/diagnostic.json').write_text(json.dumps(results))
