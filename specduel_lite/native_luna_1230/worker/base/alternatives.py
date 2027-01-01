"""Deterministic local alternatives, prioritized by executed lines and question tokens."""
import ast,re,textwrap
from search import catalog,patch

def candidates(info,attempts,H,hit):
    body=info['source']
    vocab=set(re.findall(r'[a-z_]\w{2,}',str(H).lower()))
    priority={a['first'] for a in attempts}
    raw=textwrap.dedent(body)
    try:fn=ast.parse(raw).body[0]
    except (SyntaxError,IndexError):return
    edits=[]
    lines=raw.splitlines()
    def add(node,replacement,weight):
        if node.end_lineno!=node.lineno:return
        lineno=node.lineno
        line=lines[lineno-1]
        data=line.encode()
        tmp=(data[:node.col_offset]+replacement.encode()+data[node.end_col_offset:]).decode()
        words=set(re.findall(r'[a-z_]\w{2,}',line.lower()))
        rank=weight+min(5,len(words & vocab))+5*(str(lineno) in priority)+3*(lineno+info['start_line']-1 in hit)
        edits.append((rank,lineno,tmp))
    for node in ast.walk(fn):
        if isinstance(node,ast.Constant):
            value=node.value
            if type(value)==bool:add(node,repr(not value),5)
            if type(value)==int and abs(value)<1000000:add(node,str(value+1),6)
        elif isinstance(node,ast.If):
            add(node.test,'not ('+ast.unparse(node.test)+')',4)
        elif isinstance(node,ast.IfExp):
            add(node,ast.unparse(node.orelse),4)
        elif isinstance(node,ast.Assign) and (len(node.targets)==1 and isinstance(node.targets[0],(ast.Attribute,ast.Subscript))):
            add(node,'pass',5)
            if isinstance(node.targets[0],ast.Attribute) and isinstance(node.value,ast.Call):
                name=ast.unparse(node.targets[0])
                add(node.value,f'{name} if {name} is not None else '+ast.unparse(node.value),3)
        elif isinstance(node,ast.Expr) and isinstance(node.value,ast.Call):
            add(node,'pass',4)
        elif isinstance(node,ast.ExceptHandler) and node.type:
            add(node.type,'Exception',4)
        elif isinstance(node,ast.Compare) and len(node.ops)==1:
            add(node,'not ('+ast.unparse(node)+')',3)
        elif isinstance(node,(ast.Tuple,ast.List)) and len(node.elts)>=2 and isinstance(node.ctx,ast.Load):
            if all(isinstance(a,(ast.Name,ast.Constant)) for a in node.elts):
                add(node,ast.unparse(type(node)(elts=node.elts[::-1],ctx=ast.Load())),5)
        elif isinstance(node,ast.Subscript) and isinstance(node.slice,ast.Slice):
            add(node,ast.unparse(node.value),4)
        elif isinstance(node,ast.Return) and isinstance(node.value,ast.Name):
            add(node.value,'None',0)
    used=set()
    for _,i,new in sorted(edits,key=lambda t:-t[0]):
        if i in used:continue
        try:p=patch(info,dict(first=str(i),last=str(i),replacement=new))
        except (ValueError,SyntaxError):continue
        used.add(i)
        yield p
