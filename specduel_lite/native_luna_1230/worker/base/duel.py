"""Restricted tools. Only Spec sees untrusted outcomes without role/side/verdict markers."""
import re
import roles,tasks
from transport import Session,schema
from search import catalog
from evidence import packet,explain_rows
from engine import digest

def numbered(text):
    parts=re.split(r'\n+|(?<=[.!?。！？])\s+',text)
    return {f'S{i}':s for i,s in enumerate((x.strip() for x in parts if x.strip()),1)}

def object_schema(**fields):
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)

class Triad:
    def __init__(self,R,budget,stack):
        self.b=budget;self.R=R;self.quotes=numbered(R)
        self.spec=stack.enter_context(Session(roles.SPEC))
        self.chal=stack.enter_context(Session(roles.CHALLENGE))
    def init(self):
        h=self.b.ask(self.spec,dict(task=tasks.INIT,R=self.quotes),
                     schema('condition','obligation','freedom','question','measure',quote_id=list(self.quotes)),'spec')
        h.update(quote=self.quotes[h['quote_id']],evidence=[])
        return h
    def challenge(self,H,code,base,prev,turn):
        edit=schema('first','last','replacement')
        shape=object_schema(**{k:dict(type='string') for k in ('question','observer','extra')},primary=edit,alternative=edit)
        context=dict(H=H,current=code,effects=explain_rows(base),prior=prev)
        if turn==1:context.update(task=tasks.SEARCH,requirement=self.R,numbered=catalog(base['target']))
        else:context.update(task='Use the updated obligation and measurement request. Resolve the missing premise or find a distinct, unprotected effect. Use the original numbered source. Do not repeat a solved challenge.')
        return self.b.ask(self.chal,context,shape,'challenge')

    def decide(self,H,pairs,turn,question):
        flip=int(digest(self.R+str(turn)),16)%2
        labels=['allowed','forbidden','unknown']
        ids=[r['id'] for r in pairs]
        review=schema('condition','obligation','reason',id=ids or ['none'],quote_id=list(self.quotes),
                      A=labels,B=labels,applicable=['yes','no','unknown'])
        shape=object_schema(**{k:dict(type='string') for k in ('question','condition','obligation','freedom','measure')},
                            quote_id=dict(type='string',enum=list(self.quotes)),reviews=dict(type='array',items=review))
        inp=dict(task=tasks.REVIEW,H=H,question=question,observations=[packet(r,flip) for r in pairs])
        answer=self.b.ask(self.spec,inp,shape,'spec')
        updated={k:answer[k] for k in ('condition','obligation','freedom','question','measure','quote_id')}
        updated.update(quote=self.quotes[updated['quote_id']],evidence=list(H['evidence']))
        judgments=[]
        for r in pairs:
            votes=[v for v in answer['reviews'] if v['id']==r['id']]
            if len(votes)!=1:continue
            v=votes[0]
            if v['applicable']!='yes' or not all(v[k].strip() for k in ('condition','obligation','reason')):continue
            labels=[v['A'],v['B']]
            if 'unknown' in labels:continue
            if flip:labels.reverse()
            fact=dict(id=r['id'],condition=v['condition'],obligation=v['obligation'],quote_id=v['quote_id'],
                      quote=self.quotes[v['quote_id']],reason=v['reason'])
            updated['evidence'].append(fact)
            kind='opposite' if labels[0]!=labels[1] else 'permitted_variation' if labels[0]=='allowed' else 'both_forbidden'
            judgments.append(dict(**fact,kind=kind,index=r['index'],edit=r['edit'],novel=r['novel'],labels=labels,
                                  wants=['P' if z=='allowed' else 'R' for z in labels]))
        return updated,judgments,flip
