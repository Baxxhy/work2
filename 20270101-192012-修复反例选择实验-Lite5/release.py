"""Export the completed, locked run. Generated code is inspected, never run here."""
import json,csv,shutil,ast,re,hashlib,sys
from pathlib import Path
from datetime import datetime,timezone,timedelta
from replay_select import names,read
R=Path(__file__).resolve().parent
out=Path(sys.argv[1])/R.name
out.mkdir(parents=True,exist_ok=True)
def store(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=1)+'\n')
def transfer(p):
 dest=out/p.relative_to(R)
 dest.parent.mkdir(parents=True,exist_ok=True)
 if p.name.endswith('.request.json'):
  x=read(p);d=x['data']
  if 'visible_source' in d:d['source_sha256']=hashlib.sha256(d.pop('visible_source').encode()).hexdigest()
  store(dest,x)
 elif p.suffix=='.log' and p.parent.parent.name=='cases':
  dest.write_text('\n'.join(l for l in p.read_text().splitlines() if l.startswith(('tmpfs ','scored ')))+'\n')
 else:shutil.copyfile(p,dest)
for name in ['METHOD.md','ANALYSIS.md','protocol.json','results.csv','calls.csv','online-events.json','score-events.json','frozen.json','verify.py','replay_select.py','release.py','summarize.py','check_pair.py','logs/paired.log','logs/regression.log','logs/interface.log','logs/current.json','logs/historical.json']:
 transfer(R/name)
for p in (R/'scripts').glob('*.py'):transfer(p)
for k in names:
 for p in (R/'cases'/k).iterdir():
  if p.suffix in ('.json','.py','.log'):transfer(p)
for h in ('4x3090','local','qmx'):
 lines=(R/'logs'/(h+'.ping')).read_text().splitlines()
 assert lines[0]=='codex-cli 0.167.2' and 'Logged in' in lines[1]
 store(out/'logs'/(h+'-preflight.json'),dict(verified_login=True,cli=lines[0],transport_sha=lines[3].split()[0],calls=[ast.literal_eval(l[7:]) for l in lines if l.startswith('SDK OK ')]))
 transfer(R/'logs'/(h+'.deploy'))
(out/'logs'/'execution.log').write_text('\n'.join(l for l in (R/'logs/formal.log').read_text().splitlines() if l.startswith(('online ','score ','DONE ')))+'\n')
def rows(n):return list(csv.DictReader((R/n).open(encoding='utf-8-sig')))
r=rows('results.csv');calls=rows('calls.csv')
def total(k):return sum(int(v[k]) for v in r)
def met(k):return f'{total(k)}/5 ({total(k)*20}%)'
def table(header,rs):return '|'+ '|'.join(header)+'|\n|'+'---|'*len(header)+'\n'+''.join('|'+ '|'.join(map(str,row))+'|\n' for row in rs)
summary=table(['方法','Faithfulness ↑','Detection ↑','False Alarm ↓'],[[name,*[met(k+'_'+m) for m in ('faith','detect','alarm')]]for k,name in [('A','A 冻结初稿'),('B','B 普通 Self-Refine'),('C','C 修复后证据选择')]])
details=table(['任务','A','B','C','去重新输入','新分歧','旧规则会选','修复版选中'],[[f"[{v['case']}](cases/{v['case']}/matrix.json)",v['A_summary'],v['B_summary'],v['C_summary'],v['new_comparable'],v['split'],v['old_select'] or '无',v['selected'] or '无']for v in r])
events=read(R/'online-events.json')+read(R/'score-events.json')
start=read(R/'protocol.json')['start'];end=max(x['end'] for x in events)
def display(t):return datetime.fromtimestamp(t,timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
fleet=[]
for h in ['4x3090','qmx','local']:
 es=[x for x in events if x['host']==h];cs=[x for x in calls if x['host']==h]
 peak=max(sum(x['start']<=t['start']<x['end'] for x in es)for t in es)
 fleet.append([h,', '.join(x['case'] for x in es if x['phase']=='online'),peak,len(cs),sum(int(x['net'])for x in cs),round(max(x['end'] for x in es)-min(x['start'] for x in es),1),sum(not x['ok'] for x in es)])
servers=table(['主机','任务','峰值槽位','调用','净 Token','活动跨度（秒）','作业失败'],fleet)
net=sum(int(x['net']) for x in calls)
assert all(not x['selected'] for x in r)
assert all(read(R/'frozen.json')[x['slot']]['B']==read(R/'frozen.json')[x['slot']]['C'] for x in r)
print(summary,details,servers,net,display(start),display(end))
(out/'RESULTS.md').write_text(summary+'\n'+details+'\n'+servers+f"""
北京时间 {display(start)} 至 {display(end)}。从锁定方法到最后一份评分返回用时 {end-start:.1f} 秒。正式执行共 {len(calls)} 次不同请求，净 Token 为 {net:,}，不重复计算两臂共享的调用。另有 6 次连通性探针。使用相同模型、预算和编辑权限。A 为本分支已存初稿与历史官方评分。B 和 C 的同一代码按相同条件只计一次官方执行。归档含逐题执行日志、受控模型请求、模型响应、测试、回放和官方指标。

每题 A.py、B.py、C.py 为落盘代码，N1 为候选，N2 为独立核验，B3 与 C3 为修订记录。matrix.json 为实际判决，repeat.json 为第二次观测，B-replay.json 与 C-replay.json 为修订后回放，score.json 为官方评分。核验用 python -B verify.py。
""")
for p in out.rglob('*'):
 if p.is_file():
  txt=p.read_text()
  assert not re.search(r'(?:sk-[a-zA-Z0-9_-]{18}|gh[pousr]_[A-Za-z0-9]{10}|BEGIN [A-Z]+ PRIVATE KEY|Bearer [a-zA-Z0-9_-]{12}|://[^ /]+:[^ /]+@|/root/\.codex|/home/\w+|/root/\w+|/run/[^ ]+\.sock|[0-9]{1,3}(?:\.[0-9]{1,3}){3}:\d+|api_key\s*=|access_token\s*=)',txt,re.I),p
