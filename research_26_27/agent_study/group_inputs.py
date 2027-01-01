import json,csv,ast
from pathlib import Path as P
def loadcsv(k):return list(csv.DictReader(open(k+'.csv',encoding='utf-8-sig')))
diagnosis=json.load(open('../../specduel_lite/native_full_exact/scratch/diagnostic.json'))
routing={x['id']:x for x in loadcsv('routing')}
def identify(code):
 fn=next(n for n in ast.parse(code).body if getattr(n,'name','')=='build_cases')
 txt=ast.get_source_segment(code,fn)
 out=[];defined={}
 def show(n):return ' '.join(ast.get_source_segment(code,n).split())
 def visit(seq,env):
  for n in seq:
   if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
   if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):defined[n.targets[0].id]=n.value
   if isinstance(n,ast.For):
    src=defined.get(n.iter.id,n.iter)if isinstance(n.iter,ast.Name) else n.iter
    if not isinstance(src,(ast.Tuple,ast.List)):raise ValueError()
    for el in src.elts:visit(n.body,env+show(n.target)+' = '+show(el)+' ')
   elif isinstance(n,ast.Expr)and isinstance(n.value,ast.Yield):out.append((env+show(n.value.value)).strip())
   elif isinstance(n,(ast.With,ast.Try)):visit(n.body,env)
   elif any(isinstance(y,(ast.Yield,ast.YieldFrom))for y in ast.walk(n)):raise ValueError()
 try:visit(fn.body,'')
 except ValueError:out=[]
 return txt,out
reasons={i:(c,v)for i,c,v in [t.split("|")for t in P("cases30.txt").read_text().splitlines()]}
z=[]
for x in loadcsv('first_errors'):
 i=x['id'];y=diagnosis[i]['Ml'];t,f=identify(y['code']);k=int(x['keep']);b=int(x['first_false'])
 record=dict(id=i,hypothesis=reasons[i][0],advice=reasons[i][1],repo=x['repo'],target=routing[i]['target'],requirement=routing[i]['requirement'],first_detect=k,detect_expr=f[k-1] if len(f)>=b else '',first_reject=b,reject_expr=f[b-1]if len(f)>=b else '',before=x['before'],after=x['after'],mutant_error=x['mutant_error'],other_errors=x['other_errors'],original=t)
 z.append(record);print(i,record['detect_expr'][:38],record['reject_expr'][:90])
with open('input_pairs.csv','w',encoding='utf-8-sig') as g:
 w=csv.DictWriter(g,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
