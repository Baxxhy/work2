import ast,json,re,textwrap,hashlib,collections
from pathlib import Path as P
data=P('../../dataset/SpecGuardBench/data/full_set.jsonl')
assert hashlib.sha256(data.read_bytes()).hexdigest()=='fbd42660d3fa1dd47a7adfd2461318e54aecf437181419995c374229f92bbf5c'
def source(x,f):
 b=x['gold_patch'].split('+++ a/'+f+'\n')[-1].split('diff --git')[0]
 src={}
 for l in b.splitlines():
  if l.startswith('@@'):t=int(l.split('+')[1].split(',')[0].split()[0])
  elif l.startswith((' ','+')):src[t]=l[1:];t+=1
 return src
def owner(src,j):
 start=j
 while start-1 in src:start-=1
 end=j
 while end+1 in src:end+=1
 defs=[t for t in range(start,j+1) if re.match(r'\s*(?:async )?def ',src[t])]
 opts=[]
 for t in defs:
  indent=len(src[t])-len(src[t].lstrip())
  if any(len(src[a])-len(src[a].lstrip())<=indent and re.match(r"\s*(?:async )?(?:class|def) ",src[a]) for a in defs if t<a<=j):continue
  stop=next((a for a in range(j+1,end+1) if src[a].strip() and len(src[a])-len(src[a].lstrip())<=indent and re.match(r"\s*(?:async )?(?:class|def) ",src[a])),end+1)
  lines=[src[i] for i in range(t,stop)]
  while t+len(lines)>j:
   try:node=ast.parse(textwrap.dedent('\n'.join(lines))).body[0];break
   except (SyntaxError,IndexError):lines.pop()
  else:continue
  if not hasattr(node,'name'):continue
  if t+node.end_lineno-1>=j:opts.append(node.name)
 return '.'.join(opts)
audit=[];chosen=[]
for i,x in enumerate(map(json.loads,data.open()),1):
 s=x['spec'];p=x['mutant_patch']
 fn=set((m['file'].removeprefix('/testbed/'),m['function']) for m in s['code_mapping'] if m['function']!='module-level import')
 row=dict(line=i,iid=x['instance_id'],sid=s['spec_id'],mapping=sorted(fn))
 audit.append(row)
 if len(fn)!=1:row['status']='multi';continue
 f,g=next(iter(fn))
 files=re.findall(r'^--- a/(.*)',p,re.M)
 if files!=[f]:row.update(status='file',actual=files);continue
 src=source(x,f);edits=set()
 for h in p.split('@@ -')[1:]:
  j=int(h.split(',')[0]);prev=None
  for l in h.splitlines()[1:]:
   if l.startswith(('-',' ')) and src.get(j)!=l[1:]:print('context',i,j);src[j]=l[1:]
   if l.startswith('-'):edits.add(j);prev=j
   if l.startswith(' '):prev=None
   if l.startswith('+'):edits.add(prev or j)
   if l.startswith(('-',' ')):j+=1
 names={owner(src,j) for j in edits}
 row.update(actual=sorted(names),lines=sorted(edits))
 # Hand-checked insertions at the end of the function and removal of a decorator.
 if i in (32,70,73,139,212,230):
  row['boundary_review']='decorator' if i==73 else 'trailing insertion'
  names={g};row['actual']=[g]
 if len(names)==1 and next(iter(names)) and (g==next(iter(names)) or g.endswith('.'+next(iter(names)))):
  row['status']='exact';chosen.append(x)
 else:
  row['status']='different_function';print(i,g,names,sorted(edits)[:6],re.findall('@@ .*',p)[0][:65])
print(collections.Counter(r['status'] for r in audit))
P('mapping.json').write_text(json.dumps(audit,indent=1))
P('exact.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in chosen))
