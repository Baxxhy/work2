"""Adapter around the frozen base, search and recheck. Runs once per fresh visible container."""
import copy, json, traceback
from contextlib import ExitStack
from pathlib import Path
import engine

FIELDS=('quote','quote_id','condition','obligation','contrast','measure','freedom')

def static_control(initial):
    # A separate Spec session gets the original R and the shared, immutable H0.
    # Evidence and routing still change. No candidate semantic update can enter the
    # next search, the test edit, or the verification pass in this control.
    import duel,pipeline,tasks
    class Static(duel.Triad):
        def init(self):
            assert initial['quote']==self.quotes[initial['quote_id']]
            assert not initial['evidence']
            self.b.calls+=1  # identical logical budget, shared initialization charged once in the job
            self.b.save('shared_init',dict(semantic=initial))
            return copy.deepcopy(initial)

        def decide(self,H,pairs,turn,near):
            assert all(H[k]==initial[k] for k in FIELDS)
            raw_ask=self.b.ask
            def keep(model,data,form,stage):
                assert stage=='spec'
                data=copy.deepcopy(data);form=copy.deepcopy(form)
                if turn==1:
                    data['R']=self.quotes
                    data['task']=tasks.REVIEW.split('For unresolved inputs')[0]+(
                        ' Keep the supplied H fixed. Decide the observations and the next operation only. '
                        'Leave semantic update fields empty. No source code.')
                for key in ('condition','obligation','contrast','measure'):
                    form['properties'][key]['enum']=['']
                return raw_ask(model,data,form,stage)
            try:
                self.b.ask=keep
                updated,votes,flip=super().decide(H,pairs,turn,near)
            finally:
                self.b.ask=raw_ask
            updated.update({k:initial[k] for k in FIELDS})
            return updated,votes,flip
    pipeline.Triad=Static

def work(stage,R,c,put,h,path,contract,prompt,job):
    from agentloop import Tester
    if stage=='base':
        with ExitStack() as stack:
            budget=engine.Budget(path,'D')
            arena=engine.Arena(c,h,put)
            arena.prompt,arena.sid=prompt,job['sid']
            try:
                seed,_=Tester(arena,budget,stack).draft()
            except Exception:
                budget.save('interrupt',dict(trace=traceback.format_exc()[-1400:]))
                raise
            budget.save('end',dict(calls=budget.calls,tokens=budget.tokens))
            return seed,seed,'draft' if seed else 'missing'
    if stage=='fixed':
        static_control(job['initial'])
    if stage=='fixed_r':
        # During evidence restoration only the diagnostic instruction is appended.
        # Prevent an optional re-review from replacing H0 in a corrective test edit.
        import checked
        class CheckStatic(checked.Triad):
            def decide(self,H,*a,**kw):
                updated,verdict,flip=super().decide(H,*a,**kw)
                updated.update({k:job['initial'][k] for k in FIELDS})
                return updated,verdict,flip
        checked.Triad=CheckStatic
    return engine.run(R,c,put,h,path,contract,prompt,job)
