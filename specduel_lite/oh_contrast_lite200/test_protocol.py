"""Deterministic end-to-end probes in disposable directories. No inference, no scores."""
import ast,contextlib, json, os, shutil, subprocess, tempfile, sys, unittest, uuid
from pathlib import Path
from protocol import Protocol, compare_cells, interface
from review import anchor
from scope import ROOT, BENCH, read, sha
from evidence import digest, valid
from probe import markers
from launch import snapshot_arms, assign
from cards import index
from report import pairs_p

R='Return exactly twice the input number.'
SRC="""def double(n):
    return n*2
"""
TEST="""from parcel import double as target

def build_cases():
    for n in (2, 5):
        yield {"args": (n,), "kwargs": {}}

def check_case(case):
    val=target(*case["args"], **case["kwargs"])
    assert val>=0
"""
FIXED=TEST.replace("val>=0",'val==case["args"][0]*2')
ROLE=dict(obligations=[dict(quote=R,precondition='number',must='double',observable='result',contrast='different values')],freedom=[])
class Fake:
    def __init__(self):self.data=[]
    def ask(self,role,system,msg,schema,cost):
        x=json.loads(msg);phase=x['phase']
        self.data.append((role,phase,x))
        if role=='spec' and phase=='initial':
            assert set(x)=={'task','phase','requirement'}
            return ROLE
        if role=='locator':return dict(entries=[dict(symbol='double',owns='number',bypass='helper')],route='double',probe='check')
        if role=='planner':
            return dict(scenes=[dict(obligation='O1',stimulus='2 or -1',expect='double')],probe='from parcel import double\nprint(double(2),double(-1))')
        if role=='challenge':
            assert set(x)<={'phase','task','requirement','entry','contract','interface','setup_error'}
            assert 'check_case' not in x['interface']
            return dict(obligation='O1',rival='absolute value',discriminator='negative n',
                build_cases=TEST[TEST.index('def build_cases'):TEST.index('def check_case')].replace('(2, 5)','(-2, 3)'),
                check_case=FIXED[FIXED.index('def check_case'):])
        raise ValueError(role)
class Box:
    def __init__(self,td):
        self.d=Path(td)
        self.root=self.d/'testbed'
        self.root.mkdir()
        (self.root/'parcel.py').write_text(SRC)
        shutil.copy(BENCH/'SC-align/eval_pipeline/factory_oracle_driver.py',self.d/'driver.py')
        for p in ('probe',):
            (self.d/(p+'.py')).write_text((ROOT/(p+'.py')).read_text().replace('/tmp/',str(self.d)+'/').replace('/testbed/',str(self.root)+'/'))
    def read_file(self,p):
        path=self.d/Path(p).name
        return path.read_text() if path.exists() else ''
    def write_file(self,p,v):(self.d/Path(p).name).write_text(v)
    def index(self,req,hints):
        from cards import compact
        data=index(self.root,req,hints)
        return dict(data,compact=compact(data))
    def tool(self,op,value):
        res=subprocess.run([sys.executable,'-B','-c',value],cwd=self.root,text=True,capture_output=True)
        return 'rc=%d\n'%res.returncode+res.stdout+res.stderr
    def focus(self,p):return SRC
    def call(self,name,*args):
        file=self.d/(name+'.py')
        p=subprocess.run([sys.executable,'-B',str(file),*args],cwd=self.root,env=dict(os.environ,PYTHONPATH=str(self.root)),
                         capture_output=True,text=True,check=True)
        return json.loads(p.stdout.split(name.upper()+'_RESULT=')[-1])
    def trial(self,source):
        self.write_file('candidate.py',source)
        return self.call('probe')
    def recheck(self,previous,current):
        self.write_file('prior.py',previous);self.write_file('candidate.py',current)
        return self.call('probe','recheck')
class Offline(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.box=Box(t.name)
        self.events=[]
        self.model=Fake()
        self.engine=Protocol(self.box,self.model,R,'public','args, kwargs',lambda k,**v:self.events.append((k,v)))
        self.engine.begin()
    def submit(self,source):
        self.box.write_file('cert.py',source)
        return self.engine.challenge('')
    def test_matrix_and_deliberate_revision(self):
        a=self.engine.locate('double','')
        self.assertTrue(a['probe_result'].startswith('rc=0'))
        self.assertTrue(a['candidates'])
        r=self.submit(TEST)
        self.assertEqual(r['comparison']['outcomes'],dict(A='PP',B='PP',C='RP',D='PP'))
        self.assertTrue(r['comparison']['complete'])
        self.assertEqual(r['comparison']['disagreements'],[dict(pair='CD',index=0,results='RP')])
        self.assertEqual(self.engine.epoch,1)
        self.assertFalse(self.submit(FIXED)['comparison']['disagreements'])
        self.submit(FIXED.replace('2, 5','2, 5, -3'))
        self.submit(TEST+'# new')
        r=self.engine.finalize()
        self.assertEqual(len(r['rounds']),2)
        self.assertEqual(r['roles']['challenge'],1)
        arms=snapshot_arms(r)
        self.assertEqual(arms['T0'],TEST)
        self.assertEqual(arms['T1'],FIXED)
        self.assertEqual(arms['T2'],arms['final'])
        self.assertIn('-3',arms['final'])
    def test_discovery_without_visible_pass_rule(self):
        (self.box.root/'parcel.py').write_text(SRC.replace('n*2','n*2+1'))
        r=self.submit(TEST)
        self.assertEqual(r['comparison']['outcomes']['B'],'RR')
        self.submit(FIXED)
        self.assertEqual(snapshot_arms(self.engine.finalize())['final'],FIXED)
    def test_relaxation_and_invalid_edit(self):
        self.submit(TEST.replace('val>=0','val==0'))
        self.submit(FIXED)
        r=self.submit(TEST.replace('val>=0','val/0'))
        self.assertIn('error',r)
        self.assertEqual(snapshot_arms(self.engine.finalize())['final'],FIXED)
    def test_calling_convention_retry(self):
        ask=self.model.ask
        def provisional(role,system,msg,schema,cost):
            ans=ask(role,system,msg,schema,cost)
            if role=='challenge' and 'setup_error' not in json.loads(msg):
                ans['check_case']=ans['check_case'].replace('assert val==','if val==10: raise TypeError()\n    assert val==')
            return ans
        self.model.ask=provisional
        out=self.submit(TEST)
        self.assertTrue(out['comparison']['complete'])
        self.assertEqual(self.engine.ro.counts['challenge'],2)
        retry=self.model.data[-1][2]['setup_error']
        self.assertIn('TypeError',retry)
        self.assertNotIn('10',retry)
    def test_global_target_convention(self):
        from protocol import compose
        alt=compose(TEST,dict(build_cases=TEST[TEST.index('def build_cases'):TEST.index('def check_case')],
                              check_case=FIXED[FIXED.index('def check_case'):].replace('(case):','(case,target):')))
        self.assertTrue(valid(self.box.trial(alt)))
    def test_unpaired(self):
        import copy
        run=self.box.trial(FIXED)
        cells={k:copy.deepcopy(run) for k in 'ABCD'}
        cells['B']['rows'][0].update(args='unmatched',v='R')
        cells['D']['rows'][1]['v']='E'
        r=compare_cells(cells)
        self.assertFalse(r['complete'])
        self.assertFalse(r['disagreements'])
    def test_isolation(self):
        self.assertNotIn('val>=0',interface(TEST))
        with self.assertRaises(ValueError):self.engine.ro.ask('spec',{},'initial',source='secret')
        with self.assertRaises(ValueError):self.engine.ro.ask('challenge',{},'contrast',outcome='P')
    def test_missing_and_errors(self):
        self.assertIn('error',self.engine.challenge(''))
        self.assertTrue(self.engine.stop_feedback())
        err=self.submit(TEST.replace('val>=0','val/0'))
        self.assertIn('error',err)
        self.assertFalse(self.engine.frozen()['executable'])
    def test_markers(self):
        checks=markers('np.testing.assert_equal(x,y)\nwith pytest.raises(ValueError):\n    f()\nassert y\n')[0]
        self.assertEqual(checks,{1,2,4})
    def test_pairs(self):
        self.assertEqual(pairs_p([1,-1,0]),1)
        self.assertEqual(pairs_p([1,1,1]),.25)
    def test_noop_hash(self):
        self.submit(TEST);self.submit(TEST)
        self.assertEqual(len(self.engine.records),1)
        self.assertEqual(len(self.engine.rounds),0)
        self.assertEqual(len(self.engine.archive),1)
if __name__=='__main__':unittest.main(verbosity=2)
