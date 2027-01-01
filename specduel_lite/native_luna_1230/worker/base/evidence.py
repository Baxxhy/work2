"""A probe may expose missing evidence but is never installed in a submitted test."""
import ast, textwrap, re, json
from engine import valid, digest, encode
from agentloop import raw, why
from search import patch
from alternatives import candidates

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
    sample=sorted(base['rows'],key=lambda a:(a['v']=='P',bool(a.get('assert_lines')),a['i']))[:4]
    return [dict(i=r['i'],verdict=r['v'],args=snippet(r['before'],300),facts=snippet(fx(r),400),
                 internal=r.get('internal_exceptions',[]),first_failure=r.get('failure_line'),checks=r.get('assert_lines',[])) for r in sample]

def helper(src,name):
    val=raw(src)
    if not val:return ''
    try:tree=ast.parse(val)
    except SyntaxError:return ''
    if len(tree.body)!=1:return ''
    fn=tree.body[0]
    if not isinstance(fn,ast.FunctionDef) or fn.name!=name or fn.decorator_list:return ''
    if fn.args.defaults or fn.args.kw_defaults or fn.args.vararg or fn.args.kwarg or fn.args.posonlyargs:return ''
    if len(fn.args.args)!=(1 if name=='observe' else 0):return ''
    if any(isinstance(x,(ast.Assert,ast.Global,ast.Nonlocal)) for x in ast.walk(fn)):return ''
    if any(isinstance(x,ast.Name) and x.id in ('check_case','exec','eval','__import__') for x in ast.walk(fn)):return ''
    return val

def expand(arena,src,base,proposal,turn):
    extra=helper(proposal.get('extra',''),'extra_cases')
    if not extra:return src,base,'none'
    trial=src+f'\n_prior_{turn}=build_cases\ndef build_cases():\n    yield from _prior_{turn}()\n'+textwrap.indent(extra,'    ')+'\n    yield from extra_cases()\n'
    r=arena.replay(trial)
    if valid(r) and r['target']['qualname']==base['target']['qualname'] and len(r['rows'])>len(base['rows']) and all(
        match(x,y) and x['v']==y['v'] for x,y in zip(base['rows'],r['rows'])):
        return trial,r,'added'
    return src,base,why(r) or 'Unstable fixture or no new inputs'

def fresh(arena,src,base,observer,edit=None):
    if not observer:return {}
    code=src+'\n'+observer+'\ndef check_case(case):\n    seen_projection = observe(case)\n'
    measured=arena.replay(code,edit)
    if measured.get('error') or (edit and not measured.get('applied')):return {}
    if measured['target']['qualname']!=base['target']['qualname']:return {}
    return {r['i']:r['measurements']['seen_projection'] for old,r in zip(base['rows'],measured['rows'])
            if r['v']=='P' and r['calls'] and match(r,old) and 'seen_projection' in r.get('measurements',{})}

def compare(left,right,projected,alternate,n,turn,edit_id):
    if not right.get('applied') or right.get('error') or left['target']['qualname']!=right['target']['qualname']:return []
    items=[]
    for x,y in zip(left['rows'],right['rows']):
        i=x['i']
        if not match(x,y) or min(x['calls'],y['calls'])<1 or 'E' in (x['v'],y['v']):continue
        a,b=fx(x),fx(y)
        if i in projected and i in alternate:
            a['measurement']=projected[i];b['measurement']=alternate[i]
        delta=diff(a,b)
        # Internal exceptions can explain a public outcome, never prove a divergence by themselves.
        if not delta:continue
        same=x['v']==y['v']
        priority=(6*same+3*('measurement' in delta)+2*(i>=n)+int('R' in (x['v'],y['v'])))
        items.append(dict(id=f'{turn}.{edit_id}.{i}',edit=edit_id,index=i,point=x['before'],
                          A=a,B=b,kind=x['v']+y['v'],novel=i>=n,priority=priority,
                          internal=[r.get('internal_exceptions',[]) for r in (x,y)]))
    return items

def packet(r,flip):
    a,b=(r['B'],r['A']) if flip else (r['A'],r['B'])
    common={k:snippet(v,172) for k,v in a.items() if k in b and v==b[k] and (k.startswith('seen_') or k=='measurement')}
    return dict(id=r['id'],input=r['point'],changes=diff(a,b),shared=common,
                internal=r['internal'][::-1] if flip else r['internal'])

def selected(items):
    # Preserve the best from each proposed implementation and avoid duplicate effects.
    ordered=sorted(items,key=lambda v:-v['priority'])
    chosen=[];covered=set()
    for novel in (True,False):
        for r in ordered:
            if len(chosen)>=4:return chosen
            if r in chosen or (novel and r['edit'] in covered):continue
            chosen.append(r);covered.add(r['edit'])
    return chosen

def search(arena,src,left,proposal,H,used,n,turn):
    info=left['target']; trials=[];edits=[];alts=[];pairs=[]
    probe=helper(proposal.get('observer',''),'observe')
    extra=fresh(arena,src,left,probe)
    direct=[proposal['primary'],proposal['alternative']]
    def try_edits():
        for p in direct:
            if not p['first']:continue
            try:yield patch(info,p),'model'
            except (SyntaxError,KeyError,ValueError) as e:trials.append(dict(error=str(e)[:160]))
        hits={i for row in left['rows'] for i in row['lines']}
        for edit in candidates(info,direct,H,hits):
            if pairs:return
            yield edit,'ast'
    for edit,origin in try_edits():
        if len(edits)>=3:break
        h=digest(encode(edit))
        if h in used:continue
        used.add(h)
        b=arena.replay(src,edit)
        alt=fresh(arena,src,b,probe,edit) if extra and b.get('applied') and b.get('rows') else {}
        rows=compare(left,b,extra,alt,n,turn,len(edits))
        trials.append(dict(origin=origin,edit=len(edits),applied=b.get('applied',False),observed=len(alt),
                           diff=len(rows),errors=why(b),failure=b.get('error','')[-250:]))
        edits.append(edit);alts.append(b);pairs.extend(rows)
    return dict(edits=edits,alternates=alts,trials=trials,pairs=pairs,projected=extra)
