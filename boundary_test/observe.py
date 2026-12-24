"""Diagnostic process inside one offline testbed. Never imported by submitted tests."""
import ast
import contextlib
import inspect
import json
import os
import re
import signal
import sys
import tempfile
import traceback
import types
from pathlib import Path

MAX_CASES = 48
FILE = '<test>'


def short(value, n=400):
    try:
        text = re.sub('0x[0-9a-fA-F]{6,}', '<addr>', repr(value))
        text = re.sub(r" id='[0-9]{7,}'", " id='<id>'", text)
        return text if len(text)<=n else text[:n//2]+'...'+text[-n//2:]
    except Exception:
        return '<unprintable>'


def module(code, name):
    m = types.ModuleType(name)
    sys.modules[name] = m
    exec(compile(code, FILE, 'exec', dont_inherit=True), m.__dict__)
    return m


@contextlib.contextmanager
def fresh(m, index):
    it = iter(m.build_cases())
    try:
        case = None
        for _ in range(index+1):
            case = next(it, None)
            if case is None:
                break
        if case is not None:
            if not (isinstance(case,dict) and set(case)=={'args','kwargs'}
                    and isinstance(case['args'],(list,tuple)) and isinstance(case['kwargs'],dict)
                    and all(isinstance(k,str) for k in case['kwargs'])):
                raise ValueError('case structure')
        yield case
    finally:
        if hasattr(it,'close'):
            it.close()


def immutable(v):
    return type(v) in (str,int,bool,float,bytes,type(None)) or (
        type(v) is tuple and all(map(immutable,v)))


def plain(case):
    return all(map(immutable,case['args'])) and all(map(immutable,case['kwargs'].values()))


def fields(case):
    """Only on a repr collision. Do not invoke getters or serialize native object graphs."""
    out = {}
    for k,v in [*enumerate(case['args']),*case['kwargs'].items()]:
        try:
            attrs = object.__getattribute__(v,'__dict__')
            if type(attrs) is not dict:
                continue
            out[str(k)] = {str(key):short(val,140) for key,val in list(attrs.items())[:20]
                           if isinstance(key,str) and not key.startswith('__') and not callable(val)}
        except Exception:
            continue
    return out


def local_fact(expr, case, y):
    """A model-proposed necessary condition is a hypothesis, never a full oracle."""
    if not expr or len(y)!=1 or not plain(case):
        return None
    try:
        tree = ast.parse(expr,mode='eval')
        if not all(isinstance(n,(ast.Expression,ast.Name,ast.Load,ast.Compare,ast.cmpop,
                ast.Subscript,ast.Constant,ast.Slice,ast.BoolOp,ast.boolop,ast.Tuple,
                ast.UnaryOp,ast.Not,ast.USub,ast.IfExp)) for n in ast.walk(tree)):
            return None
        data = dict(args=tuple(case['args']),kwargs=case['kwargs'],y=y[0])
        answer = eval(compile(tree,'<constraint>','eval'),{'__builtins__':{}},data)
        return answer if type(answer) is bool else None
    except Exception:
        return None


def real(m, case, code, y):
    """Observe without changing binding or suppressing failures. Capture before/after separately."""
    hits, calls, stack = [], [], {}
    t = m.target
    obj = t.__init__ if isinstance(t,type) else t
    target_code = getattr(obj,'__code__',None)
    name = str(getattr(t,'__module__',''))+'.'+getattr(t,'__qualname__',type(t).__name__)
    sites = {n.lineno for n in ast.walk(ast.parse(code)) if isinstance(n,ast.Assert)}
    lines = code.splitlines()
    args = case['args']
    row = dict(x=short(case), target=name, calls=calls, state='pass',
               positions={str(i):short(v,220) for i,v in enumerate(args[:6])},
               kwargs=short(case['kwargs'],300))
    checks = []
    def watch(frame,event,arg):
        if event=='call' and frame.f_code.co_name.startswith('assert') and frame.f_back and frame.f_back.f_code.co_filename==FILE:
            checks.append([frame.f_back.f_lineno,frame.f_code.co_name])
        if frame.f_code is target_code:
            if event=='call':
                block = {}
                calls.append(block)
                stack[id(frame)] = block
            elif event=='exception' and id(frame) in stack:
                stack[id(frame)]['exc'] = short(arg[1],130)
            elif event=='return' and id(frame) in stack:
                block = stack.pop(id(frame))
                block['y'] = short(arg)
                if isinstance(t,type):
                    receiver = frame.f_locals.get('self')
                    if receiver is not None and hasattr(receiver,'__dict__'):
                        block['post'] = short(vars(receiver),360)
                if immutable(arg) and 'exc' not in block:
                    y.append(arg)
            return watch
        if frame.f_code.co_filename==FILE:
            if event=='line' and frame.f_lineno in sites:
                hits.append(frame.f_lineno)
            return watch
        return None
    prev = sys.gettrace()
    try:
        sys.settrace(watch)
        m.check_case(case)
    except BaseException as e:
        sys.settrace(prev)
        tb = traceback.extract_tb(e.__traceback__)[-1]
        test_assert = tb.filename==FILE or (checks and tb.name==checks[-1][1])
        row.update(error=short(e,240), at=tb.filename+':'+str(tb.lineno),
                   line=lines[tb.lineno-1].strip()[:280] if tb.filename==FILE else tb.line,
                   state='fail' if isinstance(e,AssertionError) and test_assert else 'error')
        frames = list(traceback.walk_tb(e.__traceback__))
        for frame,_ in reversed(frames):
            if frame.f_code.co_filename==FILE:
                row['locals'] = short(frame.f_locals,500)
                break
    finally:
        sys.settrace(prev)
    row['checks'] = checks[:30]
    row['hit'] = sorted(set(hits+[line for line,_ in checks]))
    row['unreached'] = sorted(sites-set(hits))
    if short(case)!=row['x']:
        row['after'] = short(case)
    if row['state']=='pass' and not row['hit']:
        row['state']='no_assert'
    if len(calls)>3:
        row['calls'] = calls[:2]+[{'omitted':len(calls)-3}]+calls[-1:]
    return row


def one(code, source, index, probe=None, anchor=None, condition=None, detail=False):
    m = module(code,'bt_certificate')
    base = module(source,'bt_factory') if source and source!=code else m
    if probe:
        # A separate stimulus factory only. The check lives in an independent namespace.
        if base is m:
            base = module(code,'bt_factory')
        tree = ast.parse(probe)
        if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef) or tree.body[0].name!='build_cases':
            raise ValueError('expected one factory')
        exec(compile(tree,'<probe>','exec'),base.__dict__)
    with fresh(base,index) as case:
        if case is None:
            return dict(state='end')
        if anchor is None:
            setup = fields(case) if detail else None
            y = []
            result = real(m,case,code,y)
            if setup:
                result['setup'] = setup
            if condition and len(result['calls'])==1 and 'after' not in result:
                result['fact'] = local_fact(condition, case, y)
            return result
        # Conservative off-line domain. No exception objects, mutable outputs, receiver
        # state, side effects inferred from inputs, or chained invocations.
        if not plain(case) or not inspect.isfunction(m.target):
            return dict(state='unsupported')
        origin = module(source or code, 'bt_origin')
        y = []
        with fresh(origin,anchor) as old:
            if old is None or not plain(old):
                return dict(state='unsupported')
            before = short(old)
            a = real(origin,old,source or code,y)
            if (len(a['calls'])!=1 or len(y)!=1 or 'after' in a or a['state']=='error'
                or origin.target is not m.target or before==short(case)):
                return dict(state='unsupported')
        original = m.target
        count = []
        def cached(*args, **kwargs):
            if args!=tuple(case['args']) or kwargs!=case['kwargs']:
                raise ValueError('transformed call')
            count.append(1)
            return y[0]
        m.target = cached
        try:
            r = real(m,case,code,[])
        finally:
            m.target = original
        if len(count)!=1 or 'after' in r or r['state']=='error':
            return dict(state='unsupported')
        r.update(target=a['target'], calls=a['calls'], donor=before, offline=True)
        r['fact'] = local_fact(condition,case,y)
        return r


def child(**kwargs):
    # One case per process. No continuation from a failing or corrupted Python state.
    with tempfile.TemporaryFile() as f:
        pid = os.fork()
        if not pid:
            try:
                signal.alarm(18)
                try:
                    data = one(**kwargs)
                except BaseException as e:
                    data = dict(state='unavailable',error=short(e),trace=traceback.format_exc()[-450:])
                f.write(json.dumps(data).encode())
                f.flush()
            finally:
                os._exit(0)
        _, status = os.waitpid(pid,0)
        f.seek(0)
        return json.loads(f.read() or b'{}') or dict(state='unavailable',status=status)


def run(code, source='', probes=(), previous=False, only_probes=False, detail=False):
    results = {}
    factories = [] if only_probes else [('n', code)]
    if previous:
        factories.append(('old',source))
    # Warm imports only. Certificate definitions and test inputs are created in children.
    for text in set([code,source]):
        try:
            for item in ast.parse(text).body:
                if isinstance(item,(ast.Import,ast.ImportFrom)):
                    exec(compile(ast.Module(body=[item],type_ignores=[]),'<warm>','exec'),{})
        except BaseException:
            pass
    for prefix, factory in factories:
        for i in range(MAX_CASES+1):
            data = child(code=code,source=factory,index=i,detail=detail)
            if data['state']=='end':
                break
            if i==MAX_CASES:
                data = dict(state='truncated')
            results[prefix+str(i)] = data
            if data['state']=='unavailable':
                break
    for k,p in enumerate(probes):
        opts = dict(code=code,source=source or code,index=0,probe=p['factory'],condition=p.get('necessary'),detail=detail)
        row = child(**opts)
        results['p'+str(k)] = row
        if row['state'] in ('pass','fail','no_assert') and isinstance(p.get('anchor'),int):
            off = child(**opts,anchor=p['anchor'])
            if off.get('offline') and row['calls']==off['calls']:
                for j in range(3):
                    alt = child(**opts,anchor=j)
                    if alt.get('offline') and row['calls']!=alt['calls']:
                        off=alt
                        break
            if off.get('offline') and (row['x']!=off['x'] or len(row['calls'])!=1
                                      or row['calls']==off['calls'] or 'after' in row):
                off = dict(state='unsupported')
            results['r'+str(k)] = off
    return results


if __name__=='__main__':
    sys.path.insert(0,'/testbed')
    Path(sys.argv[2]).write_text(json.dumps(run(**json.loads(Path(sys.argv[1]).read_text()))))
