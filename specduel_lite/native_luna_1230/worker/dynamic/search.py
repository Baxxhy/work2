"""Line-addressed replacement limited to the bound entry."""
import ast,textwrap

def catalog(info):
    lines=info['source'].splitlines()
    if not lines or not info['file'].endswith('.py'):return {}
    skip=set()
    try:
        node=ast.parse(textwrap.dedent(info['source'])).body[0]
        doc=node.body[0]
        if isinstance(doc,ast.Expr) and isinstance(doc.value,ast.Constant):
            skip.update(range(doc.lineno,doc.end_lineno+1))
    except (IndexError,SyntaxError,AttributeError):pass
    return {str(i):line for i,line in enumerate(lines,1) if i not in skip and line.strip() and not line.lstrip().startswith('#')}

def patch(info,action):
    choices=catalog(info)
    start=action['first']
    end=action['last'] or start
    if start not in choices or end not in choices:raise ValueError('unknown source line')
    lo=int(start)-1
    hi=int(end)
    if hi<=lo or hi-lo>20:raise ValueError('invalid line span')
    lines=info['source'].splitlines(True)
    old=''.join(lines[lo:hi])
    margin=old[:len(old)-len(old.lstrip())]
    new=textwrap.indent(textwrap.dedent(action['replacement'].strip('\n')),margin)
    if old.endswith('\n') and new:new+='\n'
    if old.rstrip()==new.rstrip():raise ValueError('unchanged code')
    if len(new)>2400:raise ValueError('edit too large')
    changed=''.join(lines[:lo])+new+''.join(lines[hi:])
    ast.parse(textwrap.dedent(changed))
    return dict(source=info['source'],path='/testbed/'+info['file'],start=info['start_line'],
                offset=sum(len(k) for k in lines[:lo]),old=old,new=new,line=lo+info['start_line'])
