"""Run both selectors against the identical observations without model calls."""
import ast,json,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
names=['G024','G036','M042','M039','G086']
def read(p):return json.loads(p.read_bytes())
source=(root/'scripts/method.py').read_text()
node=next(n for n in ast.parse(source).body if getattr(n,'name',None)=='select')
scope={}
exec(compile(ast.Module(body=[node],type_ignores=[]),'method.py','exec'),scope)
select=scope['select']
def previous(rows):
 covered=set();keep=[]
 for _ in range(3):
  pool=[r for r in rows if r['new'] and r.get('label') in ('Allowed','Forbidden') and set(r['pairs'])-covered]
  if not pool:break
  r=max(pool,key=lambda r:len(set(r['pairs'])-covered)/r['cost'])
  keep.append(r['id']);covered.update(r['pairs'])
 return keep
def audit(fp,history):
 rows=read(fp)
 for x in rows:
  e={'Allowed':'Pass','Forbidden':'Reject'}.get(x.get('label'))
  assert x['wrong']==bool(e and e!=x.get('V0'))
 before,after=previous(rows),select(rows)
 assert {r['id'] for r in rows if r.get('selected')}==set(before if history else after)
 assert all(r['wrong'] and r['comparable'] and r['new'] and r['V0'] in ('Reject','Pass') for r in rows if r['id'] in after)
 return dict(matrix_hash=hashlib.sha256(fp.read_bytes()).hexdigest(),before=before,after=after,rows=[{k:r.get(k) for k in ['id','new','comparable','V0','V1','V2','pairs','label','wrong','cost']} for r in rows if r['pairs'] or r['wrong']])
if __name__=='__main__':
 data={k:audit(Path(sys.argv[1])/'cases'/k/'matrix.json',len(sys.argv)>2) for k in names}
 print(json.dumps(data,indent=1))
