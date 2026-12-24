"""Decisions depend on observed behavior, never on an official arm or a test's spelling."""
import ast
import difflib
import json

ACCEPT = {'pass','no_assert'}
FAILURE = {'fail','error'}
KNOWN = ACCEPT | FAILURE


def quote_in(s, text):
    norm = lambda t: ' '.join(str(t).replace(chr(96),'').split())
    return bool(s and isinstance(s,str) and norm(s) and norm(s) in norm(text))


def parse(answer):
    try:
        return json.loads(answer.strip().removeprefix(''+'```json').removeprefix('```').removesuffix('```').strip(),strict=False)
    except (ValueError, AttributeError):
        return None


def proposals(answer, requirement):
    items = parse(answer)
    found = {}
    if isinstance(items,list):
        for item in items:
            if not isinstance(item,dict) or not quote_in(item.get('quote'),requirement):
                continue
            try:
                f = ast.parse(item['factory'])
                node, = f.body
                if not isinstance(node,ast.FunctionDef) or node.name!='build_cases':
                    continue
                if any(isinstance(n,ast.Assert) for n in ast.walk(f)):
                    continue
            except (TypeError,KeyError,ValueError,SyntaxError):
                continue
            if type(item.get('anchor'))!=int or not 0<=item['anchor']<24:
                item['anchor'] = None
            found.setdefault(ast.dump(f),item)
    return sorted(found.values(),key=lambda x:len(x['factory']))[:2]


def judgments(answer, rows, text):
    labels = parse(answer)
    out = {}
    if not isinstance(labels,dict):
        return out
    groups = {}
    for k, row in rows.items():
        val = labels.get(k)
        if not isinstance(val,dict) or not val.get('reason'):
            continue
        tag = val.get('label')
        if tag not in ('SUPPORTED','VIOLATED','INAPPLICABLE','UNDETERMINED'):
            continue
        if tag in ('SUPPORTED','VIOLATED'):
            if (not quote_in(val.get('quote'),text) or not row.get('calls')
                or val.get('in_contract') is not True or row.get('state') not in KNOWN):
                continue
        groups.setdefault(fingerprint(row),[]).append(k)
        out[k] = val
    for keys in groups.values():
        if len({out[k]['label'] for k in keys})>1:
            for k in keys:
                out.pop(k)
    return out


def fingerprint(r):
    return tuple(str(r.get(k)) for k in ('x','positions','kwargs','target','calls','after','setup'))


def setup_failure(rows,logs):
    for row in rows.values():
        if row.get('state')!='unavailable':
            continue
        trace = row.get('trace','')
        last = trace.strip().splitlines()[-1:] or ['']
        if ('in build_cases' in trace and 'in build_cases' in logs and
            last[0] and last[0] in logs):
            return True
    return False


def collision(rows):
    return any(k.startswith('p') and v.get('duplicate') and
               ('<addr>' in v.get('x','') or '<id>' in v.get('x',''))
               for k,v in rows.items())


def gaps(rows, grades):
    out = {}
    for k, row in rows.items():
        tag = grades.get(k,{}).get('label')
        if row.get('duplicate'):
            continue
        if tag=='VIOLATED' and row['state'] in ACCEPT:
            out[k]='false_accept'
        if tag=='SUPPORTED' and row['state']=='fail':
            out[k]='false_reject'
    return out


def apply(code, answer):
    changes = parse(answer)
    if not isinstance(changes,dict):
        return code,'invalid response'
    candidate = code
    try:
        for diff in changes.get('edits',[]):
            if not diff['old'] or candidate.count(diff['old'])!=1:
                return code,'ambiguous edit'
            candidate = candidate.replace(diff['old'],diff['new'],1)
        ast.parse(candidate)
    except (KeyError,TypeError,SyntaxError,ValueError):
        return code,'invalid edit'
    return candidate,str(changes.get('reason',''))


def compare(before, after):
    """Replay old stimuli under candidate checks, and look for coverage by the new factory."""
    diff = {}
    for k,row in before.items():
        if row['state'] not in KNOWN:
            continue
        new = after.get('old'+k[1:] if k.startswith('n') else k,{})
        a,b = row['state'],new.get('state','unavailable')
        same = fingerprint(row)==fingerprint(new)
        if b=='no_assert' or (row.get('calls') and not new.get('calls')):
            b='skip'
        cover = [i for i,v in after.items() if i.startswith('n') and
                 fingerprint(v)==fingerprint(row) and v.get('state')==new.get('state')]
        diff[k] = dict(change=a+'->'+b, same=same, covered=cover,
                       old=row.get('line'),new=new.get('line'),lost_hits=bool(row.get('hit') and not new.get('hit')))
    return diff


def gate(before, after, grades, review):
    diff = compare(before,after)
    gaps_before = gaps(before,grades)
    breaks, fixes = [], []
    for k, delta in diff.items():
        old,new = delta['change'].split('->')
        label = grades.get(k,{}).get('label')
        verified = review.get(k,{}) if isinstance(review,dict) else {}
        if not isinstance(verified,dict):
            verified = {}
        if old=='fail' and label!='SUPPORTED' and label!='INAPPLICABLE':
            # A label alone, or the same outcome with an unrelated assertion, cannot preserve a failure.
            if new!='fail' or not delta['same'] or verified.get('same_violation') is not True:
                breaks.append(k+' failure lost or changed')
            elif k.startswith('n') and not delta['covered']:
                breaks.append(k+' real trigger lost')
        if old in ACCEPT and new in ('fail','error') and label!='VIOLATED':
            breaks.append(k+' unsupported new rejection')
        if old=='pass' and (new=='skip' or delta['lost_hits']) and not verified.get('equivalent_check'):
            breaks.append(k+' bypass')
        if label=='VIOLATED' and old=='fail' and new!='fail':
            breaks.append(k+' counterexample')
        if k in gaps_before and delta['same'] and (
            (label=='VIOLATED' and new=='fail' and verified.get('same_violation') is True) or
            (label=='SUPPORTED' and new=='pass')):
            fixes.append(k)
        if old=='error' and new in ('pass','fail') and verified.get('setup_corrected') is True:
            fixes.append(k)
    if not any(k.startswith('n') for k in after):
        breaks.append('empty factory')
    if any(r['state'] not in ('pass','fail','no_assert') for k,r in after.items() if k.startswith('n')):
        breaks.append('candidate native or diagnostic error')
    if not isinstance(review,dict) or review.get('safe') is not True:
        breaks.append('unresolved behavioral comparison')
    return diff, breaks, fixes


def change_summary(old,new):
    return '\n'.join(difflib.unified_diff(old.splitlines(),new.splitlines(),n=2))[:8000]
