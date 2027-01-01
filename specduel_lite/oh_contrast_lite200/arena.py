"""Independent process per shadow behavior. Verification only, never a submitted certificate."""
import ast,contextlib,json,re,subprocess,sys,importlib.machinery,hashlib
from pathlib import Path
from probe import entry,markers,short
from driver import _load_module,_iter_cases,_validate_call_case
DIR=Path(__file__).resolve().parent
MARK='ARENA_ARM_JSON='
MAX_BASE=48
MAX_EXTRA=10

def install_fix(change):
    # One fresh process. Intercept the existing module before it is imported.
    # No write to source, even when a proposed edit fails compilation.
    file=Path(change['file']).resolve()
    if not str(file).startswith('/testbed/') or file.suffix!='.py':
        raise ValueError('repair outside checkout')
    text=file.read_text()
    old=change['old']
    if not old.strip() or text.count(old)!=1 or old==change['new']:
        raise ValueError('repair needs one unique existing span and a change')
    compiled=compile(text.replace(old,change['new'],1),str(file),'exec')
    cls=importlib.machinery.SourceFileLoader
    original=cls.get_code
    hit=[]
    def get_code(loader,fullname):
        if loader.path==str(file) or (loader.path.endswith(file.name) and Path(loader.path).resolve()==file):
            hit.append(fullname)
            return compiled
        return original(loader,fullname)
    cls.get_code=get_code
    return hit

def val(x,n=780):
    return re.sub(r' at 0x[0-9a-fA-F]+',' at <address>',short(x,n))
def observable_state(a,k):
    # Inspect small plain fields only, without invoking properties or evaluating a lazy result.
    state=[]
    for label,obj in list(enumerate(a[:5]))+list(k.items())[:5]:
        if type(obj) in (dict,list,tuple,int,str,float,bytes,set,bool,type(None)):continue
        try:fields=object.__getattribute__(obj,'__dict__')
        except Exception:continue
        if type(fields)!=dict:continue
        values=[]
        for name,v in fields.items():
            if not isinstance(name,str) or name.startswith('_') or len(values)>=8:continue
            if type(v) in (bool,str,int,float,bytes,type(None)):
                values.append((name,val(v,110)))
            elif type(v) in (list,tuple,set,dict) and len(v)<=16:
                values.append((name,val(v,150)))
        if values:state.append((label,values))
    return val(state,640) if state else ''
def fail(e):
    return type(e).__name__+': '+val(e,265)
def shot(lens,a,k,v,err):
    if lens:
        try:
            obs=lens(a,k,v,err)
            return {'view':val(obs,680)}
        except Exception as e:
            return {'view_error':fail(e)}
    return {}
def exercise(mod,case,i,kind,env,lines,extra):
    expected_file=mod.check_case.__code__.co_filename
    hit=set()
    def hook(fr,event,arg):
        if fr.f_code.co_filename!=expected_file:return None
        if event=='line':hit.add(fr.f_lineno)
        return hook
    source=mod.target
    calls=[]
    def invoke(*args,**kwargs):
        rec={'given':val((args,kwargs),960)}
        initial=observable_state(args,kwargs)
        if initial:rec['before_state']=initial
        calls.append(rec)
        result=None; err=None
        try:
            result=source(*args,**kwargs) if kind in ('live','repair') else env[kind](source,*args,**kwargs)
            rec['return']=val(result)
            return result
        except BaseException as exc:
            err=exc
            rec['raised']=fail(exc)
            raise
        finally:
            after=val((args,kwargs),960)
            if after!=rec['given']:rec['after']=after
            final_state=observable_state(args,kwargs)
            if final_state:rec['after_state']=final_state
            rec.update(shot(env.get('project'),args,kwargs,result,err))
    if kind!='plain':
        import functools
        # A property may be exercised via target.fget.
        if isinstance(source,property):
            orig=source
            source=orig.fget
            mod.target=property(invoke,orig.fset,orig.fdel,orig.__doc__)
        else:
            with contextlib.suppress(Exception):functools.update_wrapper(invoke,source,updated=())
            mod.target=invoke
    row={'i':i,'extra':extra,'input':val(case,960),'v':'P'}
    try:
        sys.settrace(hook)
        mod.check_case(case)
    except BaseException as e:
        sys.settrace(None)
        row.update(v='R' if isinstance(e,AssertionError) else 'E',error=fail(e))
    finally:
        sys.settrace(None)
        if kind!='plain':mod.target=orig if 'orig' in locals() else source
    row['lines']=sorted(hit&lines)
    row['signal']=hashlib.sha256(repr([row['input'],calls]).encode()).hexdigest()[:16]
    row['calls']=calls[:4]
    row['n']=len(calls)
    return row

def each(kind):
    current=DIR/'certificate.py'
    before=DIR/'before.py'
    fixed=install_fix(json.loads((DIR/'change.json').read_text())) if kind=='repair' else None
    mod=_load_module('certificate',str(current))
    maker=mod
    if before.exists() and before.stat().st_size:
        maker=_load_module('cross_source',str(before))
        if entry(maker.target)!=entry(mod.target):raise ValueError('target differs, replay inapplicable')
    lines=set().union(*markers(current.read_text()))
    env=dict(vars(maker))
    # Definitions are loaded into a separate namespace. Only the check's global
    # target is temporarily replaced, only for the duration of one invocation.
    if kind!='plain':exec(compile((DIR/'variants.py').read_text(),'variants.py','exec'),env)
    inputs=dict(vars(maker))
    extras=(DIR/'stimuli.py').read_text()
    if extras.strip():exec(compile(extras,'stimuli.py','exec'),inputs)
    rows=[];counts=[]
    for func,limit,extra in [(maker.build_cases,MAX_BASE,False),(inputs.get('extra_cases'),MAX_EXTRA,True)]:
        start=len(rows)
        if func:
            cases=iter(_iter_cases(func))
            try:
                for j,c in enumerate(cases):
                    if j>=limit:break
                    _validate_call_case(c)
                    rows.append(exercise(mod,c,len(rows),kind,env,lines,extra))
            finally:
                if hasattr(cases,'close'):cases.close()
        counts.append(len(rows)-start)
    if not counts[0]:raise ValueError('empty baseline')
    if extras.strip() and not counts[1]:raise ValueError('empty extra_cases')
    if kind=='repair' and not fixed:raise ValueError('module not imported')
    return dict(rows=rows,count=counts[0],extra=counts[1],outcomes=''.join(x['v'] for x in rows))

def modes(code):
    names={n.name for n in ast.parse(code).body if isinstance(n,ast.FunctionDef)}
    if 'variant' not in names:raise ValueError('define variant(call,*args,**kwargs)')
    return ['plain','live','variant']+(['other'] if 'other' in names else [])
def child(kind):
    p=subprocess.run([sys.executable,'-B',str(DIR/'arena.py'),kind],stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE,timeout=28,text=True,errors='replace')
    data=p.stdout.rpartition(MARK)[-1]
    if p.returncode or not data:raise ValueError(kind+' '+p.stderr[-460:])
    return json.JSONDecoder().raw_decode(data)[0]
def evaluate():
    kinds=modes((DIR/'variants.py').read_text())
    errors={}
    raw={}
    if (DIR/'change.json').is_file() and json.loads((DIR/'change.json').read_text()):kinds.insert(2,'repair')
    for k in kinds:
        try:raw[k]=child(k)
        except Exception as exc:
            if k in ('live','plain'):raise
            errors[k]=str(exc)[:510]
    ref=raw.pop('plain')
    shape=lambda arm:(arm['count'],arm['extra'],[(x['input'],x['extra']) for x in arm['rows']])
    for name in list(raw):
        if name!='live' and shape(raw[name])!=shape(ref):
            errors[name]='unmatched scenario construction'
            del raw[name]
    aligned=shape(raw['live'])==shape(ref)
    stable=aligned and all((r['v'],r['lines'])==(s['v'],s['lines']) for r,s in zip(ref['rows'],raw['live']['rows']))
    good=[];changes=[]
    for i,r in enumerate(raw['live']['rows']):
        if not stable:continue
        # Exceptions or unreachable calls can be diagnostic but cannot be
        # counted as a successful counterexample by themselves.
        if r['calls'] and r['v']!='E' and r['lines']:
            good.append(i)
            for name,arm in raw.items():
                if name=='live':continue
                c=arm['rows'][i]
                if c['calls'] and c['v']!='E' and c['lines'] and (r['calls']!=c['calls'] or r['v']!=c['v']):
                    changes.append([i,name])
    return dict(count=ref['count'],extra=ref['extra'],stable=stable,aligned=aligned,plain=ref['outcomes'],
                actual=good,errors=errors,changes=changes,distinct=bool(changes),arms=raw)
if __name__=='__main__':
    if len(sys.argv)>1:
        print(MARK+json.dumps(each(sys.argv[1]),ensure_ascii=True))
    else:
        try:out=evaluate()
        except Exception as exc:out={'error':str(exc)[-680:],'stable':False,'distinct':False}
        print('ARENA_RESULT='+json.dumps(out,ensure_ascii=True))
