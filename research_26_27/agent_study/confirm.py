from pathlib import Path as P
import csv,json,ast,collections
def rows(f):return list(csv.DictReader(open(f+'.csv',encoding='utf-8-sig')))
a=rows('checked_prefixes');T={r['id']:r for r in rows('tasks')}
z=[]
for r in a:
 if r['arm']!='B1' or r['candidate']!='1' or r['side']!='M':continue
 i=r['id'];d=P('offline_prefix')/i/r['slot'];f=d/'eval/lock.json'
 old=P('../../specduel_lite/native_full_exact/out')/r['slot']/'sdk/lock.json'
 def check(p):
  code=json.load(open(p))['code']
  return ast.get_source_segment(code,next(n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name=='check_case'))
 result='pending';new={}
 if f.exists():
  new=json.load(open(f))['metrics']['sdk']
  assert check(old)==check(d/'sdk/lock.json')
  result='pass' if new['faith'] else 'fail'
 z.append(dict(id=i,repo=r['repo'],focus=T[i]['focus'],before=r['status'],keep=r['latest_needed'],first_false=int(r['first_false'])+1,after=result,gold=new.get('gold_kind'),mutant=new.get('mutant_kind'),controls=str(new.get('controls','')),slot=r['slot']))
assert len(z)==30
z.sort(key=lambda r:int(r['id']))
with open('offline_check.csv','w',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
print(collections.Counter(r['after'] for r in z),'focus',sum(int(x['focus']) for x in z))
print([(x['id'],len(list((P('offline_prefix')/x['id']).rglob('*gpt-6-luna/*.json'))))for x in z if x['after']!='pass'])
