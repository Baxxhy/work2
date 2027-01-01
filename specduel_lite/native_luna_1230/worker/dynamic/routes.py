"""Read candidate definitions for dead entry points only, without a model-driven search loop."""
import json, re, shlex
from evidence import snippet

def dead(run):
    return not run['target']['file'] or all(r.get('v')=='R' and any('raises' in x for x in r.get('out',[])) for r in run['rows'])

def choices(arena,run,R):
    name=run['target']['qualname'].split(':')[-1].split('.')[-1]
    if not name.isidentifier():return []
    # Limit lookup to a bound symbol; rank overlapping public identifiers in its local context.
    cmd="rg --no-heading -n -g '*.py' -g '!**/tests/**' "+shlex.quote(r'^\s*(?:async\s+)?def\s+'+name+r'\s*\(')+' . | head -40'
    matches=arena.shell(cmd)['text']
    terms=set(re.findall(r'[A-Za-z_]\w{3,}',R.lower()))
    candidates=[]
    for item in matches.splitlines():
        m=re.match(r'^\./([\w./+-]+\.py):(\d+):',item)
        if not m:continue
        rel,num=m[1],int(m[2])
        if '..' in rel.split('/') or rel.startswith('/'):continue
        candidates.append((rel,num))
    if not candidates:return []
    paths=list(dict.fromkeys(a for a,b in candidates))[:20]
    extract="""import ast,sys,json
for fname in sys.argv[1:]:
 try: raw=open(fname).read(); tree=ast.parse(raw)
 except Exception:continue
 lines=raw.splitlines()
 for cl in [tree]+[n for n in ast.walk(tree) if isinstance(n,ast.ClassDef)]:
  for n in cl.body:
   if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==NAME:
    doc=(ast.get_docstring(n) or '')[:140]
    body=lines[n.lineno-1:n.end_lineno]
    preview=' '.join([body[0],doc,' '.join(body[-4:])])[:420]
    print(json.dumps([fname,getattr(cl,'name',''),preview]))
""".replace('NAME',repr(name))
    raw=arena.shell('python -c '+shlex.quote(extract)+' '+shlex.join(paths))['text']
    options=[]
    for line in raw.splitlines():
        try:path,cls,stub=json.loads(line)
        except Exception:continue
        words=set(re.findall(r'[A-Za-z_]\w{3,}',stub.lower()))
        score=len(terms & words)+2*int(path.startswith('src/'))-2*int('/_' in path)
        options.append((score,dict(path=path,owner=cls,snippet=snippet(stub,380))))
    return [r for _,r in sorted(options,key=lambda a:-a[0])[:4]]
