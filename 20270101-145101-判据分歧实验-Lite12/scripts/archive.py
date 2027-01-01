import csv,json,hashlib,os,re,sys,shutil,statistics
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import Counter
R=Path(os.environ['D']); O=Path(os.environ['O'])
dest=Path('/tmp/dgpublish/20270101-145101-判据分歧实验-Lite12')
dest.mkdir(exist_ok=True,parents=True)
def get(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dt(x):return datetime.fromtimestamp(x,timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
def net(c):return c['input']-c['cached']+c['output']
def csvout(name,rows):
 with (dest/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def cost(d,k):
 logs=[get(d/f'{k}{i}.json')['cost'] for i in (1,2,3)]
 assert all((x['model'],x['effort'])==('gpt-6-luna','medium') for x in logs)
 return sum(map(net,logs)),round(sum(x['seconds'] for x in logs),2)
def clean(x):
 return re.sub(r'/root/[^/]+/[^ "\n]+|/home/[^ "\n]+','[LOCAL_PATH]',x)
def why(m):
 return '损坏' if m['broken'] else '缺交' if m['missing'] else '通过' if m['faith'] else '、'.join(t for x,t in [(not m['detect'],'漏检'),(m['gold'],'原版误拒'),(m['cross'],'对照误拒')] if x) or '无效'
def aggregate():
 protocol=get(R/'protocol.json'); frozen=get(R/'frozen.json')
 jobs=get(R/'jobs.json');prev=get(O/'offline.json')
 assert len(frozen)==len(jobs)==12
 for n,h in protocol['scripts'].items():assert sha(R/'scripts'/n)==h
 assert sha(R/'jobs.json')==protocol['jobs']
 events=get(R/'online-events.json')+get(R/'score-events.json')
 assert max(v['end'] for v in events if v['phase']=='online')<=min(v['start'] for v in events if v['phase']=='score')
 out=[];costs=[];index={};calls=[];examples=[];allstats={}
 for s,j in jobs.items():
  case=j['case'];d=R/'cases'/case;old=O/'slots'/s;p=dest/'cases'/case;p.mkdir(exist_ok=True,parents=True)
  a=prev[s].copy();a.pop('path')
  score=dict(A=a,Cold=get(old/'scores.json')['C'],**get(d/'score.json'))
  assert set(score)==set(['A','B','N','Cold'])
  write(p/'scores.json',score)
  (p/'requirement.txt').write_text(j['common']['requirement'])
  for k in 'ABN':
   assert sha(d/(k+'.py'))==frozen[s][k]
   shutil.copy(d/(k+'.py'),p)
  assert sha(p/'A.py')==a['sha']==sha(old/'A.py')
  shutil.copy(old/'C.py',p/'Cold.py');frozen[s]['Cold']=sha(p/'Cold.py')
  rows=get(d/'matrix.json');rr=get(d/'replay.json');v=get(d/'validated.json');q=get(d/'N1.json')['reply']
  for n in ['matrix.json','repeat.json','replay.json','validated.json','rejected.py']:
   if (d/n).exists():(p/n).write_text(clean((d/n).read_text()))
  for k in 'BN':
   for i in '123':
    for suffix in ['.json','.request.json']:
     z=d/(k+i+suffix)
     (p/z.name).write_text(clean(z.read_text()))
    b=get(d/(k+i+'.json'))
    calls.append(dict(case=case,arm=k,call=i,host=b['host'],start=b['start'],end=b['end'],net=net(b['cost']),**b['cost']))
  for z in d.glob('*.retry*.json'):
   rec=get(z);rec['error']='infrastructure failure';write(p/z.name,rec)
  for i in '123':
   write(p/f'Cold{i}-cost.json',get(old/f'C{i}.json')['cost'])
  new=[r for r in rows if r['id'][0]=='x']
  criteria=[k for k in ('V1','V2') if k.lower() in v['proposal']]
  prior=['V0'];distinct=[]
  for k in criteria:
   if all(any(r['comparable'] and {r.get(k),r.get(l)}=={'Pass','Reject'} for r in rows) for l in prior):
    distinct.append(k);prior.append(k)
  sc=dict(case=case,slot=s,project=a['project'],host=next(e['host'] for e in events if e['case']==case and e['phase']=='online' and e['ok']))
  metrics=dict(proposed_checks=sum(bool(q[k].strip()) for k in ('v1','v2')),compiled_checks=len(criteria),observably_distinct=len(distinct),proposed=sum(bool(q['x'+str(i)].strip()) for i in range(1,7)),attempted=len(new),novel=sum(r['new'] and 'key' in r for r in new),executed=sum(r['new'] and r.get('calls')==1 and r.get('V0') in ('Pass','Reject') for r in new),comparable=sum(r['new'] and r['comparable'] for r in new),split=sum(bool(r['pairs']) for r in new),selected=len(rr['selected']),allowed=sum(r.get('label')=='Allowed' for r in rows),forbidden=sum(r.get('label')=='Forbidden' for r in rows),unknown=sum(r.get('label')=='Unknown' for r in rows),inapplicable=sum(r.get('label')=='Inapplicable' for r in rows),new_allowed=sum(r.get('label')=='Allowed' for r in new),new_forbidden=sum(r.get('label')=='Forbidden' for r in new),wrong=sum(r['wrong'] for r in rows),new_wrong=sum(r['wrong'] for r in new),fixed=sum(r['fixed'] for r in rows),new_fixed=sum(r['fixed'] for r in new),replay_regressions=sum(r['regressed'] for r in rows),changed=int(frozen[s]['N']!=frozen[s]['A']),technical_issues=len(rr['issues']))
  sc.update(metrics)
  for k in ['A','B','Cold','N']:
   m=score[k]
   for f in ['faith','detect','gold','cross','broken','missing']:sc[k+'_'+f]=int(m[f])
   sc[k+'_alarm']=int(m['gold'] or m['cross'])
   extra,dur=(0,'') if k=='A' else cost(old,'C') if k=='Cold' else cost(d,k)
   sc[k+'_extra']=extra;sc[k+'_net']=int(a['net'])+extra;sc[k+'_seconds']=dur
  out.append(sc)
  index[case]=dict(id=s,verdict={k:why(m) for k,m in score.items()},selected=rr['selected'],issues=rr['issues'],observably_distinct=distinct)
  examples.append(dict(case=case,requirement=j['common']['requirement'],reason=get(d/'N3.json')['reply']['reason'],B=get(d/'B3.json')['reply']['reason']))
 write(dest/'frozen.json',frozen);write(dest/'index.json',index)
 write(dest/'audit.json',get(R/'audit.json'));write(dest/'protocol.json',protocol)
 write(dest/'events.json',[{k:v for k,v in e.items() if k!='error'} for e in events])
 csvout('results.csv',out);csvout('calls.csv',calls)
 for h in ['4x3090','qmx','local']:
  ev=[e for e in events if e['host']==h];cc=[c for c in calls if c['host']==h]
  peak=lambda a:max([sum(e['start']<=t['start']<e['end'] for e in a) for t in a]+[0])
  costs.append(dict(host=h,peak_slots=peak(ev),peak_model_calls=peak(cc),online=sum(e['phase']=='online' and e['ok'] for e in ev),score=sum(e['phase']=='score' and e['ok'] for e in ev),failed=sum(not e['ok'] for e in ev),model_calls=len(cc),net=sum(c['net'] for c in cc),busy_span_s=round(max(e['end'] for e in ev)-min(e['start'] for e in ev),1),task_seconds=round(sum(e['end']-e['start'] for e in ev),1)))
 csvout('servers.csv',costs)
 print('servers',costs)
 print({k:sum(r[k] for r in out) for k in out[0] if isinstance(out[0][k],int)})
 print([(x,i['verdict']) for x,i in index.items()])
if __name__=='__main__':aggregate()
