"""Single autonomous writer, frozen base and at most two cycles of instrumented falsification."""
from contextlib import ExitStack
from agentloop import Tester,savepoint,why
from duel import Triad
from evidence import expand,search,selected,satisfies,match,packet
from engine import digest,encode,valid

def checkpoint(code):
    return dict(code=code,sha256=digest(code))

def observed(run,i):
    return run['rows'][i] if len(run.get('rows',[]))>i else None

def certificate(j,trial,left):
    i=j['index'];k=j['edit']
    a,b=observed(left,i),observed(trial['alternates'][k],i)
    ok=all(satisfies(row,w) for row,w in zip((a,b),j['wants']))
    return dict(id=j['id'],wants=j['wants'],index=i,ref=a,edit=trial['edits'][k],gap=not ok)

def validate(arena,src,previous,guards,prior_count):
    """Only compare observed public outcomes on the inputs for which they were certified."""
    cur=arena.replay(src)
    if not valid(cur):return None,dict(issue='invalid module',error=why(cur))
    if cur['target']['qualname']!=previous['target']['qualname']:return None,dict(issue='entry changed')
    if len(cur['rows'])<prior_count:return None,dict(issue='lost original cases')
    known={g['index']:g['wants'][0] for g in guards}
    for a,b in zip(previous['rows'][:prior_count],cur['rows']):
        if a.get('test_rejection') and b['v']=='P' and known.get(a['i'])!='P':
            return None,dict(issue='relaxed an uncertified rejection',index=a['i'])
    cache={}
    for g in guards:
        i=g['index'];tag=digest(encode(g['edit']))
        if tag not in cache:cache[tag]=arena.replay(src,g['edit'])
        alt=cache[tag]
        if not alt.get('applied') or not valid(alt):return None,dict(issue='variant execution',id=g['id'],error=why(alt))
        a,b=observed(cur,i),observed(alt,i)
        if not a or not b or not match(g['ref'],a) or not match(a,b):
            return None,dict(issue='witness identity changed',id=g['id'])
        if not all(satisfies(x,w) for x,w in zip((a,b),g['wants'])):
            return None,dict(issue='witness verdict',id=g['id'],need=g['wants'],actual=[a['v'],b['v']],
                             failures=[x.get('trace','')[-210:] for x in (a,b)])
    return cur,dict(verified=[g['id'] for g in guards])

def cycle(arena,tester,triad,H,base,code,guards,used,previous,turn):
    t=triad.b
    prop=triad.challenge(H,code,base,previous,turn)
    n=len(base['rows'])
    expanded,left,extension=expand(arena,code,base,prop,turn)
    search_result=search(arena,expanded,left,prop,H,used,n,turn)
    short=selected(search_result['pairs'])
    revised,judged,flip=triad.decide(H,short,turn,prop['question'])
    event=dict(start=digest(code),H_before=H,H_after=revised,question=prop['question'],visible=left,
               extra=len(left['rows'])-n,extension=extension,selected=[r['id'] for r in short],
               judgments=judged,flip=flip,tried=[],**search_result)
    # Keep independently witnessed valid checks even if a proposed repair fails.
    known=[]; required=[];review=[]
    for j in judged:
        if j['kind']=='both_forbidden':continue
        guard=certificate(j,search_result,left)
        j['gap']=guard['gap']
        if not guard['gap'] and not j['novel']:known.append(guard)
        else:required.append(guard)
        p=next(r for r in short if r['id']==j['id'])
        review.append(dict(public=packet(p,False),required=j['wants'],old=p['kind'],reason=j['reason'],quote=j['quote']))
    guards=guards+known
    status='covered' if known else 'open'
    if required:
        plus=any(g['index']>=n for g in required)
        initial=expanded if plus else code
        candidate=initial
        need=any(g['gap'] for g in required)
        if need:
            candidate=tester.revise(initial,revised,review)
        status='kept'
        for attempt in range(2):
            if not candidate or candidate==code:break
            actual,check=validate(arena,candidate,left,guards+required,n)
            event['tried'].append(dict(**checkpoint(candidate),check=check))
            if actual:
                code,base=candidate,actual
                guards+=required
                status='adopted'
                break
            status='rollback'
            if attempt or t.calls>=80-(3 if turn==1 else 0):break
            if check['issue'] not in ('invalid module','witness verdict'):break
            candidate=tester.revise(initial,revised,review,check)
    event.update(status=status,end=digest(code),protected=[g['id'] for g in guards],calls=t.calls)
    t.save('round'+str(turn),event)
    feedback=dict(problem=prop['question'],result=status,measure=revised['measure'],
                  observations=len(short),expansion=extension,repairs=[a['check'] for a in event['tried']],
                  edit_errors=[a.get('error') for a in event['trials'] if a.get('error')])
    return revised,base,code,guards,feedback

def solve(R,contract,arena,budget):
    def freeze(i,code):
        savepoint(budget,'selected'+str(i),code)
    with ExitStack() as stack:
        agent=Tester(arena,budget,stack)
        seed,base=agent.draft()
        code=seed
        reason='no draft'; completed=0
        if code:
            triad=Triad(R,budget,stack)
            H=triad.init()
            budget.save('H0',H)
            guards=[];used=set();prev={}
            for turn in (1,2):
                if budget.calls+3>80:
                    reason='budget';break
                before=H
                H,base,code,guards,prev=cycle(arena,agent,triad,H,base,code,guards,used,prev,turn)
                budget.save('H'+str(turn),H)
                completed=turn
                freeze(turn,code)
                reason='completed'
                if not (H['question'].strip() or H['measure'].strip()) or (
                    H['question']==before['question'] and H['measure']==before['measure'] and prev['result']!='adopted'):
                    reason='no new question';break
        for i in range(completed+1,3):freeze(i,code)
        (budget.path/'T3.json').write_text(encode(checkpoint(code)))
        if code:arena.put(encode(dict(certificates={arena.sid:dict(description='Requirement checks and coverage cases',code=code)})),'/tmp/eval_output.json')
        budget.save('end',dict(reason=reason,rounds=completed,calls=budget.calls,tokens=budget.tokens))
        return seed,code,reason
