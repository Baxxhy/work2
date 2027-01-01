"""Choose a prefix from the generated Python source and natural-language requirement."""
import ast,re
import numpy as np

def terms(s):
    return set(re.findall('[a-z]+|[0-9]+',s.lower()))-set('the a an of and or to is are in for when with args kwargs self true false none'.split())

def expressions(code):
    root=ast.parse(code)
    fn=next(n for n in root.body if isinstance(n,ast.FunctionDef) and n.name=='build_cases')
    out=[]
    def visit(nodes,defs,context):
        for n in nodes:
            if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
                defs[n.targets[0].id]=n.value
            if isinstance(n,ast.Expr) and isinstance(n.value,ast.Yield):
                if n.value.value is None:raise ValueError
                out.append(context+ast.unparse(n.value.value))
            elif isinstance(n,ast.For):
                src=defs.get(n.iter.id,n.iter) if isinstance(n.iter,ast.Name) else n.iter
                if not isinstance(src,(ast.Tuple,ast.List)) or n.orelse:raise ValueError
                for el in src.elts:
                    if isinstance(el,ast.Starred):raise ValueError
                    visit(n.body,defs.copy(),context+ast.unparse(n.target)+'='+ast.unparse(el)+' ')
                    if len(out)>128:raise ValueError
            elif isinstance(n,ast.With):visit(n.body,defs.copy(),context)
            elif isinstance(n,ast.Try) and not(n.orelse or n.finalbody and any(isinstance(t,ast.Yield) for t in ast.walk(n.finalbody[0]))):
                if any(isinstance(t,(ast.Yield,ast.YieldFrom)) for h in n.handlers+n.finalbody for t in ast.walk(h)):raise ValueError
                visit(n.body,defs.copy(),context)
            elif any(isinstance(t,(ast.Yield,ast.YieldFrom,ast.Break,ast.Continue,ast.Return)) for t in ast.walk(n)):raise ValueError
    visit(fn.body,{},'')
    return out

def choices(req,code,position=False):
    try: seq=expressions(code)
    except (ValueError,StopIteration,SyntaxError,RecursionError):return [],[]
    if not 2<=len(seq)<=128:return [],[]
    R=terms(req)
    T=[terms(s) for s in seq]
    rows=[]
    for i in range(1,len(seq)):
        prev=set.union(*T[:i])
        rest=set.union(*T[i:])
        new=rest-prev
        row=[np.log1p(i),i/len(seq),np.log1p(len(seq)-i)]
        if not position:
            row+=[len(R&prev)/max(1,len(R)),len(new&R),len(new-R),len(T[i]-prev),
                  len(T[i]&R),len(R),code.count('assert '),len(code)/1000,
                  len(seq[i])/100,len(T[i]&T[i-1])/max(1,len(T[i]|T[i-1]))]
            for pat in [r'\bnone\b',r'\b(?:inf|nan|invalid|empty|missing|unknown|error|bad)\b',r'\[\]|\(\)|\{\}|\x27\x27',r'\b0\b',r'-\d',r'\b(?:true|false)\b']:
                hit=lambda s:bool(re.search(pat,s,re.I))
                row.append(int(any(map(hit,seq[i:])) and not hit(req) and not any(map(hit,seq[:i]))))
        rows.append(row)
    return seq,np.array(rows)

def select(model,rows):
    if not len(rows):return None
    p=model.predict_proba(rows)
    v=p[:,list(model.classes_).index(1)]-p[:,list(model.classes_).index(-1)]
    return int(v.argmax()+1) if v.max()>0 else None

def apply(code,k):
    if k is None:return code
    if code.count('build_cases')!=1 or '_uncapped_cases' in code or 'def build_cases(' not in code:raise ValueError
    assert 0<k<len(expressions(code))
    return code.replace('def build_cases(','def _uncapped_cases(')+f'''

def build_cases():
    from itertools import islice
    stream = iter(_uncapped_cases())
    try:
        yield from islice(stream, {k})
    finally:
        if hasattr(stream, 'close'):
            stream.close()
'''
