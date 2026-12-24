"""Pure, candidate-independent scoring of generation-time counterfactuals."""
import itertools
import json
import random
import re


def ground(text, rules):
    """Reject hallucinated spans. A literal span checks provenance, not interpretation."""
    out = {}
    for rule in rules[:6] if isinstance(rules, list) else []:
        keys = ('id','quote','trigger','allow','violate','free')
        if not isinstance(rule,dict) or not all(isinstance(rule.get(k),str) and rule[k].strip() for k in keys):
            continue
        if rule['quote'] in text and re.fullmatch(r'r[1-9]',rule['id']):
            out[rule['id']] = {k:rule[k][:800] for k in keys}
    return list(out.values())


def blind(result, seed, skip=()):
    pairs = [(k,r) for k,r in result['rows'].items() if k not in skip and r.get('obs') is not None]
    random.Random(seed).shuffle(pairs)
    payload, mapping = [], {}
    for i, (k,r) in enumerate(pairs):
        qid = 'q'+str(i)
        mapping[qid]=k
        payload.append(dict(qid=qid, **{field:r.get(field) for field in ('rule','facts','input','obs')}))
    return payload,mapping


def restore(mapping,answers):
    result={}
    if isinstance(answers,dict):
        for k,a in answers.items():
            if k in mapping and isinstance(a,dict) and a.get('label') in ('allow','violate','unknown') and type(a.get('applies')) is bool and isinstance(a.get('reason'),str):
                result[mapping[k]]=dict(label=a['label'],applies=a['applies'],reason=a['reason'][:360])
    return result


def support(sets):
    """Minimum sites hitting all nonempty sets. Bound search and signal unresolved on exhaustion."""
    constraints = [set(s) for s in sets if s]
    if not constraints:return []
    universe=sorted(set().union(*constraints))
    trials=0
    for size in range(1,len(universe)+1):
        for subset in itertools.combinations(universe,size):
            trials+=1
            if trials>50000:return None
            if all(not s.isdisjoint(subset) for s in constraints):return list(subset)
    return None


def diagnose(result, rules, grades):
    rows=result['rows']
    known={r['id'] for r in rules}
    def label(k):
        g=grades.get(k,{})
        if rows[k]['rule'] in known and g.get('applies') is True:
            return g.get('label','unknown')
        return 'unknown'
    def matches(k):
        verdict=rows[k]['verdict']
        return ((label(k)=='allow' and verdict=='accept') or
                (label(k)=='violate' and verdict=='reject' and bool(rows[k]['hit'])))
    passed={k for k in rows if matches(k)}
    false_alarms=[k for k,r in rows.items() if label(k)=='allow' and r['verdict']=='reject']
    leaks=[k for k,r in rows.items() if label(k)=='violate' and r['verdict']=='accept']
    missing=[k for k,r in rows.items() if k.endswith('.real') and not r['invoked']]
    silent=[k for k,r in rows.items() if r['verdict']=='accept' and not r['hit']]
    suspect=[k for k in rows if k.endswith('.real') and k not in missing and label(k)=='violate']
    must=set().union(*(set(rows[k]['fail']) for k in false_alarms))
    guarded={k:set(rows[k]['fail'])-must for k in sorted(passed) if label(k)=='violate'}
    attribution = ('dual-risk' if suspect else 'test-risk') if false_alarms or leaks else (
                   'source-risk' if suspect else 'consistent' if passed else 'unresolved')
    covered=set()
    contrasts=[]
    fingerprints=set()
    for key,r in rows.items():
        if not key.endswith('.real'):continue
        pid=key.split('.')[0]
        pair=[pid+'.good',pid+'.bad']
        group=[k for k in rows if k.startswith(pid+'.')]
        if (r['invoked'] and all(k in rows and rows[k].get('input')==r.get('input') for k in group)
            and all(k in passed for k in pair) and {label(k) for k in pair}=={'allow','violate'}
            and all(k in passed or label(k)=='unknown' for k in group)
            and not any(rows[k]['verdict']=='error' for k in group)):
            stamp=(r['rule'],r.get('input'),tuple(sorted(json.dumps(rows[k]['obs'],sort_keys=True) for k in pair)))
            if stamp not in fingerprints:
                fingerprints.add(stamp)
                covered.add(r['rule'])
                contrasts.append(pid)
    return dict(state=attribution, covered=sorted(covered), gaps=sorted(known-covered),
                contrasts=contrasts,unreached=missing, silent=silent, suspect_source=suspect,
                leaks=leaks,false_alarms=false_alarms, must_change=sorted(must),
                must_split=[k for k,s in guarded.items() if not s],
                keep_support=support(guarded.values()), conserved=sorted(passed),
                unresolved=[k for k in rows if label(k)=='unknown'],errors=result.get('errors',[]))


def select(a,b,rules,grades):
    """Pareto safety on the frozen panel. No credit for a green run or new case count alone."""
    if b.get('errors') or not b.get('rows'):return False,'invalid replay'
    if a.get('target') and b['target']!=a['target']:return False,'entry drift'
    before,after=diagnose(a,rules,grades),diagnose(b,rules,grades)
    old,new=a.get('factory',[]),b.get('factory',[])
    if len(new)<len(old):return False,'factory case removed'
    for i,case in enumerate(new):
        if i<len(old) and case['input']!=old[i]['input']:return False,'factory input drift'
        prev=old[i]['verdict'] if i<len(old) else 'accept'
        if prev!=case['verdict'] and prev!='error':
            if not any(k.endswith('.real') and b['rows'][k]['index']==i and b['rows'][k]['invoked']
                       for k in after['conserved']):
                return False,'unexplained factory change '+str(i)
    for key,row in a['rows'].items():
        match=b['rows'].get(key)
        if not match:return False,'missing frozen row '+key
        fields=['input','rule','facts','index','obs']
        if row['verdict']=='error':
            fields=[f for f in fields if row.get(f) is not None]
        if any(row.get(f)!=match.get(f) for f in fields):
            return False,'changed evidence '+key
        if key.endswith('.real') and row['invoked'] and not match['invoked']:
            return False,'lost invocation '+key
        if key.endswith('.real') and key in before['unresolved'] and row['verdict']=='reject' and match['verdict']!='reject':
            return False,'unexplained rejection erased '+key
    for f in ['conserved','contrasts','covered']:
        if not set(before[f]) <= set(after[f]):return False,'regression '+f
    for f in ['leaks','false_alarms','unreached']:
        if not set(after[f]) <= set(before[f]):return False,'new '+f
    if (len(after['contrasts'])>len(before['contrasts']) or
        any(len(after[k])<len(before[k]) for k in ('leaks','false_alarms','errors','unreached'))):
        if not after['conserved']:return False,'no independent evidence'
        return True,'improved with frozen decisions conserved'
    return False,'no demonstrated improvement'


def retry(reason, remaining):
    """One bounded attempt for concrete counterexamples to the proposed revision."""
    return remaining >= 9 and reason != 'no demonstrated improvement'
