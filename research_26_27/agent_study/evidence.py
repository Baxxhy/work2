import csv,json,collections
from pathlib import Path as P
D=P('../../specduel_lite')
N=D/'native_full_exact/history/notes.txt'
H=json.load(open(D/'native_history_238/hits.json'))
R={x['id']:x for x in csv.DictReader(open('tasks.csv',encoding='utf-8-sig'))}
T=[]
for l in N.read_text().splitlines():
 i,c,f,n,summary=l.split(maxsplit=4);n=int(n)
 paths=[(j,v) for j,v in enumerate(H[i],1) if v['file'].endswith(f) and f!='-']
 near=[j for j,v in paths if v['line']<=n<v['line']+len(v['body'].splitlines()) and 'excerpt omitted' not in v['body']]
 T.append(dict(**R[i],evidence=c,source=f,line=n,file_rank=str([j for j,v in paths]),line_rank=str(near),note=summary))
with open('history57.csv','w',encoding='utf-8-sig') as g:
 w=csv.DictWriter(g,fieldnames=list(T[0]));w.writeheader();w.writerows(T)
for tag,sub in [('all',T),('A',[x for x in T if x['evidence']=='A']),('7',[x for x in T if int(x['id']) in (53,112,164,167,168,219,265)])]:
 print(tag,len(sub),sum(x['file_rank']!='[]' for x in sub),sum(x['line_rank']!='[]' for x in sub))
 for x in sub:
  if tag!='all':print(x['id'],x['file_rank'],x['line_rank'],*[x['B'+str(j)+'M'] for j in range(2,6)])
 print('any M',sum(any(x[f'B{j}M']=='faith' for j in range(2,6)) for x in sub),'all M',sum(all(x[f'B{j}M']=='faith' for j in range(2,6)) for x in sub))
for j in range(1,6):
 print(j,collections.Counter((x['B1M'],x[f'B{j}M']) for x in R.values() if x['common']=='1' and (x['B1M']=='faith')!=(x[f'B{j}M']=='faith')))
