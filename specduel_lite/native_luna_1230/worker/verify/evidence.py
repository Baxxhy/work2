"""A probe may expose missing evidence but is never installed in a submitted test."""
import ast, textwrap, re, json
from engine import valid, digest, encode
from agentloop import raw, why
from search import patch

def match(x,y):
    if x['i']!=y['i']:return False
    if x.get('key') and y.get('key'):return x['key']==y['key']
    return bool(x.get('before')) and x['before']==y.get('before')

def satisfies(row,want):
    return row['calls']>0 and row['v']==want and (want=='P' or row.get('test_rejection',False))

def fx(row):
    fields={k:row[k] for k in ('out','after','observed') if row.get(k)}
    measures={k:v for k,v in row.get('measurements',{}).items() if not k.startswith(('seen_setup','seen_expected'))}
    if measures:fields.update(measures)
    return fields

def snippet(st,width=235):
    s=str(st)
    return s if len(s)<=width else s[:width//2]+' … '+s[-width//2:]

def diff(a,b):
    """Store changed fields before clipping, retain the first different region."""
    out={}
    for k in sorted(set(a)|set(b)):
        if a.get(k)==b.get(k):continue
        x,y=(encode(z.get(k)) for z in [a,b])
        i=next((i for i,(u,v) in enumerate(zip(x,y)) if u!=v),min(len(x),len(y)))
        lo=max(0,i-90);hi=i+146
        out[k]=dict(offset=lo,A=x[lo:hi],B=y[lo:hi])
    return out

def explain_rows(base):
    ordered=sorted(base['rows'],key=lambda a:(a['v']=='P',bool(a.get('assert_lines')),a['i']))
    sample=[];seen=set()
    for a in ordered:
        key=(a['v'],tuple(a['lines']),tuple(a.get('assert_lines',[])))
        if key in seen:continue
        seen.add(key);sample.append(a)
        if len(sample)>=3:break
    return [dict(i=r['i'],verdict=r['v'],args=snippet(r['before'],165),facts=snippet(fx(r),180),
                 internal=r.get('internal_exceptions',[]),first_failure=r.get('failure_line'),checks=r.get('assert_lines',[])) for r in sample]

def body(text,kind):
    """Turn model-proposed body statements into fixed-signature functions."""
    s=textwrap.dedent(re.sub(r'^`{3}(?:python|py)?\s*|\x60{3}$','',text.strip('\n')).rstrip())
    if not s:return ''
    try:tree=ast.parse(s)
    except SyntaxError:
        # Some model replies strip the common indent only from their first line.
        head,_,tail=s.partition('\n')
        if head.rstrip().endswith(':') or not tail:return ''
        try:tree=ast.parse(head+'\n'+textwrap.dedent(tail))
        except SyntaxError:return ''
    if len(tree.body)==1 and isinstance(tree.body[0],ast.FunctionDef):
        fn=tree.body[0]
        if fn.decorator_list:return ''
        tree.body=fn.body
    if kind!='stimulus' and len(tree.body)==1 and isinstance(tree.body[0],ast.Expr):
        tree.body=[ast.Return(tree.body[0].value)]
    nodes=list(ast.walk(tree))
    if not any(isinstance(n, (ast.Yield,ast.YieldFrom) if kind=='stimulus' else ast.Return) for n in nodes):return ''
    if any(isinstance(n,(ast.Assert,ast.Global,ast.Nonlocal)) for n in nodes):return ''
    if any(isinstance(n,ast.Name) and n.id in ('target','check_case','eval','exec','__import__','open') for n in nodes):return ''
    if any(isinstance(n,(ast.Import,ast.ImportFrom)) and any(
        lib.split('.')[0] in {'subprocess','socket','requests','http','inspect','dis','urllib','importlib','ctypes'}
        for lib in ([n.module or ''] if isinstance(n,ast.ImportFrom) else [a.name for a in n.names])) for n in nodes):return ''
    source=ast.unparse(ast.fix_missing_locations(tree))
    try:compile('def _body():\n'+textwrap.indent(source,'    '),'body','exec')
    except (SyntaxError, ValueError):return ''
    return source

def expand(arena,src,base,proposal,turn):
    snippet_src=body(proposal['stimuli_body'],'stimulus')
    if not snippet_src:return src,base,'invalid generator' if proposal['stimuli_body'].strip() else 'none'
    trial=src+f'\n_prior_{turn}=build_cases\ndef build_cases():\n    yield from _prior_{turn}()\n    def additions():\n'+textwrap.indent(snippet_src,'        ')+'''
    for _n, _case in enumerate(additions()):
        if _n >= 6:
            break
        yield _case
'''
    r=arena.replay(trial)
    n=len(base['rows'])
    if r.get('error') or r.get('target',{}).get('qualname')!=base['target']['qualname'] or len(r['rows'])<=n:
        return src,base,str(why(r) or 'empty extension')[-280:]
    if not all(match(x,y) and x['v']==y['v'] for x,y in zip(base['rows'],r['rows'])):
        return src,base,'existing input or verdict changed'
    return trial,r,'generated'

def restrict(src,chosen):
    """Retain the concrete witness inputs only. The prior case factory stays intact."""
    if not chosen:return src
    head,tail=src.rsplit('        yield _case',1)
    return head+'        if _n in '+repr(tuple(sorted(chosen)))+':\n            yield _case'+tail

def measuring(src,prop):
    pre=body(prop['premise_body'],'premise') or 'return None, {}'
    effect=body(prop['effect_body'],'effect') or 'return result'
    return src+'''
def _sd_premise(case,args,kwargs):
'''+textwrap.indent(pre,'    ')+'''
def _sd_observe(case,args,kwargs,result):
'''+textwrap.indent(effect,'    ')+'''
def _sd_pre_fields(pre):
    # Bound each field independently before the model ever sees it.
    if not isinstance(pre,dict):
        return {'state':repr(pre)[:220]}
    def brief(v):
        t=repr(v)
        return t if len(t)<=190 else t[:92]+' ... '+t[-92:]
    return {str(k)[:52]:brief(v) for k,v in list(pre.items())[:12]}
def _sd_capture(case):
    args,kwargs=case['args'],case['kwargs']
    issues=[]
    try:
        flag, pre = _sd_premise(case,args,kwargs)
        flag = None if flag is None else bool(flag)
        pre = _sd_pre_fields(pre)
    except Exception as exc:
        flag,pre = None, None
        issues.append('setup '+type(exc).__name__+' '+str(exc)[:100])
    try:
        result = target(*case['args'],**case['kwargs'])
    except Exception as exc:
        effect={'raises':type(exc).__name__, 'detail':str(exc)[:144]}
    else:
        try:
            effect=_sd_observe(case,args,kwargs,result)
        except Exception as exc:
            effect=None
            issues.append('measurement '+type(exc).__name__+' '+str(exc)[:100])
    return flag, pre, effect, issues
check_case=_sd_capture
'''

def sample(arena,instrumented,run,edit=None):
    m=arena.replay(instrumented,edit)
    samples={};problems=[]
    if m.get('error'):return {},[m['error'][-150:]]
    if edit and not m.get('applied'):return {},['failed to replay alternative']
    for a,b in zip(run.get('rows',[]),m['rows']):
        if not match(a,b) or not b.get('calls') or 'sample' not in b:continue
        t=b['sample']
        samples[a['i']]=t
        problems.extend(t['issues'])
    return samples,sorted(set(problems))[:2]

def packet(r,flip):
    a,b=(r['B'],r['A']) if flip else (r['A'],r['B'])
    calls=[r.get('calls_A',[]),r.get('calls_B',[])]
    return dict(id=r['id'],observed_input_calls_within_target=dict(zip(('A','B'),calls[::-1] if flip else calls)),stimulus=snippet(r['point'],280),before=r['setup'],
                difference=diff(a,b),effect={k:snippet(v,260) for k,v in a.items() if k=='measurement' and b.get(k)==v})

def compare(left,right,projected,alternate,n,turn,edit_id):
    if not right.get('applied') or right.get('error') or left['target']['qualname']!=right['target']['qualname']:return []
    items=[]
    for x,y in zip(left['rows'],right['rows']):
        i=x['i']
        if not match(x,y) or min(x['calls'],y['calls'])<1 or 'E' in (x['v'],y['v']):continue
        a,b=fx(x),fx(y)
        setup=''
        u,v=projected.get(i),alternate.get(i)
        if u and v:
            if u['pre']!=v['pre'] or u['active']!=v['active'] or u['active'] is False:continue
            setup=u['pre']
            if not u['issues'] and not v['issues']:
                a['measurement'],b['measurement']=u['effect'],v['effect']
        elif u and u['active'] is False:continue
        delta=diff(a,b)
        if not delta:continue
        same=x['v']==y['v']
        active=bool(u and v and u['active'])
        priority=8*int(active)+6*same+4*('measurement' in delta)+2*(i>=n)+int('R' in (x['v'],y['v']))
        items.append(dict(id=f'{turn}.{edit_id}.{i}',edit=edit_id,index=i,point=x['before'],setup=setup,
                          A=a,B=b,kind=x['v']+y['v'],novel=i>=n,priority=priority,active=active))
    return items

def selected(items):
    ordered=sorted(items,key=lambda v:-v['priority'])
    chosen=[];covered=set();seen=set()
    for novel in (True,False):
        for r in ordered:
            if len(chosen)>=3:return chosen
            k=(r['kind'],encode(diff(r['A'],r['B'])),r['setup'])
            if k in seen or (novel and r['edit'] in covered):continue
            chosen.append(r);covered.add(r['edit']);seen.add(k)
    return chosen

def search(arena,src,left,prop,used,n,turn,retry):
    info=left['target'];trials=[];edits=[];alts=[];pairs=[]
    task=measuring(src,prop)
    extra,problems=sample(arena,task,left)
    direct=[prop['primary'],prop['alternative']]
    def try_edits():
        for p in direct:
            if not p['first']:continue
            try:
                if re.search(r'^\s*(?:async )?def\s+',p['replacement'],re.M):raise ValueError('nested function in edit')
                yield patch(info,p),'model'
            except (SyntaxError,KeyError,ValueError) as e:trials.append(dict(error=str(e)[:110]))
        if retry and not pairs:
            for edit in retry:yield edit,'replay'
    # Equal sets of changed source, generated stimuli and observation are a duplicate.
    for edit,origin in try_edits():
        if len(edits)>=3:break
        h=digest(encode([task,edit]))
        if h in used:continue
        used.add(h)
        b=arena.replay(src,edit)
        alt,errors=sample(arena,task,b,edit) if extra and b.get('applied') and b.get('rows') else ({},[])
        rows=compare(left,b,extra,alt,n,turn,len(edits))
        trials.append(dict(origin=origin,edit=len(edits),applied=b.get('applied',False),observed=len(alt),
                       diff=len(rows),errors=errors,failure=b.get('error','')[-210:]))
        edits.append(edit);alts.append(b);pairs.extend(rows)
    return dict(edits=edits,alternates=alts,trials=trials,pairs=pairs,projected=extra,probe_errors=problems)

def diagnosis(base,seen,search_result,offered):
    rows=seen['rows']; n=len(base['rows'])
    samples=search_result['projected']
    active=[i for i,r in samples.items() if r['active'] is True]
    new=[r for r in rows[n:] if r['i'] in active]
    paths={tuple(r['lines']) for r in base['rows']}
    novel=[r['i'] for r in rows[n:] if tuple(r['lines']) not in paths]
    oldkeys={r['key'] for r in base['rows'] if r.get('key')}
    viable=[r['i'] for r in rows[n:] if r['v']!='E' and r['calls']>0 and r['i'] in active and
            (not r.get('key') or r['key'] not in oldkeys)]
    # Near misses include setup facts only: no output from either implementation is singled out.
    near=[]
    for i in sorted(samples,key=lambda i:(i not in viable,i<n,i)):
        if any(r['index']==i for r in offered):continue
        p=samples[i]['pre']
        if p and p not in near:near.append(p)
        if len(near)>=2:break
    return dict(active=active,new_active=[r['i'] for r in new],viable=viable,novel_paths=novel,near=near,
        broken=[str(r.get('trace',''))[-145:] for r in rows[n:] if r['v']=='E'][:1],
        unhit=[i-base['target']['start_line']+1 for i in seen.get('coverage',{}).get('not_observed_lines',[])][:10])
