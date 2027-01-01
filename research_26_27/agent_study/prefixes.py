"""Post-hoc first failing case comparison, never available to the generator."""
from pathlib import Path as P
import collections,csv,concurrent.futures,json
rows=list(csv.DictReader(open('runs.csv',encoding='utf-8-sig')))
def work(x):
 d=P('../../specduel_lite')/('native_full_exact' if x['arm'] in ('B0','B1') else 'native_history_238')/'out'/x['slot']
 y={k:x[k] for k in ('id','repo','arm','side','status','slot')};y.update(mutant='',gold='',controls='',latest_needed='',first_false='',candidate=0,usable=0)
 if x['status'] not in ('gold','cross','faith','miss'):return y
 z={}
 for f in (d/'eval/official').glob('*/outputs/unique/proof_results/*/*.json'):
  r=json.load(open(f))
  try:t=json.JSONDecoder().raw_decode(r['proof_output'].split('__FACTORY_ORACLE_DRIVER_RESULT__')[-1])[0]
  except Exception:continue
  if t['kind'] not in ('passed','assertion') or t.get('cases_truncated_by_budget'):continue
  k=f.stem.rsplit('_',1)[1]
  if t['kind']=='assertion' and t.get('first_failure_index') is None:continue
  z[k]=t
 if not {'gold','mutant'}<=z.keys() or len(z)!=2+len(json.load(open(d/'eval/lock.json'))['metrics']['sdk']['controls']):return y
 def first(k):return z[k]['first_failure_index'] if z[k]['kind']=='assertion' else None
 controls=[k for k in z if k not in ('gold','mutant')]
 bad=[first(k) for k in ['gold']+controls if first(k)!=None]
 j=first('mutant')
 y.update(mutant=j,gold=first('gold'),controls=','.join(str(first(k)) for k in sorted(controls)),latest_needed=j+1 if j!=None else '',first_false=min(bad) if bad else '',usable=1)
 if j!=None and bad and j<min(bad) and all(t['cases_seen']>=j+1 for t in z.values()):y['candidate']=1
 return y
with concurrent.futures.ThreadPoolExecutor(12) as pool:
 z=list(pool.map(work,rows))
with open('checked_prefixes.csv','w',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
for a in sorted({r['arm']for r in z}):
 for t in 'GM':
  y=[r for r in z if r['arm']==a and r['side']==t]
  print(a,t,sum(r['usable']for r in y),collections.Counter(r['status']for r in y if r['candidate']),[r['id'] for r in y if r['candidate']][:30],flush=True)
