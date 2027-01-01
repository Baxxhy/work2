import csv,json,gzip,ast,textwrap,functools
from pathlib import Path as P
D=P('../../specduel_lite/native_full_exact/history')
I=json.load(open(D/'inventory.json'))
G={x['instance']:k for k,x in I.items()}
R={x['id']:G[x['instance']] for x in csv.DictReader(open('tasks.csv',encoding='utf-8-sig'))}
@functools.lru_cache(2)
def fs(g):return json.loads(gzip.decompress((D/f'corpus/{g}.gz').read_bytes()))
res={};idx=[]
for r in csv.DictReader(open('retrieval.csv',encoding='utf-8-sig')):
 i=r['id'];g=R[i];f=r['file'];s=fs(g)[f].splitlines();l=int(r['lineno']);lo=int(r['start']);hi=int(r['end'])
 kind="original"
 if not lo:
  n=min((n for n in ast.walk(ast.parse("\n".join(s))) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith("test") and n.lineno<l<=n.end_lineno),key=lambda n:n.end_lineno-n.lineno)
  lo=min([n.lineno]+[v.lineno for v in n.decorator_list]);hi=n.end_lineno
  kind="containing_test"
 b='\n'.join(s[lo-1:hi]).rstrip()
 try:ast.parse(textwrap.dedent(b));ok=True
 except SyntaxError:
  node=ast.parse("if True:\n"+b).body[0].body[0]
  b=ast.unparse(node)
  assert ast.dump(ast.parse(b).body[0])==ast.dump(node)
  ok=True;kind+="_unparse"
 res.setdefault(i,[]).append(dict(file=f,lo=lo,hi=hi,line=l,body=b,syntax=ok,extraction=kind))
 idx.append(ok)
print('parse',sum(idx),len(idx),'over2400',sum(len(x['body'])>2400 for y in res.values() for x in y))
P('full_blocks.json').write_text(json.dumps(res,ensure_ascii=False))
