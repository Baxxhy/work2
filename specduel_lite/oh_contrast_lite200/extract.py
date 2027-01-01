"""Retrieval over a single visible checkout. No imports from the checkout."""
import ast
import json
import math
import re
import tokenize
from collections import Counter
from pathlib import Path
from retrieve import _sources, _short, _words, _dotted


def terms(text):
    return set(_words(text)) | set(re.findall(r'\b[a-zA-Z_][a-zA-Z_0-9]*_[a-zA-Z_0-9]+\b', text.lower()))


def defs(root, path, query, calls, phrases):
    parts = list(path.relative_to(root).with_suffix('').parts)
    if parts[0] == 'src' and len(parts)>1 and not (root/'src/__init__.py').is_file():
        parts.pop(0)
    if (root/'__init__.py').is_file():
        parts.insert(0, root.name)
    if parts[-1]=='__init__': parts.pop()
    if not parts: return
    with tokenize.open(path) as stream:
        source=stream.read()
    tree=ast.parse(source)
    lines=source.splitlines()
    def walk(body,prefix=''):
        for node in body:
            cls=isinstance(node,ast.ClassDef)
            if not cls and not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
                continue
            qual=prefix+node.name
            if cls:
                yield from walk(node.body,qual+'.')
                init=next((n for n in node.body if isinstance(n,ast.FunctionDef) and n.name=='__init__'),None)
                head=qual+('('+ast.unparse(init.args)+')' if init else '')
            else:
                head=qual+'('+ast.unparse(node.args)+')'
            raw=ast.get_docstring(node) or ''
            docs=terms(raw)&query
            decl=terms(head)&query
            start=node.lineno
            if raw: start=node.body[0].end_lineno
            actions=lines[start:node.end_lineno] if not cls else []
            impl=terms(' '.join(actions))&query
            exprs=set()
            if not cls and calls:
                exprs={_dotted(n.func).split('.')[-1] for n in ast.walk(node) if isinstance(n,ast.Call)} & calls
            facets=decl|docs|impl
            doc=' '.join(raw.lower().split())
            phrase=max((len(g.split()) for g in phrases if g in doc),default=0)
            def evidence(block, limit):
                best=sorted(((len(terms(l)&query)+2*any((c+'(') in l for c in exprs),i,l.strip())
                             for i,l in enumerate(block) if l.strip() and not l.lstrip().startswith('#')),
                            key=lambda r:(-r[0],r[1]))[:limit]
                return [_short(line,138) for score,i,line in sorted(best,key=lambda q:q[1]) if score>0]
            info={'id':'.'.join(parts)+':'+qual, 'file':str(path.relative_to(root)), 'line':node.lineno,
                  'signature':_short(head,225),'doc':_short(raw,220),'contract':evidence(raw.splitlines(),2) if docs else [],
                  'sites':evidence(actions,4) if impl or exprs else []}
            yield info,facets,decl,docs,impl,phrase,exprs
    yield from walk(tree.body)


def expand(root, request, limit=5):
    assert set(request)=={'requirement','options'}
    text=request['requirement']
    query=terms(text)
    calls=set(re.findall(r'([A-Za-z_]\w*)\s*\(',text))
    phrases={' '.join(text.lower().split()[i:i+n]) for n in (4,7) for i in range(len(text.split())-n+1)}
    items={}
    df=Counter()
    skipped=0
    for path in _sources(root):
        try:
            for rec in defs(root,path,query,calls,phrases):
                obj,facets,*_=rec
                if obj['id'] in items: continue
                df.update(facets)
                items[obj['id']]=rec
        except (OSError,UnicodeError,SyntaxError,ValueError,RecursionError,LookupError):
            skipped+=1
    idf={w:math.log((len(items)+1)/(df[w]+1))+1 for w in query}
    def score(rec):
        obj,facets,decl,docs,impl,phrase,exprs=rec
        contract=sum(idf[w]*(1+0.55*(w in decl)+0.35*(w in docs)+0.25*(w in impl))
                     for w in sorted(facets))
        return contract + 3.5*phrase + 9*len(exprs)
    old=request['options']
    seen={(v.get('file'),v.get('line')) for v in old}
    ids={v['id'] for v in old}
    pool={v['id']:items[v['id']][0] if v['id'] in items else v for v in old}
    # Retain all original entries. Interleave text relevance and evidence at call sites.
    candidates=[r for r in items.values() if r[0]['id'] not in ids and
                (r[0]['file'],r[0]['line']) not in seen and (r[1] or r[-1])]
    full=sorted(candidates,key=lambda r:(-score(r),r[0]['id']))
    sites=sorted((r for r in candidates if r[4] or r[-1]),key=lambda r:(
        -sum(idf[w] for w in sorted(r[4]))-10*len(r[-1])-score(r)*.35,r[0]['id']))
    for i in range(limit):
        for ranked in (full,sites):
            if i<len(ranked) and len(pool)<len(ids)+limit:
                obj=ranked[i][0]
                pool[obj['id']]=obj
    return dict(pool=list(pool.values()),indexed=len(items),skipped=skipped)

if __name__=='__main__':
    print(json.dumps(expand(Path('/testbed'),json.loads(Path('/tmp/query.json').read_bytes()))))
