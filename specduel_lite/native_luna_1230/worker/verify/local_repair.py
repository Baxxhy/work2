"""Small test transformations requiring both a concrete failure and a successful independent replay."""
import ast
from engine import valid
from evidence import match
from pipeline import validate

def check_tree(src):
    tree=ast.parse(src)
    fn,=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name=='check_case']
    return tree,fn

def calls(node):
    return any(isinstance(z,ast.Call) and isinstance(z.func,ast.Name) and z.func.id=='target' for z in ast.walk(node))

def prestate_edits(src):
    """If the tested operation changes its receiver, a guard on it can become vacuous."""
    tree,fn=check_tree(src)
    steps=[k for k,node in enumerate(fn.body) if calls(node)]
    if len(steps)!=1:return
    i=steps[0]
    names={'case'}
    for st in fn.body[:i]:
        if isinstance(st,(ast.Assign,ast.AnnAssign)):
            names.update(z.id for z in ast.walk(st) if isinstance(z,ast.Name) and isinstance(z.ctx,ast.Store))
    occupied={v.id for v in ast.walk(tree) if isinstance(v,ast.Name)}
    for guard in [x for x in fn.body[i+1:] if isinstance(x,ast.If)]:
        test=guard.test
        nodes=list(ast.walk(test))
        if any(isinstance(x,(ast.Call,ast.NamedExpr,ast.Lambda,ast.Subscript,ast.comprehension)) for x in nodes):continue
        if not any(isinstance(x,ast.Attribute) for x in nodes):continue
        if not {x.id for x in nodes if isinstance(x,ast.Name)}<=names:continue
        sym='_prior_condition_'+str(guard.lineno)
        if sym in occupied:continue
        # Keep case factories byte-identical, including dynamically defined argument types.
        rows=src.splitlines(True)
        offset=fn.body[i].lineno-1
        if guard.lineno!=test.end_lineno or test.lineno!=guard.lineno:continue
        raw=rows[guard.lineno-1].encode()
        rows[guard.lineno-1]=(raw[:test.col_offset]+sym.encode()+raw[test.end_col_offset:]).decode()
        rows.insert(offset,' '*fn.body[i].col_offset+sym+' = '+ast.unparse(test)+'\n')
        yield ''.join(rows),dict(kind='capture_before_call',line=guard.lineno)

def new_input_assertion(src,old,lineno):
    """Only standalone new assertions over pre-existing inputs qualify as fixture restrictions."""
    tree,fn=check_tree(src)
    _,old_fn=check_tree(old)
    nodes=[v for v in fn.body if isinstance(v,ast.Assert) and v.lineno==lineno]
    if len(nodes)!=1:return None
    node=nodes[0]
    if calls(node) or any(ast.dump(v.test)==ast.dump(node.test) for v in ast.walk(old_fn) if isinstance(v,ast.Assert)):return None
    inputs={'case'}
    for st in fn.body:
        if st is node:break
        if isinstance(st,ast.Assign) and not calls(st):
            rhs=list(ast.walk(st.value))
            if any(isinstance(v,ast.Call) for v in rhs):continue
            if {v.id for v in rhs if isinstance(v,ast.Name)}<=inputs:
                inputs.update(v.id for v in st.targets if isinstance(v,ast.Name))
    referred={v.id for v in ast.walk(node.test) if isinstance(v,ast.Name)}
    if not referred or not referred<=inputs:return None
    rows=src.splitlines(True)
    return ''.join(rows[:node.lineno-1]+rows[node.end_lineno:])

def unexpected(arena,old,src,guards):
    """Find a previously passing input that a revision newly rejects on BOTH unchanged outcomes."""
    cur=arena.replay(src)
    if not valid(cur):return None
    for x,y in zip(old['rows'],cur['rows']):
        if x['v']!='P' or y['v']!='R' or not y.get('test_rejection') or not match(x,y):continue
        for g in guards:
            z=arena.replay(src,g['edit'])
            if not valid(z) or len(z['rows'])<=x['i']:continue
            other=z['rows'][x['i']]
            if not match(y,other) or other.get('v')!='R' or y.get('failure_line')!=other.get('failure_line'):continue
            if not y.get('out') or y['out']!=other.get('out') or y.get('after')!=other.get('after'):continue
            return dict(index=x['i'],line=y['failure_line'])
    return None

def controls(arena,seed,old,candidate,guards):
    edits=[]
    for _ in range(3):
        problem=unexpected(arena,old,candidate,guards)
        if not problem:break
        repaired=new_input_assertion(candidate,seed,problem['line'])
        if not repaired:break
        run,reason=validate(arena,repaired,old,guards,len(old['rows']))
        if not run:break
        edits.append(dict(kind='input_restriction',**problem,check=reason))
        candidate=repaired
    if unexpected(arena,old,candidate,guards) and edits:return seed,[dict(kind='unresolved_control')]
    return candidate,edits
