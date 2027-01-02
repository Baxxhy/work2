from archive import *
from collections import defaultdict
from datetime import datetime,timezone
events=defaultdict(list)
def add(stage,h,t,dt,n=0):
 events[stage,h].append((t,t+dt,n))
for p in Path('results/replies').glob('*.json'):
 r=read(p);u=r['usage']
 if u:add('model',r['host'],r['start'],r['elapsed'],u['input']+u['output']-u['cached'])
for p in Path('results/visible').glob('*.json'):
 for h,t,dt,ok in read(p)['tries']:add('visible',h,t,dt)
for v in (1,2,3):
 for p in Path('results/score'+str(v)).glob('*.json'):
  r=read(p);t=r['start']
  for h,dt,status in r['tries']:
   add('grade'+str(v),h,t,dt);add('grades_combined',h,t,dt);t+=dt
rows=[]
def stamp(t):return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec='seconds')
for (s,h),ev in sorted(events.items()):
 a=min(x for x,y,z in ev);b=max(y for x,y,z in ev)
 rows.append(dict(stage=s,host=h,dispatches=len(ev),peak=max(sum(x<=t<y for x,y,z in ev) for t,_,_ in ev),start=stamp(a),end=stamp(b),wall=round(b-a,2),seconds=round(sum(y-x for x,y,z in ev),2),net=sum(z for x,y,z in ev)))
dump('results/costs.csv',rows)
