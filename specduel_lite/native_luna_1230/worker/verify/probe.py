import inspect
import json
import os
import traceback
from driver import _load_module, _iter_cases, _validate_call_case

MAX_LEN = 320


def _safe(obj, depth=0):
    if depth > 3:
        return repr(obj)[:MAX_LEN]
    if obj is None or isinstance(obj, (bool, int, float)):
        return obj
    if isinstance(obj, str):
        return obj[:MAX_LEN]
    if isinstance(obj, dict):
        return {str(k)[:80]: _safe(v, depth + 1) for k, v in list(obj.items())[:20]}
    if isinstance(obj, (list, tuple, set)):
        return [_safe(v, depth + 1) for v in list(obj)[:20]]
    try:
        r = repr(obj)
    except BaseException as exc:
        r = f"<unreprable {type(obj).__name__}: {exc}>"
    return f"{type(obj).__module__}.{type(obj).__qualname__}:{r[:MAX_LEN]}"


def _extract_target_source(fn):
    info = {"qualname": "", "file": "", "start_line": 0, "source": "", "context": ""}
    try:
        unwrapped = inspect.unwrap(fn)
    except BaseException:
        unwrapped = fn
    info["qualname"] = f"{getattr(unwrapped, '__module__', '')}:{getattr(unwrapped, '__qualname__', getattr(unwrapped, '__name__', ''))}"
    try:
        src_file = inspect.getsourcefile(unwrapped) or inspect.getfile(unwrapped)
        if src_file:
            src_file = os.path.realpath(src_file)
            if src_file.startswith("/testbed/"):
                rel = src_file[len("/testbed/"):]
                info["file"] = rel
                lines, start = inspect.getsourcelines(unwrapped)
                info["start_line"] = int(start)
                info["source"] = "".join(lines)[:12000]
                # Also grab surrounding lines for unique patch context
                with open(src_file, "r", encoding="utf-8", errors="replace") as fh:
                    all_lines = fh.readlines()
                lo = max(0, start - 21)
                hi = min(len(all_lines), start - 1 + len(lines) + 25)
                info["context"] = "".join(all_lines[lo:hi])[:16000]
    except BaseException:
        pass
    return info


import sys,re,importlib.machinery
def view(x):
    try: return re.sub(r'0x[0-9a-f]{8,}', '<addr>',repr(_safe(x))[:500])
    except BaseException: return '<opaque>'

result=dict(rows=[],applied=False,error='')
import contextlib,io,hashlib,math

def fingerprint(value):
    # A clipped repr, object address or truncated array is never an identity.
    import ast, types, textwrap
    seen={}
    def source(x):
        return ast.dump(ast.parse(textwrap.dedent(inspect.getsource(x))))
    def canon(x):
        if type(x) in (int,bool,str,bytes,float,complex,type(None)):
            if type(x)==float and not math.isfinite(x):raise ValueError
            return (type(x).__name__,repr(x))
        if len(seen)>2048: raise ValueError
        if id(x) in seen:return ('alias',seen[id(x)][0])
        seen[id(x)]=(len(seen),x)
        cls=type(x)
        tag=(cls.__module__,cls.__qualname__)
        if cls in (tuple,list):
            return (tag,[canon(v) for v in x])
        if cls==dict:
            return (tag,[(canon(k),canon(v)) for k,v in x.items()])
        if cls in (set,frozenset):
            if not all(type(v) in (str,bytes,int,bool) for v in x):raise ValueError
            return (tag,sorted(repr(v) for v in x))
        if cls in (staticmethod,classmethod):return (tag,canon(x.__func__))
        if cls==types.MethodType:return (tag,canon(x.__func__),canon(x.__self__))
        if cls==types.FunctionType:
            return (tag,x.__module__,x.__qualname__,source(x),canon(x.__defaults__),
                    canon(x.__kwdefaults__),canon(x.__annotations__),
                    [canon(c.cell_contents) for c in x.__closure__ or ()])
        if isinstance(x,type):
            return ('class',x.__module__,x.__qualname__,source(x) if x.__module__.startswith('nt_') else '')
        if cls.__module__ in ('pathlib','datetime','decimal','fractions','uuid'):
            return (tag,repr(x))
        if cls.__module__=='numpy' and hasattr(x,'dtype') and hasattr(x,'tobytes') and not x.dtype.hasobject and not x.dtype.fields:
            return (tag,x.shape,x.strides,x.dtype.str,hashlib.sha256(x.tobytes()).hexdigest())
        if cls.__module__=='builtins' or cls.__module__ in ('_io','_thread','socket','types'):
            raise ValueError
        state=object.__getattribute__(x,'__dict__') if hasattr(cls,'__dict__') and cls.__dictoffset__ else None
        slots=[]
        for base in cls.__mro__:
            if base is object:continue
            if base.__module__=='builtins':raise ValueError
            for name,desc in vars(base).items():
                if isinstance(desc,types.MemberDescriptorType):
                    try:value=desc.__get__(x,cls)
                    except AttributeError:continue
                    slots.append((name,canon(value)))
        if state is None and not slots:raise ValueError
        return (tag,source(cls) if cls.__module__.startswith('nt_') else '',canon(state),slots)
    try:return hashlib.sha256(repr(canon(value)).encode()).hexdigest()
    except Exception:return ''

try:
    check,inputs=sys.argv[1:3]
    patch=json.load(open('/tmp/nt_patch.json'))
    if patch:
        loader=importlib.machinery.SourceFileLoader
        original=loader.get_code
        def load(self,name):
            if os.path.realpath(self.path)==patch['path']:
                with open(self.path,encoding='utf8') as f: body=f.read()
                start=patch['start']-1
                lines=body.splitlines(True)
                tail=''.join(lines[start:])
                if not tail.startswith(patch['source']): raise ValueError('anchor mismatch')
                offset=patch.get('offset',tail.index(patch['old']))
                if not tail.startswith(patch['old'],offset):raise ValueError('edit drift')
                txt=''.join(lines[:start])+tail[:offset]+patch['new']+tail[offset+len(patch['old']):]
                compiled=compile(txt,self.path,'exec')
                result['applied']=True
                return compiled
            return original(self,name)
        loader.get_code=load
    def get(k):return _load_module('nt_'+k,'/tmp/nt_'+k+'.py')
    mod=get(check)
    if len(sys.argv)>3 and sys.argv[3]=='scene':
        module=get('1')
        module.target=mod.target
        module.check_case=module.observe
        mod=module
    orig=mod.target
    result['target']=_extract_target_source(orig)
    build=mod.build_cases if check==inputs else get(inputs).build_cases
    import dis
    try: fn_code=inspect.unwrap(orig).__code__
    except (AttributeError,ValueError): fn_code=None
    checks={}
    import ast
    try:
        for node in ast.walk(ast.parse(inspect.getsource(mod))):
            if isinstance(node,ast.Assert):
                checks[node.lineno]=[node.lineno]
    except Exception:pass
    hits=set()
    edges=set()
    prev={}
    def trace(frame,event,arg):
        if frame.f_code is getattr(mod.check_case,'__code__',None):
            if event=='line':
                for col in checks.get(frame.f_lineno,()):
                    row.setdefault('assert_lines',[]).append(col)
            if event=='return':
                seen={k:view(v)[:240] for k,v in list(frame.f_locals.items()) if k.startswith('seen_')}
                if seen:row['measurements']=dict(list(seen.items())[:8])
            return trace
        if fn_code is None:return None
        if frame.f_code is not fn_code:
            # Calls made by the target on input objects. Do not count independent probe or test calls.
            parent=frame.f_back
            if parent is None or parent.f_code is not fn_code or len(row.get('input_calls',[]))>=16:return None
            if frame.f_code.co_argcount<1:return None
            names=frame.f_code.co_varnames[:frame.f_code.co_argcount]
            at=argument_ids.get(id(frame.f_locals.get(names[0])))
            if at is None:return None
            if event=='return' and dis.opname[frame.f_code.co_code[frame.f_lasti]].startswith('RETURN'):
                record=dict(receiver=at,method=frame.f_code.co_name,returned=view(arg)[:95])
                row.setdefault('input_calls',[]).append(record)
            return trace
        if event=='call':
            row['calls']+=1
        elif event=='line':
            edges.add((prev.get(id(frame),0),frame.f_lineno))
            prev[id(frame)]=frame.f_lineno
            hits.add(frame.f_lineno)
            case_hits.add(frame.f_lineno)
        elif event=='exception':
            pending[id(frame)]=arg[0].__name__
            if len(exceptions)<6:exceptions.append(arg[0].__name__)
        elif event=='return' and len(outputs)<6:
            prev.pop(id(frame),None)
            opcode=dis.opname[frame.f_code.co_code[frame.f_lasti]]
            # CPython issues a return event carrying None when unwinding.
            failed=arg is None and not opcode.startswith(('RETURN','YIELD')) and id(frame) in pending
            if failed:
                outputs.append({'raises':pending[id(frame)]})
            else:
                record={'returns':view(arg)}
                if refs and not isinstance(arg,(type(None),bool,int,float,str,bytes,tuple)):
                    record['same_object_as_first']=arg is refs[0]
                refs.append(arg)
                outputs.append(record)
            pending.pop(id(frame),None)
        return trace
    for i,case in enumerate(_iter_cases(build)):
        if i>=256:raise ValueError('probe case cap')
        _validate_call_case(case)
        row=dict(i=i,calls=0,v='P',before=view(case),key=fingerprint((result['target']['qualname'],case)))
        argument_ids={id(v):'arg'+str(k) for k,v in enumerate(case['args']) if v is not None}
        argument_ids.update({id(v):k for k,v in case['kwargs'].items() if v is not None})
        outputs=[]
        refs=[]
        pending={}
        case_hits=set()
        exceptions=[]
        stream=io.StringIO()
        try:
            with contextlib.redirect_stdout(stream):
                sys.settrace(trace)
                try:value=mod.check_case(case)
                finally:
                    sys.settrace(None)
                if mod.check_case.__name__=='_sd_capture':
                    active, pre, effect, issues=value
                    row['sample']=dict(active=active, pre=re.sub(r"0x[0-9a-f]{8,}","<addr>",repr(pre))[:2600], effect=view(effect), issues=issues)
                if mod.check_case.__name__=='observe':
                    row['facts']=view(value)
        except BaseException as e:
            row['v']='R' if isinstance(e,AssertionError) else 'E'
            if row['v']=='R':
                leaf=traceback.extract_tb(e.__traceback__)[-1]
                row['test_rejection']=os.path.realpath(leaf.filename)==os.path.realpath(mod.__file__)
                row['failure_line']=leaf.lineno if row['test_rejection'] else None
            row['trace']=traceback.format_exc()[-650:]
        if stream.tell():row['observed']=stream.getvalue()[-700:]
        row['assert_lines']=sorted(set(row.get('assert_lines',[])))[:40]
        row['after']=view(case)
        row['out']=outputs
        row['lines']=sorted(case_hits)
        if exceptions:row['internal_exceptions']=exceptions
        if row.get('after')==row.get('before'):row.pop('after',None)
        result['rows'].append(row)
    if fn_code:
        lines={i for _,i in dis.findlinestarts(fn_code) if i and i>fn_code.co_firstlineno}
        result['coverage']=dict(observed_edges=sorted(edges)[:200],target_executed_lines=sorted(hits)[:150],
            not_observed_lines=sorted(lines-hits)[:100],source_first_line=result['target']['start_line'])
except BaseException:result['error']=traceback.format_exc()[-700:]
print('\nNT_RESULT='+json.dumps(result,ensure_ascii=True))
