from evidence import *
import ast,textwrap,gzip,functools,collections
I=json.load(open(D/'native_full_exact/history/inventory.json'))
G={x['instance']:k for k,x in I.items()}
@functools.lru_cache(2)
def fs(g):return json.loads(gzip.decompress((D/f'native_full_exact/history/corpus/{g}.gz').read_bytes()))
@functools.lru_cache(120)
def astlines(g,f):
 t=fs(g)[f];nodes={}
 try:
  for n in ast.walk(ast.parse(t)):
   if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith('test'):
    nodes[n.lineno]=(min([v.lineno for v in n.decorator_list]+[n.lineno]),n.end_lineno)
 except SyntaxError:pass
 return nodes
out=[];A={x['id']:x for x in T}
for i in sorted(H,key=lambda k:G[R[k]['instance']]):
 g=G[R[i]['instance']];a=A.get(i)
 for rank,v in enumerate(H[i],1):
  l=v['line'];f=v['file'];b=v['body'];lines=fs(g)[f].splitlines();lo,hi=astlines(g,f).get(l,(0,0))
  code='\n'.join(lines[lo-1:hi]).rstrip()
  try:ast.parse(textwrap.dedent(b));parse=1
  except SyntaxError:parse=0
  ref=a and f.endswith(a['source']) and a['source']!='-'
  same=bool(ref and lo<=int(a['line'])<=hi)
  out.append(dict(id=i,rank=rank,file=f,lineno=l,start=lo,end=hi,parse=parse,whole=int(bool(code and code in b)),shortened=int('excerpt omitted' in b),ref_file=int(bool(ref)),ref_test=int(same),ref_line=int(bool(same and lines[int(a['line'])-1].strip() in b)),score=v['score']))
with open('retrieval.csv','w',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
print('all',len(out),[(k,sum(r[k] for r in out))for k in ['parse','whole','shortened']],sum(not r['start'] for r in out))
for ids in [R,A,{k for k,a in A.items() if a['evidence']=='A'}]:
 print('tasks',len(ids),[(k,len({r['id'] for r in out if r['id'] in ids and r[k]})) for k in ['ref_file','ref_test','ref_line']],len({r['id'] for r in out if r['id'] in ids and not r['parse']}))
print([(r['id'],r['ref_line'])for r in out if r['ref_test']])
