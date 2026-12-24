"""Read-only cross-checks for saved artifacts."""
import ast
import collections
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def part(text):
    try:
        tree=ast.parse(text)
        codes={}
        rest=[]
        for node in tree.body:
            if isinstance(node,ast.FunctionDef) and node.name in ('build_cases','check_case'):
                codes[node.name]=ast.dump(node)
            else:
                rest.append(ast.dump(node))
        return [codes['build_cases'],codes['check_case'],rest]
    except (KeyError,SyntaxError):
        return [text]*3


def run(tag,split):
    root=HERE/'runs'/tag
    out=HERE/'results' if tag=='main' else HERE/'results'/tag
    scores=list(csv.DictReader((out/(split+'-scores.csv')).open(encoding='utf-8-sig')))
    expected={(s['group'],s['arm'],s['instance']+'/'+s['sid']):s for s in scores}
    proof_rows=list(csv.DictReader((root/(split+'-arms.csv')).open(encoding='utf-8-sig')))
    calls=[]
    seen=set()
    labels=collections.Counter()
    failures=collections.Counter()
    for (g,a,key),entry in expected.items():
        d=root/g/'audit'/entry['id']
        p=read(d/'A/public.json')
        assert p==read(root/('M' if g=='G' else 'G')/'audit'/d.name/'A/public.json')
        ms=list(d.glob('*meta-*.json'))
        assert ms
        for m in ms:
            meta=read(m)
            assert meta['network']=='none' and '/'.join(meta['key'])==key
            assert meta['model']=='gpt-6-luna' and meta['effort']=='medium'
        if a=='A':
            for trace in d.glob('*/trace.jsonl'):
                events=[json.loads(t) for t in trace.read_text().splitlines()]
                calls.extend(e for e in events if e['kind']=='request')
        code=read(d/a/'done.json')['code']
        assert hashlib.sha256(code.encode()).hexdigest()==entry['sha256']
        chosen=read(d/'A/done.json')['code']
        if a!='A' and code!=chosen:
            labels[g,a,'+'.join(k for k,x,y in zip(['input','check','shared'],part(chosen),part(code)) if x!=y)]+=1
        rows=[r for r in proof_rows if (r['group'],r['arm'],r['key'])==(g,a,key)]
        if not code:
            assert not rows
            continue
        assert len(rows)==2+len(ast.literal_eval(entry['controls']))
        for r in rows:
            token=(g,a,key,r['state'],r['control'])
            assert token not in seen
            seen.add(token)
            assert read(d/r['source']/'done.json')['code']==code
            if r['kind']=='infra_error':
                assert r['error'].startswith('execution_failed:') and 'coverage_save_failed:' not in r['error']
            if r['state'] in ('gold','mutant'):
                assert r['kind']==entry[r['state']+'_kind']
            if r['truncated']=='True':
                failures['truncation']+=1
            if r['kind']!='passed':
                failures[r['kind']]+=1
    assert len(seen)==len(proof_rows)
    print(tag,split,'scored',len(scores),'arms',len(seen),'trigger kinds',dict(failures))
    print('actual requests',len(calls),collections.Counter(e.get('http') for e in calls),
          'reported token totals',[sum(e.get(k) or 0 for e in calls) for k in ['input','output']])
    print('changed',dict(labels))
    assert all(e.get('model')=='gpt-6-luna' for e in calls if not e.get('error'))


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2])
