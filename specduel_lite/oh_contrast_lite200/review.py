"""Grounded role requests; no host paths, task IDs, benchmark roles or grade inputs."""
import ast
import json
import re
import time
from pathlib import Path
from evidence import compact, clean, digest, anchor

DIR=Path(__file__).resolve().parent

def prompt(role,mode):
    assert role in ('spec','planner','locator','challenge','test') and mode in ('system','task')
    return (DIR/'roles'/role/(mode+'.txt')).read_text().strip()

def schema(t):
    if isinstance(t,dict):return dict(type='object',additionalProperties=False,properties={k:schema(v) for k,v in t.items()},required=list(t))
    if isinstance(t,list):return dict(type='array',items=schema(t[0]))
    if isinstance(t,tuple):return dict(type='string',enum=list(t))
    return dict(type=t)

S='string'
INITIAL=dict(obligations=[dict(quote=S,precondition=S,must=S,observable=S,contrast=S)],freedom=[S])
LOCATOR=dict(entries=[dict(symbol=S,owns=S,bypass=S)],route=S,probe=S)
PLANNER=dict(scenes=[dict(obligation=S,stimulus=S,expect=S)],probe=S)
CHALLENGE=dict(obligation=S,rival=S,discriminator=S,build_cases=S,check_case=S)

def scoped_schema(form,payload):
    out=schema(form)
    if payload['phase'] in ('contrasts','contrast'):
        ids=[x['id'] for x in payload['contract']['obligations']]
        props=out['properties']
        if payload['phase']=='contrasts':props=props['scenes']['items']['properties']
        props['obligation']['enum']=ids
    return out

class Roles:
    def __init__(self,channel,requirement,record):
        self.channel=channel
        self.requirement=requirement
        self.record=record
        self.counts={}
    def ask(self,role,form,phase,**data):
        if role=='spec' and (phase!='initial' or data):
            raise ValueError('Spec is isolated from the repository')
        if role=='challenge' and set(data)-{'entry','contract','interface','setup_error'}:
            raise ValueError('Original checks and outcomes cannot enter the contrast')
        payload=dict(task=prompt(role,'task'),phase=phase,requirement=self.requirement,**data)
        if phase=='dual':
            payload['task']=(DIR/'roles/challenge/rite.txt').read_text()
        if form is RITE_SPEC:
            payload['task']+=' Include explicitly forbidden and unspecified behavior. Use Unknown without support.'
        for attempt in range(2):
            cost={}
            self.counts[role]=self.counts.get(role,0)+1
            self.record('role_start',role=role,phase=phase,payload=payload)
            try:
                result=self.channel.ask(role,prompt(role,'system'),compact(payload),scoped_schema(form,payload),cost)
                self.record('role_result',role=role,phase=phase,result=result)
                return result
            except Exception as exc:
                self.record('role_error',role=role,phase=phase,error=repr(exc)[:510])
                if attempt:raise
                time.sleep(2)
            finally:
                if cost:self.record('usage',**cost)
    def initial(self):
        initial=anchor(self.requirement,self.ask('spec',INITIAL,'initial'))
        for item in initial['obligations']:
            i=self.requirement.index(item['quote'])
            item['span']=[i,i+len(item['quote'])]
        return initial


RITE_SPEC = dict(obligations=[dict(INITIAL['obligations'][0], forbidden_behavior=S,
                                 unspecified_behavior=S)], freedom=[S])
SCENE = dict(obligation=S,scenario=S,target_behavior=S,expected_observation=S,build_cases=S,observe=S)
DUAL = dict(allowed=SCENE, forbidden=SCENE)
SUPPORT = dict(results=[dict(id=S, obligation=S, quote=S, reason=S,supported='boolean')])

def isolated(roles, role, contract, observations):
    if role == 'requirement':
        # No caller-selected direction, test result, source, expected outcome or slot.
        allowed={'args','out','throws','after','path','calls','effect'}
        if any(set(row)-allowed for row in observations.values()):
            raise ValueError('unblinded observation')
        form, file = {key:dict(obligation=S,quote=S,reason=S,label=('Allowed','Forbidden','Unknown'))
                      for key in observations}, 'audit'
    elif role == 'support':
        form, file = SUPPORT, 'support'
    else:
        raise ValueError(role)
    payload=dict(contract=contract.get(), observations=observations)
    system=(DIR/'roles/spec'/(file+'.txt')).read_text()
    cost={}
    roles.record('role_start',role=role,phase=file,payload=payload)
    roles.counts[role]=roles.counts.get(role,0)+1
    try:
        answer=roles.channel.ask(role,system,compact(payload),schema(form),cost)
        roles.record('role_result',role=role,phase=file,result=answer)
        if role=='requirement':
            return [dict(answer[key],id=key) for key in observations]
        return answer['results']
    finally:
        if cost:roles.record('usage',**cost)
