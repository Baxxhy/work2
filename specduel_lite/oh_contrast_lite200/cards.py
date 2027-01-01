"""Retrieve entry candidates from a single checkout. No imports or task labels."""
from pathlib import Path
import json
import os
import re
from retrieve import retrieve, _words, _short
from rank_bm25 import BM25Okapi
from extract import expand


def _test_snippets(root, cards, limit=3):
    """Find up to 3 compact real test snippets from the repo calling top candidate symbols."""
    names=[]
    for c in cards[:6]:
        sym=c['id'].split(':')[-1].split('.')[-1]
        if len(sym)>=4 and not sym.startswith('__') and sym not in names:
            names.append(sym)
    if not names:return []
    pat=re.compile(r'\b(?:'+'|'.join(re.escape(n) for n in names)+r')\s*\(')
    out=[]; seen=set()
    for directory,dirs,files in os.walk(root):
        dirs[:]=[d for d in sorted(dirs) if not d.startswith('.') and d not in ('__pycache__','node_modules','.git','build','dist')]
        for fn in sorted(files):
            if not fn.endswith('.py'):continue
            rel=Path(directory,fn).relative_to(root).as_posix()
            low=rel.lower()
            if not ('test' in low or 'fixture' in low or 'conftest' in low):continue
            try:
                text=Path(directory,fn).read_text(errors='replace')
            except OSError:continue
            if not pat.search(text):continue
            lines=text.splitlines()
            for idx,line in enumerate(lines):
                m=pat.search(line)
                if not m:continue
                sym=m.group(0).rstrip('( \t')
                if (rel,sym) in seen:continue
                seen.add((rel,sym))
                start=max(0,idx-6)
                end=min(len(lines),idx+14)
                block='\n'.join(lines[start:end])
                out.append(dict(file=rel,line=start+1,symbol=sym,snippet=block[:900]))
                if len(out)>=limit:return out
    return out


def _rrf(rankings, k=60):
    """Parameter-free Reciprocal Rank Fusion (Cormack et al., SIGIR 2009)."""
    fused={}
    for scores in rankings:
        ranked=sorted((key for key,val in scores.items() if val>0),key=lambda key:(-scores[key],key))
        for rank,key in enumerate(ranked,1):
            fused[key]=fused.get(key,0.0)+1.0/(k+rank)
    return fused


def index(root, requirement, hints):
    # Standard parameter-free retrieval: multi-field BM25 + RRF (k=60) + upward call-graph BFS (8+4+4=16).
    records, incoming, _, _, _ = retrieve(root, requirement, '')
    if not records:
        return {'definitions':0,'edges':0,'candidates':[]}
    query=sorted(set(_words(requirement)))
    extra=sorted(set(_words(hints))-set(query))
    keys_all=list(records)
    bm_name=BM25Okapi([r['name_tokens'] for r in records.values()])
    bm_body=BM25Okapi([r['tokens'] for r in records.values()])
    rankings=[
        dict(zip(keys_all,bm_name.get_scores(query))),
        dict(zip(keys_all,bm_body.get_scores(query))),
    ]
    if extra:
        rankings.append(dict(zip(keys_all,bm_body.get_scores(extra))))
    score=_rrf(rankings,k=60)
    order=sorted((k for k in records if score.get(k,0.0)>0),key=lambda k:(-score[k],k))
    if not order:
        terms=set(query+extra)
        order=sorted(records,key=lambda k:(-len(set(records[k]['tokens'])&terms),k))
    seeds=order[:8]
    back={}
    for start in seeds:
        # Standard BFS upwards along incoming call edges up to depth 4.
        todo=[(start,0)]
        seen={start}
        for node,depth in todo:
            if depth==4: continue
            for caller in incoming.get(node,{}):
                if caller in seen: continue
                seen.add(caller)
                todo.append((caller,depth+1))
                if caller not in seeds:
                    if caller not in back or depth+1<back[caller][0]:
                        back[caller]=(depth+1,node)
    upward=sorted(back,key=lambda k:(back[k][0],-score.get(k,0.0),k))[:4]
    keys=seeds+upward
    extra_keys=[k for k in order if k not in keys][:4]
    chosen=keys+extra_keys
    cards=[]
    for n,k in enumerate(chosen,1):
        rec=records[k]
        hint=rec.get('doc','')
        cards.append(dict(n=n,id=rec['id'],file=rec['file'],line=rec['line'],
            signature=rec.get('signature',''),evidence=hint,sites=[],
            callers=rec.get('callers',[])[:4],
            called=rec.get('callees',[])[:5],via=back[k][1] if k in back and k in keys else ''))
    return dict(definitions=len(records),edges=sum(map(len,incoming.values())),candidates=cards,
                test_examples=_test_snippets(root,cards,3))


def compact(idx):
    lines=[]
    for c in idx['candidates']:
        name=c['id'].split(':')[-1]
        params=c['signature'].removeprefix(name)
        ref=f"{c['n']} {c['file']}:{c['line']} {name}{_short(params,92 if c['n']<=8 else 57)}"
        if c['via']:ref+=' -> '+c['via'].split('.')[-1]
        elif c['callers']:ref+=' <- '+','.join(x.split(':')[-1] for x in c['callers'][:2])
        if c['evidence']:
            ref+=' | '+_short(c['evidence'],100 if c['n']<=8 else 58)
        lines.append(ref)
    return '\n'.join(lines)

if __name__=='__main__':
    q=json.loads(Path('/tmp/goal.json').read_text())
    assert set(q)=={'requirement','hints'}
    print(json.dumps(index(Path('/testbed'),**q)))
