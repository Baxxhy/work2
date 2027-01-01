"""The developer sees test and source. Spec has an independent, source-free conversation."""
import re
import roles,tasks
from transport import Session,schema
from search import catalog
from evidence import packet,explain_rows,snippet
from agentloop import raw
from engine import digest,valid

def numbered(text):
    parts=re.split(r'\n+|(?<=[.!?。！？])\s+',text)
    return {f'S{i}':s for i,s in enumerate((x.strip() for x in parts if x.strip()),1)}

def object_schema(**fields):
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)

class Triad:
    def __init__(self,R,budget,stack,tester):
        self.b=budget;self.R=R;self.quotes=numbered(R)
        self.spec=stack.enter_context(Session(roles.SPEC))
        self.tester=tester
        self.last=None
    def init(self):
        h=self.b.ask(self.spec,dict(task=tasks.INIT,R=self.quotes),
                     schema('condition','obligation','contrast','measure','freedom',quote_id=list(self.quotes)),'spec')
        h.update(quote=self.quotes[h['quote_id']],evidence=[],route='initial')
        return h
    def rebind(self,arena,code,run,H):
        from routes import choices
        ranked=choices(arena,run,self.R)
        if not ranked:return code,run,dict(status='no alternatives')
        msg=dict(task=tasks.ENTRY,R=self.R,H=H,current=code,options=ranked,
                 error=snippet(run['rows'][0].get('trace',''),380))
        answer=self.tester.ask(msg,schema('value',action=['module','keep']))
        candidate=raw(answer['value'])
        if answer['action']=='module' and candidate and candidate!=code:
            r=arena.replay(candidate)
            if valid(r) and r['target']['file'] and any(row['calls'] and any('returns' in x for x in row['out']) for row in r['rows']):
                return candidate,r,dict(status='pending',entry=r['target']['qualname'])
        return code,run,dict(status='unchanged')
    def challenge(self,H,code,base,prev,turn):
        info=base['target']; lines=catalog(info)
        loc=schema('replacement',first=['']+list(lines),last=['']+list(lines))
        shape=object_schema(**{k:dict(type='string') for k in ('stimuli_body','premise_body','effect_body')},primary=loc,alternative=loc)
        context=dict(H={k:v for k,v in H.items() if k!='evidence'},prior=prev)
        if turn==1:
            counts=[r['lines'] for r in base['rows']]
            marked={k:sum((int(k)+info['start_line']-1) in lineset for lineset in counts) for k in lines}
            context.update(task=tasks.SEARCH,requirement=self.R,current=code,entry=info['qualname'],
                           numbered=lines,hit_counts=marked,effects=explain_rows(base))
        else:
            context.update(task=tasks.NEXT)
            if code!=self.last:context.update(current=code)
        self.last=code
        return self.b.ask(self.tester.model,context,shape,'challenge')

    def decide(self,H,pairs,turn,near,restore=False):
        flip=int(digest(self.R+str(turn)),16)%2
        labels=['allowed','forbidden','unknown']
        ids=[r['id'] for r in pairs]
        review=schema('reason',id=ids or ['none'],quote_id=list(self.quotes),
                      A=labels,B=labels,applicable=['yes','no','unknown'])
        shape=object_schema(**{k:dict(type='string') for k in ('condition','obligation','contrast','measure')},
                            next_step=dict(type='string',enum=['stimulus','observation','alternative','stop']),
                            reviews=dict(type='array',items=review))
        inp=dict(task=tasks.REVIEW if turn==1 else 'Judge the same obligation using the new evidence. Same rules.',
                 H={k:v for k,v in H.items() if k!='evidence'},observations=[packet(r,flip) for r in pairs],unpaired_inputs=near)
        if restore:inp.update(task=tasks.REVIEW+' The input_calls records are directly traced in the target during real test execution, in chronological order. Use them only for protocols expressly constrained by the quote. Judge just the measured requirement and distinguish the independent premise probe.',R=self.quotes)
        answer=self.b.ask(self.spec,inp,shape,'spec')
        updated={**H,**{k:answer[k] for k in ('condition','obligation','contrast','measure')}}
        updated.update(evidence=list(H['evidence']),route=answer['next_step'])
        judgments=[]
        for r in pairs:
            votes=[v for v in answer['reviews'] if v['id']==r['id']]
            if len(votes)!=1:continue
            v=votes[0]
            if v['applicable']!='yes' or not v['reason'].strip():continue
            labels=[v['A'],v['B']]
            if 'unknown' in labels:continue
            if flip:labels.reverse()
            fact=dict(id=r['id'],quote_id=v['quote_id'],quote=self.quotes[v['quote_id']],reason=v['reason'])
            updated['evidence'].append(fact)
            kind='opposite' if labels[0]!=labels[1] else 'permitted_variation' if labels[0]=='allowed' else 'both_forbidden'
            judgments.append(dict(**fact,kind=kind,index=r['index'],edit=r['edit'],novel=r['novel'],labels=labels,
                                  wants=['P' if z=='allowed' else 'R' for z in labels]))
        return updated,judgments,flip
