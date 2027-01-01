"""Observe only the current checkout in the disposable harness. No side labels."""
import ast
import hashlib
import inspect
import json
import sys
import textwrap
import traceback
from pathlib import Path

LIMIT=48

def short(x,n=190):
    try:t=repr(x)
    except Exception:return '<'+type(x).__name__+'>'
    return t if len(t)<=n else t[:n-1]+'…'

def assertion_raise(n):
    return isinstance(n,ast.Raise) and n.exc is not None and 'AssertionError' in ast.unparse(n.exc)

def markers(src):
    checks,caught,guards=set(),set(),set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node,ast.Assert) or assertion_raise(node):checks.add(node.lineno)
        elif isinstance(node,ast.Call):
            name=getattr(node.func,'id',getattr(node.func,'attr',''))
            if name.lower().startswith(('assert','raises','warns','fail','expect')):checks.add(node.lineno)
        elif isinstance(node,ast.ExceptHandler) and node.body:
            # An expected exception can end a successful test via a return.
            caught.add(node.body[0].lineno)
        elif isinstance(node,ast.If) and any(assertion_raise(n) for n in node.body+node.orelse):
            guards.add(node.lineno)
    return checks,caught,guards

def codes_for(target):
    codes=set()
    names=[target]
    if isinstance(target,property):names.append(target.fget)
    if inspect.isclass(target):names+=[target.__init__,target.__new__]
    elif not inspect.isroutine(target):names.append(getattr(target,'__call__',None))
    for fn in names:
        try:
            for v in (fn,inspect.unwrap(fn)):
                co=getattr(v,'__code__',None)
                if inspect.iscode(co):codes.add(co)
        except Exception:pass
    return codes

def entry(target):
    if isinstance(target,property):target=target.fget
    return (getattr(target,'__module__',None) or '')+':'+(getattr(target,'__qualname__',None) or type(target).__name__)

def branch_hints(codes,hit):
    """Only offer unobserved arms of a visited decision to the test author."""
    hints=[]
    for co in sorted(hit,key=lambda c:(c not in codes,c.co_filename,c.co_firstlineno,c.co_name)):
        if co not in hit:continue
        try:
            lines,offset=inspect.getsourcelines(co)
            if len(lines)>1500:continue
            src=textwrap.dedent(''.join(lines))
            tree=ast.parse(src)
        except Exception:continue
        for node in ast.walk(tree):
            if not isinstance(node,ast.If):continue
            line=offset+node.lineno-1
            if line not in hit[co]:continue
            for label,body in [('true',node.body),('false',node.orelse)]:
                if body and offset+body[0].lineno-1 not in hit[co]:
                    hints.append(dict(owner=co.co_name,file=co.co_filename,line=line,branch=label,condition=ast.unparse(node.test)[:112]))
                    if len(hints)>=12:return hints
    return hints

def execute(mod,filename,case,i,marks,codes,hit):
    row=dict(i=i,v='P',args=short(case,1000),calls=0,path=[],checks=[],out=[],throws=[],bind='')
    if callable(mod.target):
        try:sig=inspect.signature(mod.target)
        except Exception:pass
        else:
            try:sig.bind(*case['args'],**case['kwargs'])
            except TypeError as exc:row['bind']=str(exc)[:160]
    elif not isinstance(mod.target,property):
        row['bind']='not callable'
    reached=set()
    visited=set()
    # Include direct delegated operations in this repository, with a bounded
    # number of helpers per trial. Never infer semantic adequacy from this trace.
    modules={co.co_filename for co in codes}
    def watch(fr,event,arg):
        code=fr.f_code
        file=code.co_filename
        if event=='call':
            if code in codes:row['calls']+=1
            if file.startswith('/testbed/') and len(row['path'])<12:
                if code.co_name not in row['path']:row['path'].append(code.co_name)
            if code not in codes and fr.f_back and fr.f_back.f_code in codes and (
                    file in modules or file.startswith('/testbed/')) and (code in hit or len(hit)<28):
                hit.setdefault(code,set())
            if file!=filename and code not in codes and code not in hit:return None
        elif event=='line':
            if file==filename:reached.add(fr.f_lineno)
            if code in codes or code in hit:
                hit.setdefault(code,set()).add(fr.f_lineno)
                visited.add((code.co_name,fr.f_lineno))
        elif code in codes and event=='return' and len(row['out'])<2:
            row['out'].append(short(arg,600))
        elif code in codes and event=='exception' and len(row['throws'])<3:
            if arg[0] not in (StopIteration,GeneratorExit):
                row['throws'].append((arg[0].__name__,short(arg[1],120)))
        return watch
    try:
        sys.settrace(watch)
        mod.check_case(case)
    except BaseException as exc:
        sys.settrace(None)
        row.update(v='R' if isinstance(exc,AssertionError) else 'E',
                   exception=type(exc).__name__,failure=traceback.format_exc()[-940:],
                   raised_from=type(exc.__cause__ or exc.__context__).__name__ if exc.__cause__ or exc.__context__ else '')
    finally:
        sys.settrace(None)
    if hasattr(mod,'_rite_effect'):
        import re
        row['effect']=re.sub(r' at 0x[a-fA-F0-9]+',' at <addr>',short(mod._rite_effect,1400))
    row['after']=short(case,1000)
    for name,lines in zip(('checks','caught','guards'),marks):row[name]=sorted(reached&lines)
    row['path_id']=hashlib.sha256(repr(sorted(visited)).encode()).hexdigest()[:12] if visited else ''
    return row

def direct(path,previous=None):
    from driver import _load_module,_iter_cases,_validate_call_case
    data=dict(rows=[],entry='',error='')
    try:
        mod=_load_module('candidate',path)
        data['entry']=entry(mod.target)
        import contextlib
        with contextlib.suppress(Exception):
            origin=inspect.unwrap(mod.target.fget if isinstance(mod.target,property) else mod.target)
            data['signature']=str(inspect.signature(origin))[:600]
            lines,start=inspect.getsourcelines(origin)
            file=inspect.getsourcefile(origin)
            if file and file.startswith('/testbed/'):
                data['owner']={'file':file,'line':start,'body':''.join(lines)[:8000]}
        old=_load_module('prior',previous) if previous else mod
        if previous and entry(old.target)!=data['entry']:
            return dict(data,error='different entry')
        marks=markers(Path(path).read_text())
        codes=codes_for(mod.target)
        data.update(traceable=bool(codes),marks=sorted(marks[0]),callable=callable(mod.target))
        hit={}
        cases=iter(_iter_cases(old.build_cases))
        try:
            for i,case in enumerate(cases):
                if i>=LIMIT:
                    data['capped']=True
                    break
                _validate_call_case(case)
                data['rows'].append(execute(mod,path,case,i,marks,codes,hit))
        finally:
            if hasattr(cases,'close'):cases.close()
        if not data['rows']:data['error']='No cases yielded'
        if not previous:
            data['untaken']=branch_hints(codes,hit)
    except BaseException:
        data['error']=traceback.format_exc()[-1100:]
    return data

def cross(previous,current):
    return direct(current,previous)

if __name__=='__main__':
    path='/tmp/candidate.py'
    result=direct(path) if len(sys.argv)==1 else cross('/tmp/prior.py',path)
    print('PROBE_RESULT='+json.dumps(result))
