"""RITE policy for the existing OpenHands tools, bounded by the original step budget."""
import difflib,secrets
from protocol import Protocol,DIR,compose,interface,compact_trial,prompt
from review import DUAL,RITE_SPEC,isolated
from evidence import digest,valid,anchor
from requirement_contract import Contract
from evidence_gate import Bank,additions,decide,usable,match,facts,EXPECT

NEUTRAL="""def check_case(case):
    try:
        target(*case['args'],**case['kwargs'])
    except Exception:
        pass
"""

class Rite(Protocol):
    def configure(self,arm,env):
        assert arm in ('B','C')
        self.arm,self.env=arm,env
        self.builders={}
        self.ready=False

    def test_task(self):
        return prompt('test','task').split('Call challenge_test')[0]+(DIR/'roles/test/rite.txt').read_text()

    def initialize(self):
        if hasattr(self,'invariant'):raise RuntimeError('already frozen')
        initial=anchor(self.req,self.ro.ask('spec',RITE_SPEC,'initial'))
        self.invariant=Contract.freeze(self.req,initial)
        self.bank=Bank(self.invariant)
        self.record('invariant',contract=self.invariant.get(),sha=self.invariant.sha)
        return self.invariant.get()

    def verify(self):
        if digest(self.H)!=self.invariant.sha:raise ValueError('requirement changed')

    def discover(self,h):
        src,run=self.get(h)
        dual=self.ro.ask('challenge',DUAL,'dual',contract=self.invariant.get(),
                         entry=run['entry']+run.get('signature',''),interface=interface(src))
        raw=[]
        for direction in ('allowed','forbidden'):
            idea=dual[direction]
            try:
                if idea['obligation'] not in self.invariant.quotes:raise ValueError('unknown clause')
                alt=compose(src,dict(idea,check_case=NEUTRAL))
                first=self.box.recheck(alt,alt)
                repeat=self.box.recheck(alt,alt)
                self.record('construction',proposal=idea,direction=direction,source=alt,
                            execution=first,repeat=repeat)
                if first.get('error') or len(first['rows'])!=1:raise ValueError('expected one input')
                row=first['rows'][0]
                stable=(usable(row) and not repeat.get('error') and len(repeat['rows'])==1 and
                        usable(repeat['rows'][0]) and match(row)==match(repeat['rows'][0]))
                key=secrets.token_hex(6)
                self.builders[key]=alt
                raw.append(dict(id=key,case=row['args'],observation=facts(row),stable=stable,
                       fingerprint=match(row),source_hash=digest(alt),environment=self.env,
                       provenance=dict(proposal=idea,direction=direction,original=h,entry=run['entry'],
                                       contract=self.invariant.sha)))
            except Exception as exc:
                self.record('construction_failure',direction=direction,error=str(exc)[:350],proposal=idea)
        blinded={w['id']:w['observation'] for w in sorted(raw,key=lambda w:w['id']) if w['stable']}
        answers=isolated(self.ro,'requirement',self.invariant,blinded) if blinded else []
        self.bank.add(raw,answers)
        self.record('evidence',**self.bank.export())
        self.ready=True

    def replay(self,h):
        src,_=self.get(h)
        out={}
        for w in self.bank.entries:
            key=w['id']
            if w['adjudication']['label'] not in EXPECT:continue
            run=self.box.recheck(self.builders[key],src)
            self.record('replay',sha=h,witness=key,execution=run)
            r=run['rows'][0] if len(run.get('rows',[]))==1 else {}
            same=not run.get('error') and usable(r) and w['fingerprint']==match(r)
            out[key]=dict(v=r['v'] if same else 'E',checks=r.get('checks',[]) if same else [])
        return out

    def challenge(self,focus):
        self.verify()
        h=self.capture('challenge')
        if not h:return dict(error='Missing complete module')
        src,run=self.get(h)
        if not valid(run):
            self.record('rejected',sha=h,reason='execution',retained=self.best)
            return dict(error='Invalid execution',trial=compact_trial(run),retained=self.best)
        if h in self.archive:return dict(self.archive[h],retained=self.best)
        old=self.best
        if h!=old and len(self.rounds)>=2:return dict(retained=old,remaining_revisions=0)
        self.record('review_request',sha=h,focus=focus)
        if not self.ready:
            self.discover(old)
            self.baseline=self.replay(old)
        current=self.baseline if h==old else self.replay(h)
        summary=dict(trial=compact_trial(run),witnesses=[dict(id=w['id'],facts=w['observation'],
            judgment=w['adjudication'],outcome=current.get(w['id'])) for w in self.bank.entries])
        if h!=old:
            prior=self.get(old)[0]
            added=additions(prior,src)
            support=isolated(self.ro,'support',self.invariant,dict(module=src,checks=added)) if added else []
            result=decide(self.invariant,self.bank,self.baseline,current,added,support,run)
            self.verify()
            adopted=result['adopt'] if self.arm=='C' else True
            if adopted:self.best=h;self.baseline=current
            n=len(self.rounds)+1
            self.stages['U'+str(n)]=h
            self.stages['T'+str(n)]=self.best
            step=dict(round=n,previous=old,candidate=h,kept=self.best,H=self.invariant.sha,
                      decision=dict(adopt=adopted,arm=self.arm,gate=result))
            self.rounds.append(step)
            self.record('revision_diff',diff=''.join(difflib.unified_diff(prior.splitlines(True),src.splitlines(True))),added=added)
            self.record('decision',**step)
            summary.update(adopted=adopted,review=support)
            if self.arm=='C':summary['reasons']=result['reasons']
            if not adopted:self.box.write_file('/tmp/cert.py',prior)
        self.archive[h]=summary
        return dict(summary,retained=self.best,remaining_revisions=2-len(self.rounds))

    def frozen(self):
        result=super().frozen()
        if hasattr(self,'H'):
            self.verify()
            result.update(contract=self.invariant.sha,bank=self.bank.export(),
                          replay=getattr(self,'baseline',{}),arm=self.arm)
        return result
