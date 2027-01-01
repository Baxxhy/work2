"""Single autonomous writer, frozen base and at most two cycles of instrumented falsification."""
from contextlib import ExitStack
from agentloop import Tester,savepoint,why
from duel import Triad
from evidence import expand,search,selected,satisfies,match,packet,restrict,diagnosis
from engine import digest,encode,valid
from routes import dead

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
        if not match(a,b):return None,dict(issue='lost prior input',index=a['i'])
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

def prepare(arena,code,base,expanded,left,search_result,judged,short,info):
    """Only the subset with actual certified evidence may enter the submitted generator."""
    n=len(base['rows'])
    use=[j for j in judged if j['kind']!='both_forbidden' and
         (not j['novel'] or j['index'] in info['viable'])]
    # Competing alternatives can disagree on the *same visible observation*.
    conflicts={j['index'] for j in use if any(z['index']==j['index'] and z['wants'][0]!=j['wants'][0] for z in use)}
    use=[j for j in use if j['index'] not in conflicts]
    picked=sorted({j['index'] for j in use if j['novel'] and j['kind']=='opposite'})
    use=[j for j in use if not j['novel'] or j['index'] in picked]
    chosen=restrict(expanded,[i-n for i in picked]) if picked else code
    baseline=arena.replay(chosen) if picked else base
    if not valid(baseline) or len(baseline['rows'])!=n+len(picked):return None
    for i,k in enumerate([*range(n),*picked]):
        if not match(dict(left['rows'][k],i=i),baseline['rows'][i]):return None
    known=[];required=[];review=[]
    for j in use:
        guard=certificate(j,search_result,left)
        j['gap']=guard['gap']
        if j['novel']:
            guard['index']=n+picked.index(j['index'])
            guard['ref']=dict(guard['ref'],i=guard['index'])
        if not guard['gap'] and not j['novel']:known.append(guard)
        else:required.append(guard)
        p=next(r for r in short if r['id']==j['id'])
        review.append(dict(public=packet(p,False),required=j['wants'],old=p['kind'],reason=j['reason'],quote=j['quote']))
    return chosen,baseline,known,required,review

def cycle(arena,triad,H,base,code,guards,used,previous,turn,retry):
    t=triad.b
    prop=triad.challenge(H,code,base,previous,turn)
    n=len(base['rows'])
    expanded,left,extension=expand(arena,code,base,prop,turn)
    sr=search(arena,expanded,left,prop,used,n,turn,retry)
    short=selected(sr['pairs'])
    facts=diagnosis(base,left,sr,short)
    # Never infer a verdict from two identical outputs. Keep the unresolved premise live.
    revised,judged,flip=triad.decide(H,short,turn,facts['near'])
    event=dict(start=digest(code),H_before=H,question=H['contrast'],visible=left,search_facts=facts,
               extra=len(left['rows'])-n,extension=extension,selected=[r['id'] for r in short],
               judgments=judged,flip=flip,tried=[],**sr)
    prep=prepare(arena,code,base,expanded,left,sr,judged,short,facts)
    status='open'
    if not prep:status='unstable'
    else:
        current,baseline,known,required,review=prep
        guards=guards+known
        if known:status='covered'
        if required:
            candidate=current
            if any(g['gap'] for g in required):
                candidate=triad.tester.revise(current,revised,review)
            status='kept'
            for attempt in range(2):
                if not candidate or candidate==code:break
                actual,check=validate(arena,candidate,baseline,guards+required,n)
                event['tried'].append(dict(**checkpoint(candidate),check=check))
                if actual:
                    code,base=candidate,actual
                    guards+=required
                    status='adopted'
                    break
                status='rollback'
                # Retry only if the controller can state a concrete unsatisfied requirement.
                if attempt or t.calls>=7 or check['issue'] not in ('invalid module','witness verdict'):break
                candidate=triad.tester.revise(current,revised,review,check)
    hint=revised['route']
    if not facts['active'] and not judged:hint='stimulus'
    elif not short and sr['probe_errors']:hint='observation'
    elif not short:hint='alternative'
    if not judged:
        # An unestablished premise cannot be silently replaced by a weaker property.
        revised.update(condition=H['condition'],obligation=H['obligation'])
    revised['route']=hint
    event.update(H_after=revised,status=status,end=digest(code),protected=[g['id'] for g in guards],calls=t.calls)
    feedback=dict(next_step=hint,previous_outcome=status,measured=facts,extension=extension,
                  errors=sr['probe_errors']+[e['error'] for e in sr['trials'] if e.get('error')],
                  applied=sum(bool(z.get('applied')) for z in sr['trials']),comparable=len(sr['pairs']),
                  previous_effects=[{k:z[k] for k in ('active','pre','effect')} for z in
                    sorted(sr['projected'].values(),key=lambda z:not z['active'])[:2]],
                  edits=[a['check'] for a in event['tried'][-1:]])
    return revised,base,code,guards,feedback,sr['edits'],event

def solve(R,contract,arena,budget):
    original=arena.seed
    savepoint(budget,'draft',original)
    base=arena.replay(original)
    budget.save('base',dict(run=base))
    if not valid(base):raise ValueError('Frozen test replay failed')
    final=original;active=original
    guards=[];used=set();prev={};redo=[];finished=0
    reason='round limit'
    with ExitStack() as stack:
        actor=Tester(arena,budget,stack)
        triad=Triad(R,budget,stack,actor)
        H=triad.init()
        budget.save('H0',H)
        binding=dict(status='original')
        if dead(base):
            active,base,binding=triad.rebind(arena,active,base,H)
        budget.save('entry',dict(**binding,sha=digest(active)))
        pending=binding['status']=='pending'
        original_target=base['target']['file']
        for turn in (1,2):
            if not original_target:reason='no local target';break
            if budget.calls>5:reason='budget';break
            old=final
            H,base,active,guards,prev,redo,event=cycle(arena,triad,H,base,active,guards,used,prev,turn,redo)
            if pending and any(g['wants'] in (['P','R'],['R','P']) for g in guards):
                pending=False
                event['entry_verified']=True
            if not pending:final=active
            event.update(selected_start=digest(old),selected_end=digest(final))
            budget.save('round'+str(turn),event)
            budget.save('H'+str(turn),H)
            savepoint(budget,'selected'+str(turn),final)
            finished=turn
            if event['status'] in ['adopted','rollback','kept'] or (event['status']=='covered' and H['route']=='stop'):
                reason='evidence resolved' if event['status'] in ('covered','adopted') else 'unverified edit'
                break
            if H['route']=='stop':reason='no further measurement';break
        for i in range(finished+1,3):savepoint(budget,'selected'+str(i),final)
        (budget.path/'T3.json').write_text(encode(checkpoint(final)))
        arena.put(encode(dict(certificates={arena.sid:dict(description='Requirement checks and coverage cases',code=final)})),'/tmp/eval_output.json')
        budget.save('end',dict(reason=reason,rounds=finished,calls=budget.calls,tokens=budget.tokens))
    return original,final,reason
