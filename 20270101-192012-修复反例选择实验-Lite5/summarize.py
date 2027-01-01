import csv,json,hashlib,sys,ast
from pathlib import Path
from replay_select import names,read,audit
R=Path(__file__).resolve().parent
H=Path(sys.argv[1])
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n')
def label(m):
 if m['broken'] or m['missing']:return '损坏或缺交'
 return '通过' if m['faith'] else '、'.join(n for n,val in [('漏检',not m['detect']),('原版误拒',m['gold']),('对照误拒',m['cross'])] if val)
def csvsave(name,rows):
 with (R/name).open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.DictWriter(fp,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
events=read(R/'online-events.json')
rows=[];trace={};calls=[]
for name in names:
 p=R/'cases'/name
 base=read(H/'cases'/name/'scores.json')['A']
 save(p/'baseline.json',base)
 slot=next(s for s,h in read(R/'frozen.json').items() if h['A']==base['sha'])
 host=next(x['host'] for x in events if x['case']==name and x['ok'])
 row=dict(case=name,slot=slot,host=host)
 r=read(p/'matrix.json')
 t=trace[name]=audit(p/'matrix.json',False)
 row.update(proposed=sum(bool(read(p/'N1.json')['reply']['x'+str(i)].strip()) for i in range(1,7)),new_comparable=sum(x['new'] and x['comparable'] for x in r),split=sum(bool(x['pairs']) and x['new'] for x in r),old_select=','.join(t['before']),selected=','.join(t['after']))
 for k,m in dict(A=base,**read(p/'score.json')).items():
  row.update({k+'_faith':int(m['faith']),k+'_detect':int(m['detect']),k+'_alarm':int(m['gold'] or m['cross']),k+'_summary':label(m)})
 for k in 'BC':
  rep=read(p/(k+'-replay.json'))
  row[k+'_replay_fixed']=sum(v['fixed'] for v in rep['verdicts'].values())
  row[k+'_replay_regressed']=sum(v['regressed'] for v in rep['verdicts'].values())
 for k in ['N1','N2','B3','C3']:
  l=read(p/(k+'.json'))['cost']
  if l:calls.append(dict(case=name,host=host,stage=k,net=l['input']-l['cached']+l['output'],**l))
 rows.append(row)
csvsave('results.csv',rows);csvsave('calls.csv',calls);save(R/'logs/current.json',trace)
