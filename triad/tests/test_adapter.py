"""Integration unit tests, including the frozen retry path. No network, Docker or model needed."""
import contextlib,importlib.util,json,os,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
from test_method import grade,run,good_code,p,code,rules,R

def load_test_adapter():
    fake=types.ModuleType('stubs')
    fake.CodexAdapter=object
    fake.copy_to_container=None
    fake.BaselineResult=fake.SpecCertificate=types.SimpleNamespace
    location=Path(__file__).resolve().parents[1]/'triad_adapter.py'
    spec=importlib.util.spec_from_file_location('adapter_under_test',location)
    obj=importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules,{k:fake for k in ('eval_pipeline.adapters.codex','featurebench.harness.container','eval_pipeline.models')}):
        spec.loader.exec_module(obj)
    return obj

class Integration(unittest.TestCase):
    def test_blind_discard(self):
        a=load_test_adapter()
        text=json.dumps(dict(type='item.completed',item=dict(type='agent_message',text='[1]')))
        tool=json.dumps(dict(type='item.started',item=dict(type='command_execution')))
        self.assertEqual(a.message(text),[1])
        self.assertIsNone(a.message(tool+'\n'+text))

    def test_feedback(self):
        a=load_test_adapter()
        class Fake:
            def __init__(self,*args):
                self.left=80
                self.attempts=[]
            def ask(self,phase,*rest):
                self.left-=2
                return rules
            def capture(self,phase,*args):
                broken=good_code.replace("== case['args'][1]", "== obs['extra']")
                src={'02':code,'04':broken,'06':good_code}[phase]
                return types.SimpleNamespace(code=src),p
            def replay(self,name,src,plan):return run(src,plan)
            def grade(self,name,text,contract,rules,report,skip):
                return {k:v for k,v in grade(report).items() if k not in skip}
        a.Session=Fake
        a.native_client=lambda *args:contextlib.nullcontext('offline')
        c=types.SimpleNamespace(reload=lambda:None,attrs={'HostConfig':{'NetworkMode':'none'}},
                                image=types.SimpleNamespace(id='test'))
        t=types.SimpleNamespace(instance_id='repo',surviving_specs=[types.SimpleNamespace(spec_id='demo',spec={'text':R},case_contract='')])
        agent=a.NativeCodex()
        agent.model='test';agent.name='test';agent.tool_version='0'
        agent._cost_from_stream=lambda x:{}
        agent._detect_llm_errors=lambda x:[]
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,SPEC_INTERFACE_AUDIT=td):
            record=agent.run(c,t,'Do not spend effort covering unrelated functions.',100)
            audit=Path(td)/'repo_demo'
            self.assertEqual(record.certificates['demo'].code,good_code)
            self.assertFalse(json.loads((audit/'05-choice.json').read_text())['use'])
            self.assertTrue(json.loads((audit/'07-choice.json').read_text())['use'])
