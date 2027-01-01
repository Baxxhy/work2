"""Replay the V8 plan cache for every slot. Only request new judgments when measurement was lost."""
from contextlib import ExitStack
from agentloop import raw,savepoint
from engine import valid,digest,encode
from pipeline import prepare,validate
from evidence import expand,search,selected,diagnosis
from local_repair import prestate_edits,controls,unexpected
from duel import Triad
import ast,textwrap

def verdicts(arena,seed,base,r):
    old=arena.replay(seed)
    n=len(old['rows'])
    ordered=sorted({j['index'] for j in r['judgments'] if j['novel'] and j['kind']=='opposite' and 'gap' in j})
    nold=len(base['rows'])
    if len(ordered)+n!=nold:return []
    guards=[]
    for v in r['judgments']:
        if v['kind']=='both_forbidden' or 'gap' not in v:continue
        if v['novel'] and v['index'] not in ordered:continue
        i=n+ordered.index(v['index']) if v['novel'] else v['index']
        guards.append(dict(id=v['id'],index=i,edit=r['edits'][v['edit']],wants=v['wants'],ref=base['rows'][i]))
    return guards

def replay_known(arena,seed,old,final,cycles,notes):
    identified=set()
    for r in cycles:
        if r['status']=='adopted' and digest(final)==r['end']:
            run=arena.replay(final)
            if not valid(run):continue
            proofs=verdicts(arena,seed,run,r)
            if not proofs:continue
            valid_again,reason=validate(arena,final,old,proofs,len(old['rows']))
            if not valid_again:
                notes.append(dict(kind='inconclusive replay',detail=reason))
                continue
            corrected,changes=controls(arena,seed,old,final,proofs)
            notes.extend(changes)
            return corrected
        if r['status']=='rollback' and r['start']==digest(seed):
            for failed in r['tried']:
                run=arena.replay(failed)
                if not valid(run):continue
                proofs=verdicts(arena,seed,run,r)
                if not proofs:continue
                _,why=validate(arena,failed,old,proofs,len(old['rows']))
                if why.get('actual')!=['P','P']:continue
                for fix,log in prestate_edits(failed):
                    if digest(fix) in identified:continue
                    identified.add(digest(fix))
                    valid_again,reason=validate(arena,fix,old,proofs,len(old['rows']))
                    if valid_again and not unexpected(arena,old,fix,proofs):
                        notes.append(dict(log,check=reason))
                        return fix
    return final

def statement_edit(info,p):
    # A multi-line statement sometimes arrives anchored to just one of its argument lines.
    # Recover only if the AST gives a unique smallest enclosing statement of the same kind.
    if not p.get('first') or p['first']!=p.get('last'):return p
    try:
        stmt,=ast.parse(textwrap.dedent(p['replacement'])).body
        tree=ast.parse(textwrap.dedent(info['source']))
        i=int(p['first'])
        containers=[v for v in ast.walk(tree) if type(v)==type(stmt) and v.lineno<=i<=v.end_lineno]
        if not containers:return p
        smallest=min(containers,key=lambda v:v.end_lineno-v.lineno)
        if isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef)):return p
        return dict(p,first=str(smallest.lineno),last=str(smallest.end_lineno))
    except (ValueError,SyntaxError):return p

def recover_pairs(arena,seed,old,r,turn):
    proposal=dict(r['plan'])
    if any('syntax' in why or 'indent' in why for why in r['issues']):
        for k in ('primary','alternative'):proposal[k]=statement_edit(old['target'],proposal[k])
    extended,left,msg=expand(arena,seed,old,proposal,turn)
    n=len(old['rows'])
    trial=search(arena,extended,left,proposal,set(),n,turn,[])
    for row in trial['pairs']:
        for side,run in (('A', left), ('B',trial['alternates'][row['edit']])):
            calls=run['rows'][row['index']].get('input_calls',[])
            row['calls_'+side]=[z for z in calls if z['method'] in r['h']['quote']][:5]
    short=selected(trial['pairs'])
    info=diagnosis(old,left,trial,short)
    return extended,left,trial,short,info,msg

def solve(R,contract,arena,budget):
    seed=arena.seed
    savepoint(budget,'draft',seed)
    hist=arena.prefix; first=hist['frozen']
    savepoint(budget,'selected1',first)
    code=first;notes=[];replays=[]
    old=arena.replay(seed)
    if not valid(old):raise ValueError('Frozen baseline not executable')
    code=replay_known(arena,seed,old,code,hist['cycles'],notes)
    # At most one additional blind decision for the most recent lost response. No access to any scores.
    with ExitStack() as stack:
        if code==seed and first==seed:
            for turn in range(len(hist['cycles']),0,-1):
                r=hist['cycles'][turn-1]
                if r['status']!='open' or r['start']!=digest(seed):continue
                clipped=any(len(x.get('pre',''))>=320 for x in r['projected'].values())
                bad=r['extension']=='invalid generator'
                if not (bad or clipped):continue
                expanded,left,trial,short,info,msg=recover_pairs(arena,seed,old,r,turn)
                event=dict(turn=turn,clipped=clipped,broken_body=bad,extension=msg,facts=info,
                           trials=trial['trials'],offered=[x['id'] for x in short])
                replays.append(event)
                if not short:continue
                # Reuse the numbered-clause protocol while explicitly restoring the fixed R in this fresh session.
                triad=Triad(R,budget,stack,None)
                H=r['h']
                # The original question may be unresolved. Interpret explicit boundary rules independently.
                H=dict(H,measure=H['measure']+' Recheck all raw fields. If an explicit conditional applies, use its stated consequence without extra conditions.')
                updated,judgments,flip=triad.decide(H,short,turn,info['near'],restore=True)
                event.update(judgments=judgments,flipped=flip,updated=updated)
                prep=prepare(arena,seed,old,expanded,left,trial,judgments,short,info)
                if not prep:break
                candidate,baseline,known,needed,review=prep
                if not needed:break
                if any(g['gap'] for g in needed):
                    # Up to one new test action. Check only the witnessed correction.
                    from agentloop import Tester
                    test=Tester(arena,budget,stack)
                    updated['requirement']=R
                    candidate=test.revise(candidate,updated,review)
                if candidate and candidate!=seed:
                    ok,check=validate(arena,candidate,baseline,known+needed,len(old['rows']))
                    event.update(check=check,candidate=candidate)
                    if ok and not unexpected(arena,old,candidate,known+needed):
                        notes.append(dict(kind='restore_evidence',turn=turn,check=check))
                        code=candidate
                break
    budget.save('verification',dict(actions=notes,replays=replays,first=digest(first),final=digest(code)))
    savepoint(budget,'selected2',code)
    budget.save('end',dict(reason='checked',calls=budget.calls,tokens=budget.tokens))
    arena.put(encode(dict(certificates={arena.sid:dict(description='Requirement checks and coverage cases',code=code)})),'/tmp/eval_output.json')
    return seed,code,'checked'
