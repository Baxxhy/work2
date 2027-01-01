"""No network, no model calls. Exercise actual SDK tool dispatch and continued turns."""
import uuid,tempfile,os
from pathlib import Path
_temp=tempfile.TemporaryDirectory()
os.environ['HOME']=_temp.name
import sys
from scope import BENCH
sys.path[:0]=[str(BENCH),str(BENCH/'SC-align'),str(BENCH/'.bootstrap/FeatureBench')]
from transport import Session
from eval_pipeline.stages.stage3_proof_execution import _factory_oracle_code_error
from featurebench.harness.container import exec_run_with_timeout
from mutation_pipeline.docker_runner import MutationDockerRunner
from oh_engine import run,TerminalExecutor
from bridge import schema_for,text_of
class Box:
    data={}
    def run(self,args,timeout):
        key=args[-1]
        return (0,self.data[key]) if key in self.data else (1,'')
    def write_file(self,k,v):self.data[k]=v
class Logic:
    box=Box()
    log=[]
    def record(self,*p,**kw):
        self.log.append((p[0],kw))
    def system(self):return "OFFLINE_TEST"
    def begin(self):return "test"
    def locate(self,*x):return {'planned':'yes'}
    def challenge(self,*x):return {'review':'ok'}
    def capture(self,*x):pass
    def stop_feedback(self):
        return 'Check again' if not any(a=='stop' for a,b in self.log) else ''
    def finalize(self):return 'done'
class Dummy:
    def __init__(self,*a):
        self.steps=0;self.cost={};self.inferences=0;self.last=''
    def decision(self,msgs,tools):
        print('Step',self.steps,[(m.role,m.tool_call_id,text_of(m)[:75]) for m in msgs[-2:]],flush=True)
        if self.steps==0:
            defs=[schema_for(t) for t in tools]
            print([d['name'] for d in defs])
            tracker=next(d for d in defs if d['name']=='oh_task_tracker')
            fields=tracker['inputSchema']['properties']['task_list']['items']
            assert set(fields['required'])<=fields['properties'].keys() and 'title' in fields['properties']
            assert any('OFFLINE_TEST' in text_of(m) for m in msgs)
        if self.steps in (1,2,3,4,5,6,7,9):
            assert any(m.role=='tool' and m.tool_call_id==self.last and text_of(m) for m in msgs)
        if self.steps==3:assert 'persist-ok' in text_of(msgs[-1])
        self.steps+=1
        self.last=uuid.uuid4().hex
        return (*[('task_tracker',{'command':'plan','task_list':[{'title':'check state','status':'in_progress'}]}),('terminal',{'command':'x=persist-ok'}),
            ('terminal',{'command':'echo $x'}),('file_editor',{'command':'create','path':'/tmp/cert.py','file_text':'alpha'}),
            ('file_editor',{'command':'str_replace','path':'/tmp/cert.py','old_str':'alpha','new_str':'beta'}),
            ('locate_and_probe',{'hints':'test'}),('challenge_test',{}),('finish',{'message':'done'}),
            ('challenge_test',{}),('finish',{'message':'done'})][self.steps-1],self.last)
    def close(self):pass
    def finish(self):pass
if __name__=='__main__':
    logic=Logic()
    assert run(logic,Dummy,lambda tmp,_:TerminalExecutor(working_dir=tmp,terminal_type='subprocess',shell_path='/bin/bash'))=='done'
    print('events',[(a,b.get('tool')) for a,b in logic.log if b.get('tool')])
    assert any(b.get('event')=='ObservationEvent' and b.get('tool')=='locate_and_probe' for a,b in logic.log)
    assert logic.box.data['/tmp/cert.py'].strip()=='beta'
    assert sum(a=='stop' for a,b in logic.log)==2
    print('OPENHANDS OFFLINE PASS')
