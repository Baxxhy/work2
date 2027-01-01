"""Policies shared by both visible code states. No task labels or performance feedback."""
import ast, copy, json, re, traceback, random
from pathlib import Path
from evidence import clean, checklist, valid, checks, digest, compact, evidence, diagnose, deltas
from review import prompt, Roles, LOCATOR, PLANNER, CHALLENGE, DIR
from sandbox import clip

def unfence(text):
    s=text.strip()
    if s.startswith(chr(96)*3):s='\n'.join(s.splitlines()[1:]).removesuffix(chr(96)*3)
    return s.strip()+'\n' if s.strip() else ''

def public_brief(t):
    return dict(obligations=t['obligations'],freedom=t['freedom'],refinements=t.get('refinements',[]))

def signature_of(run):
    return run.get('entry','')+run.get('signature','')

def aggregate(rows):
    return 'E' if not rows or any(x['v']=='E' for x in rows) else 'R' if any(x['v']=='R' for x in rows) else 'P'

def compact_trial(run):
    report=evidence(run,True)
    # Return all rejections and a cross-section of passing cases. Full trace remains in the journal.
    rows=report['cases']
    report['cases']=[r for r in rows if r['v']!='P']+[r for r in rows if r['v']=='P'][:7]
    report['flags']=diagnose(run)
    return report

def interface(src):
    """Only author imports and input construction are shared, never check_case or helpers."""
    tree=ast.parse(src)
    parts=[]
    for node in tree.body:
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            parts.append(ast.unparse(node))
        if isinstance(node,ast.FunctionDef) and node.name=='build_cases':
            ast_body=[n for n in node.body if not isinstance(n,(ast.Assert,ast.Expr)) or isinstance(n,ast.Expr) and not isinstance(n.value,ast.Constant)]
            node.body=ast_body
            parts.append(ast.unparse(node))
    return '\n'.join(parts)

def compose(src,proposal):
    tree=ast.parse(src)
    for name in ('build_cases','check_case'):
        node,=ast.parse(unfence(proposal[name])).body
        if not isinstance(node,ast.FunctionDef) or node.name!=name or node.decorator_list:
            raise ValueError('Expected a plain def '+name)
        # The public harness binds target at module scope, not by injection.
        args=node.args
        if not (args.defaults or args.posonlyargs or args.kwonlyargs):
            args.args=[a for a in args.args if a.arg!='target']
        n=0 if name=='build_cases' else 1
        if len(args.args)+len(args.posonlyargs)-len(args.defaults)>n or any(v is None for v in args.kw_defaults):
            raise ValueError('Use def build_cases() and def check_case(case) only. target is a module global.')
        i,=[i for i,x in enumerate(tree.body) if isinstance(x,ast.FunctionDef) and x.name==name]
        tree.body[i]=node
    compile(tree,'parallel.py','exec')
    return ast.unparse(tree)+'\n'

def compare_cells(cells):
    diff=[];unpaired=[]
    for pair in ('AB','CD'):
        left,right=(cells[x] for x in pair)
        if not valid(left) or not valid(right):
            unpaired.append((pair,'execution error'))
            continue
        a,b=left['rows'],right['rows']
        if len(a)!=len(b):unpaired.append((pair,'count'))
        for u,v in zip(a,b):
            if clean(u['args'])!=clean(v['args']):
                unpaired.append((pair,u['i']))
            elif u['v']!=v['v']:
                diff.append(dict(pair=pair,index=u['i'],results=u['v']+v['v']))
    complete=all(valid(t) and not t.get('capped') for t in cells.values()) and not unpaired
    # Distinct inputs and paths can reveal a testing opportunity, never an oracle.
    delta=deltas(cells['A'],cells['C']) if valid(cells['C']) else {}
    return dict(complete=complete,disagreements=diff,unpaired=unpaired,delta=delta,
                outcomes={k:''.join(x['v'] for x in t['rows']) if valid(t) else 'E' for k,t in cells.items()})

class Protocol:
    def __init__(self,box,channel,requirement,category,contract,record):
        self.box=box
        self.ro=Roles(channel,requirement,record)
        self.record=record
        self.req=requirement
        self.category=category
        self.contract=contract
        self.records={}
        self.stages={}
        self.last=''
        self.best=''
        self.located=[]
        self.witnesses={}
        self.archive={}
        self.rounds=[]
        self.scenes=[]
        self.reminded=set()
        self.broken_reminds=0
        self.feedback=set()
        self.epoch=0
        self.started=False
        self.serialized=''
    def test_task(self):return prompt('test','task')
    def initialize(self):return self.ro.initial()
    def system(self):return prompt('test','system')
    def begin(self):
        if self.started:raise RuntimeError('one immutable pre-spec per trajectory')
        self.started=True
        self.H=self.initialize()
        self.record('H0',contract=self.H,requirement_sha=digest(self.req))
        template=(DIR/'task_template.txt').read_text().replace('@@CATEGORY@@',self.category).replace('@@CONTRACT@@',self.contract).replace('@@TEXT@@',self.req)
        return template+'\n\nOPENHANDS ADAPTER\n'+self.test_task()+'\nWriting /tmp/cert.py is sufficient. The adapter takes care of /tmp/eval_output.json. Checks apply equally if the implementation fails the requirement.\n\nIndependent Spec before source inspection\n'+compact(self.H)
    def locate(self,hints,probe):
        if self.located:
            return dict(note='Graph pass completed. Use terminal and the latest ownership evidence.',trial=self.box.tool('probe',probe) if probe.strip() else None)
        idx=self.box.index(self.req,hints[:900])
        cards=idx['candidates']
        test_examples=idx.get('test_examples',[])
        # Keep lexical/call-graph ranking and upward caller links in compact form so Locator sees real ownership paths without bloated JSON.
        slim=[{k:c[k] for k in ('n','id','file','line','signature','callers','called','via') if c.get(k)} for c in cards]
        self.record('retrieval',graph=idx,hints=hints,blind=slim)
        selection=self.ro.ask('locator',LOCATOR,'ownership',contract=public_brief(self.H),candidates=slim)
        picks=[]
        for pick in selection['entries'][:3]:
            short=pick['symbol'].split(':')[-1]
            match=next((c for c in cards if c['id']==pick['symbol']),None) or next((c for c in cards if c['id'].endswith(short)),None)
            if match and str(match['n']) not in picks:picks.append(str(match['n']))
        focus=self.box.focus(' '.join(picks[:2])) if picks else idx['compact']
        custom=self.box.tool('probe',probe) if probe.strip() else ''
        prev=self.located[-1]['probe_result'] if self.located else ''
        plan=self.ro.ask('planner',PLANNER,'contrasts',contract=public_brief(self.H),ownership=selection,
                         evidence=focus,test_examples=test_examples,trial=custom,prior=prev,hints=hints[:850])
        trial=self.box.tool('probe',unfence(plan['probe'])) if plan['probe'].strip() else 'no runnable probe'
        self.record('probe',program=plan['probe'],result=trial,user_probe=probe,user_result=custom)
        if not trial.startswith('rc=0') and len(self.located)==0:
            plan=self.ro.ask('planner',PLANNER,'retry',setup_error=trial)
            trial=self.box.tool('probe',unfence(plan['probe'])) if plan['probe'].strip() else 'no runnable probe'
            self.record('probe_repair',program=plan['probe'],result=trial)
        self.scenes=checklist(self.H,plan,self.scenes)
        result=dict(candidates=idx['compact'],ownership=selection,scenes=self.scenes,
                    test_examples=test_examples,
                    probe_program=plan['probe'],probe_result=trial,additional=custom,
                    caution='Validate the entry in actual code. Reuse real repo fixtures from test_examples where helpful. The probe output is not expected behavior.')
        self.located.append(result)
        self.record('located',number=len(self.located),result=result)
        return result

    def file(self):
        cert=self.box.read_file('/tmp/cert.py')
        try:
            obj=json.loads(self.box.read_file('/tmp/eval_output.json'))
            c,=obj['certificates'].values()
            if isinstance(c['code'],str) and c['code'].strip():
                embedded=c['code']
                changed=digest(embedded)!=self.serialized
                self.serialized=digest(embedded)
                if not cert.strip():return embedded
                if changed and digest(cert)==self.last and digest(embedded) not in self.records:
                    self.box.write_file('/tmp/cert.py',embedded)
                    return embedded
        except Exception:pass
        return cert
    def capture(self,trigger,freeze=None):
        if freeze is None:freeze=(trigger=='challenge')
        src=self.file()
        if not src.strip():return ''
        h=digest(src)
        self.last=h
        if h in self.records:
            if freeze and valid(self.records[h]['run']) and not self.best:
                self.stages['T0']=self.best=h
                self.record('frozen',name='T0',sha=h,entry=self.records[h]['run']['entry'])
            return h
        try:
            tree=ast.parse(src)
            if not {'build_cases','check_case'}<={f.name for f in tree.body if isinstance(f,ast.FunctionDef)}:return ''
        except SyntaxError:return ''
        # The API is the grader's own syntactic validity check. Broken complete attempts are retained too.
        run=self.box.trial(src)
        self.records[h]=dict(source=src,run=run,trigger=trigger)
        self.record('snapshot',sha=h,source=src,run=run,trigger=trigger)
        if freeze and valid(run) and not self.best:
            self.stages['T0']=self.best=h
            self.record('frozen',name='T0',sha=h,entry=run['entry'])
        return h

    def get(self,h):
        r=self.records[h]
        return r['source'],r['run']

    def contrast(self,h):
        src,run=self.get(h)
        entry=signature_of(run)
        retry={}
        previous=self.witnesses.get(entry)
        proposal=previous
        # First ask blind to the original verdict. Only retry a technical compilation/fixture error.
        for attempt in range(1 if previous else 2):
            if proposal is None:
                proposal=self.ro.ask('challenge',CHALLENGE,'contrast',contract=public_brief(self.H),
                    entry=entry,interface=interface(src),**retry)
            try:
                alt=compose(src,proposal)
                other=self.box.trial(alt)
                if other.get('entry')!=run.get('entry') or not valid(other):
                    fault=next((x for x in other.get('rows',[]) if x['v']=='E'),{})
                    raise ValueError(fault.get('exception') or 'Harness invalid or incompatible with this entry')
                # Check portability across original calling conventions. Never feed verdicts to the author of the independent check.
                old_cross=self.box.recheck(src,alt)
                if not valid(old_cross) and not previous and attempt==0:
                    fault=next((x for x in old_cross['rows'] if x['v']=='E'),{})
                    raise ValueError('Original input calling convention not supported. '+str(fault.get('exception',''))+
                                     '. Bind all positional, default and keyword forms according to the signature.')
                self.witnesses[entry]=proposal
                break
            except (ValueError,SyntaxError,TypeError,KeyError) as exc:
                retry={'setup_error':str(exc)[:240]}
                self.record('contrast_error',sha=h,error=retry,attempt=attempt)
                proposal=None
        summary=dict(trial=compact_trial(run))
        if proposal is None:
            summary.update(note='Independent test did not execute. Review coverage and the original requirement directly.')
        else:
            cells=dict(A=run,B=old_cross,C=self.box.recheck(alt,src),D=other)
            report=compare_cells(cells)
            self.record('matrix',sha=h,contrast=alt,proposal=proposal,cells=cells,summary=report,reuse=bool(previous))
            key=proposal['obligation']
            evidence_change=report['disagreements'] or report['delta'].get('new_paths')
            if evidence_change:
                q=dict(obligation=key,check=proposal['discriminator'],differences=report['disagreements'],
                       paths=report['delta'].get('new_paths',[]))
                if q not in self.H.get('refinements',[]):
                    self.H.setdefault('refinements',[]).append(q)
                    self.epoch+=1
                    self.record('refined',sha=h,change=q,epoch=self.epoch)
            summary.update(contrast=proposal,comparison=report,
                legend='A your suite, B your inputs with independent check, C independent inputs with your check, D independent suite. E is incompatible or failed execution. Path novelty and verdict conflicts do not imply correctness.',
                replay={k:compact_trial(cells[k]) for k in 'BCD'},
                next='Use the requirement and actual public behavior to resolve differences. Review what each check ignores, whether the input distinguishes plausible shortcuts, whether the effect is observed and whether either check overconstrains. Revise generally if needed, then call challenge_test again.')
        self.archive[h]=summary
        return summary

    def challenge(self,focus):
        h=self.capture('challenge')
        if h not in self.records:return dict(error='Write a full certificate in /tmp/cert.py first.')
        src,run=self.get(h)
        if not valid(run):
            return dict(error='Invalid execution. Inspect fixture, signature or unexpected behavior. Last executable version retained.',trial=compact_trial(run))
        previous=self.best
        if h==previous and h in self.archive:return dict(self.archive[h],repeat=True)
        if h!=previous and len(self.rounds)>=2:return dict(status='Two revisions already committed.',retained=previous[:12])
        self.record('review_request',sha=h,focus=focus)
        if h not in self.archive:
            try:self.contrast(h)
            except Exception:
                self.record('contrast_error',sha=h,error=traceback.format_exc()[-900:])
                self.archive[h]=dict(trial=compact_trial(run),note='No independent contrast. Inspect coverage and setup directly.')
        summary=self.archive[h]
        if h!=previous:
            n=len(self.rounds)+1
            old_src,old=self.get(previous)
            verdict=dict(adopt=True,delta=deltas(old,run),basis='executable revision chosen by Test')
            if run['entry']==old['entry']:
                replay=self.box.recheck(old_src,src)
                self.record('regression',sha=h,prior=previous,run=replay)
                summary['previous_inputs_new_check']=compact_trial(replay)
            self.stages['U'+str(n)]=h
            self.stages['T'+str(n)]=self.best=h
            step=dict(round=n,previous=previous,candidate=h,kept=h,decision=verdict,H=self.epoch)
            self.rounds.append(step)
            self.record('decision',**step)
        return dict(summary,retained=h[:12],remaining_revisions=2-len(self.rounds))

    def stop_feedback(self):
        # Bounded post-run hook. Continuations use the same agent, thread and step budget.
        requests=[]
        if not self.located and 'location' not in self.reminded:
            requests.append('Use locate_and_probe to check responsibility and contrast inputs.')
            self.reminded.add('location')
        if not self.best:
            if self.last in self.records and valid(self.records[self.last]['run']):
                if ('audit',self.last) not in self.reminded:
                    requests.append('Your /tmp/cert.py is executable. Run challenge_test to freeze and verify it before finishing.')
                    self.reminded.add(('audit',self.last))
            elif self.broken_reminds<2:
                detail=compact_trial(self.records[self.last]['run']) if self.last in self.records else 'missing module'
                requests.append('No executable certificate yet. Repair the failing case or setup error in /tmp/cert.py and run challenge_test. '+clip(compact(detail),1800))
                self.broken_reminds+=1
        elif self.last in self.records and valid(self.records[self.last]['run']) and self.last not in self.archive and len(self.rounds)<2 and ('audit',self.last) not in self.reminded:
            requests.append('Use challenge_test on /tmp/cert.py to check and replay this version before finalizing.')
            self.reminded.add(('audit',self.last))
        elif self.best in self.archive and not self.rounds and 'contrast' not in self.reminded:
            findings=self.archive[self.best].get('comparison',{})
            if findings.get('disagreements'):
                requests.append('Before finishing, resolve the concrete disagreements against the requirement. Keep a justified rejection. Revise if necessary, then review.')
                self.reminded.add('contrast')
        return ' '.join(requests)

    def finalize(self):
        # Fallback if the agent wrote a valid file but never called challenge_test.
        if not self.best:
            for h in reversed(list(self.records)):
                if valid(self.records[h]['run']):
                    self.stages['T0']=self.best=h
                    self.record('frozen',name='T0',sha=h,entry=self.records[h]['run']['entry'])
                    break
        # Always ensure the retained best version receives at least one challenge review even if a later edit broke /tmp/cert.py.
        if self.best and self.best not in self.archive:
            try:
                self.box.write_file('/tmp/cert.py',self.get(self.best)[0])
                self.challenge('unreviewed retained file')
            except Exception:self.record('final_check_error',error=traceback.format_exc()[-1200:])
        # Only a bounded final check, never a new generation. Preserve every candidate, including nonadopted ones.
        if self.best and self.last in self.records and self.last!=self.best and self.last not in self.archive and len(self.rounds)<2:
            if valid(self.records[self.last]['run']):
                try:
                    self.box.write_file('/tmp/cert.py',self.get(self.last)[0])
                    self.challenge('unreviewed last complete file')
                except Exception:self.record('final_check_error',error=traceback.format_exc()[-1200:])
        return self.frozen()
    def frozen(self):
        last=self.best
        self.stages.setdefault('T0',last)
        for i in (1,2):self.stages.setdefault('T'+str(i),self.stages['T'+str(i-1)])
        self.stages['final']=last
        assert self.stages['T2']==last
        all_codes={h:r['source'] for h,r in self.records.items()}
        if not all_codes or not last:all_codes.setdefault(digest(''),'')
        frozen={k:h or digest('') for k,h in self.stages.items()}
        history=list(all_codes)
        return dict(stages=frozen,history=history,codes=all_codes,rounds=self.rounds,H=self.epoch,
            roles=self.ro.counts,locator=len(self.located),challenges=len(self.archive),executable=bool(self.best),
            summaries={h:dict(entry=r['run'].get('entry'),valid=valid(r['run']),outcome=aggregate(r['run'].get('rows',[])),
                            flags=diagnose(r['run'])) for h,r in self.records.items()})
