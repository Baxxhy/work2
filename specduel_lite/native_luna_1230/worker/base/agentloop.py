"""The sole autonomous agent. No role other than Test can request shell actions."""
import ast, json, re, collections
from engine import valid, digest, encode
from transport import schema, Session
import tasks, roles

def raw(s):
    return re.sub(r'^\x60{3}(?:python|py)?\s*|\x60{3}$','',s.strip()).strip()

def savepoint(budget, name, code):
    obj=dict(code=code,sha256=digest(code),calls=budget.calls)
    if name=='draft':
        (budget.path/'T1.json').write_text(encode(obj))
    else:budget.save(name,obj)
    return obj

def why(run):
    if run.get('error'):return run['error'][-520:]
    if not run.get('rows'):return 'No cases executed. Check generator and setup.'
    return [dict(i=r['i'],trace=r.get('trace','')[-430:]) for r in run['rows'] if r['v']=='E'][:3]

def feedback(run):
    if not valid(run):return dict(saved=False,errors=why(run))
    rows=run['rows']
    atypical={str(r['i']):r['calls'] for r in rows if r['calls']!=1}
    select=sorted(rows,key=lambda r:(r['v']=='P',r['calls']==1,bool(r.get('assert_lines')),r['i']))[:3]
    coverage=run.get('coverage',{})
    return dict(saved=True,entry=run['target']['qualname'],verdicts=''.join(r['v'] for r in rows),
                atypical_frames=atypical,frame_note='Diagnostic only. A Python frame count is not a submission rule.',
                examples=[{k:r[k] for k in ('i','before','out','observed','measurements','trace','internal_exceptions','test_rejection','assert_lines') if k in r} for r in select],
                missing_lines=coverage.get('not_observed_lines',[])[:36],target_edges=len(coverage.get('observed_edges',[])))

class Tester:
    def __init__(self,arena,budget,stack):
        self.arena,self.budget=arena,budget
        self.model=stack.enter_context(Session(roles.TEST))
    def ask(self,ctx,form):
        return self.budget.ask(self.model,ctx,form,'test')
    def draft(self):
        a,b=self.arena,self.budget
        msg=dict(official=a.prompt,guide=a.read('/testbed/factory_oracle_harness_guide.md'),task=tasks.BASE)
        code='';base={}; stalls=collections.Counter(); seen=set()
        reason='limit'
        while b.calls<72:
            last=b.calls>=71
            acts=['submit'] if last else ['inspect','trial','submit']
            reply=self.ask(dict(msg,remaining=72-b.calls),schema('value',action=acts))
            action=reply['action'];value=reply['value'].strip()
            if action=='inspect':
                result=a.shell(value)
                key=digest(encode(result))
                stalls[key]+=1
                msg=dict(observation=result) if stalls[key]==1 else dict(note='Repeated observation. Use a new measurement or submit.')
            elif not value and code and action=='submit':
                reason='submit_saved'
                break
            else:
                src=raw(value)
                res=a.replay(src)
                msg=dict(execution=feedback(res))
                key=digest(encode(msg))
                stalls[key]+=1
                if valid(res):
                    code,base=src,res
                    savepoint(b,'draft',code)
                    if action=='submit' or key in seen:
                        reason='submitted' if action=='submit' else 'stable_trial'
                        break
                    seen.add(key)
                else:
                    msg['note']='Correct the failing setup or code. Keep a supported assertion failure.'
            if stalls[key]>=2:
                msg['progress']='Repeated identical result. Take a different action or finalize your best executable version now.'
            if stalls[key]>=3 and code:
                reason='no_progress';break
            if stalls[key]>=4 and not code:
                msg=dict(msg,urgent='Return your simplest complete runnable test now.')
                if stalls[key]>=5:reason='stalled_without_module';break
        savepoint(b,'draft',code)
        b.save('base',dict(reason=reason,run=base))
        return code,base

    def revise(self,src,H,review,failures=None):
        answer=self.ask(dict(task=tasks.REPAIR,current=src,H=H,witnesses=review,diagnostic=failures or ''),
                        schema('value',action=['check','module','keep']))
        if answer['action']=='keep':return ''
        new=raw(answer['value'])
        if answer['action']=='module':return new
        try:
            tree=ast.parse(new)
            if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef) or tree.body[0].name!='check_case':return ''
            fn,=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='check_case']
            lines=src.splitlines(True)
            return ''.join(lines[:fn.lineno-1])+new+'\n'+''.join(lines[fn.end_lineno:])
        except (SyntaxError,ValueError):return ''
