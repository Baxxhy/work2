"""Offline unit test of two archived checkers against manually specified output pairs."""
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from itertools import product,permutations,combinations
import json
import pandas as pd
import original147,original235

def observe(module,case,output):
    calls=[]
    def target(*args,**kwargs):
        calls.append(1)
        return output
    module.target=target
    try:
        module.check_case(case)
        accepted=True
    except AssertionError:
        accepted=False
    finally:
        del module.target
    assert calls==[1]
    return accepted

def merge(n,m):
    left=list(range(n))
    right=list(range(m))
    case=dict(args=(pd.DataFrame({'L':left}),pd.DataFrame({'R':right})),kwargs={})
    # Distinct left keys and disjoint columns only.
    pairs=list(product(left,right))
    def frame(rows):return pd.DataFrame(rows,columns=['L','R'])
    obs=[('legal',True,frame(list(product(left,p)))) for p in permutations(right)]
    if n>1:obs.append(('order',False,frame(list(product(left[::-1],right)))))
    if m>1:obs.append(('pair',False,frame([pairs[1]]+pairs[1:])))
    def bag(o):return Counter(o.itertuples(index=False,name=None))==Counter(pairs)
    return case,obs,{'original':lambda o:observe(original147,case,o),
       'count':lambda o:len(o)==n*m,'product':bag,
       'product+order':lambda o:bag(o) and list(o.L)==[i for i in left for _ in right]}

def directory(a,b):
    p=SimpleNamespace(location=Path('/')/a/b,root=None,_raw_config=None,_project_file_path=None)
    case=dict(args=(p,),kwargs={})
    wrap=lambda x:{'project':{'name':x}}
    obs=[('legal',True,wrap(b)),('extra',False,dict(wrap(b),extra=True))]
    if a!=b:obs.append(('name',False,wrap(a)))
    return case,obs,{'original':lambda o:observe(original235,case,o),
          'dict':lambda o:isinstance(o,dict),'basename':lambda o:o==wrap(p.location.name)}

def run(factory,grid):
    table=[]
    for params in grid:
        _,obs,checks=factory(*params)
        for tag,label,o in obs:
            table.append(dict(x=params,kind=tag,expected=label,votes={k:bool(v(o)) for k,v in checks.items()}))
    # A probe separates two hypotheses when they disagree on its outcome.
    active=set(table[0]['votes'])
    trace=[]
    while len(active)>1:
        def score(row):
            return sum(row['votes'][a]!=row['votes'][b] for a,b in combinations(active,2))
        best=max(table,key=score)
        if not score(best):break
        active={a for a in active if best['votes'][a]==best['expected']}
        trace.append(dict(probe=best,remaining=sorted(active)))
    return dict(trace=trace,remaining=sorted(active),errors={k:{'reject_legal':sum(r['expected'] and not r['votes'][k] for r in table),'accept_violation':sum(not r['expected'] and r['votes'][k] for r in table)} for k in table[0]['votes']},probes=table)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    out={'147':run(merge,product([1,2],[1,2])),'235':run(directory,[('same','same'),('outer','inner')])}
    for k,r in out.items():
        print(k,r['errors'],[(a['probe']['x'],a['probe']['kind'],a['remaining']) for a in r['trace']])
        assert len(r['remaining'])==1 and not any(r['errors'][r['remaining'][0]].values())
    Path(__file__).with_name('contrast.json').write_text(json.dumps(out,indent=2))
    # Independent enumeration of a larger finite domain, using a block-wise reference.
    _,_,checks=merge(3,2)
    stats={k:[0,0] for k in checks}
    count=0
    for rows in permutations(product(range(3),range(2))):
        valid=all({rows[2*i],rows[2*i+1]}=={(i,0),(i,1)} for i in range(3))
        count+=valid
        o=pd.DataFrame(rows,columns=['L','R'])
        for k,v in checks.items():
            if bool(v(o))!=valid:stats[k][int(not valid)]+=1
    assert count==8 and stats[out['147']['remaining'][0]]==[0,0]
    print('3x2',count,stats)
    Path(__file__).with_name('enumeration.json').write_text(json.dumps(dict(legal=count,total=720,errors_false_reject_then_false_accept=stats),indent=2))
