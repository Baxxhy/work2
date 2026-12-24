import copy, json, unittest, tempfile, subprocess, sys
from pathlib import Path
import method, replay
R = 'A labeled layer must preserve the legend flag. Extra metadata is optional.'
rules = [{'id':'r1','quote':'preserve the legend flag','trigger':'labeled','allow':'copy flag','violate':'flip it','free':'metadata'}]
code = """
def target(label, legend):
    return {'flag': True,'meta':'blue'}
def build_cases():
    yield {'args': ('x',False),'kwargs':{}}
    yield {'args': ('x',True),'kwargs':{}}
def _observe(case):
    return target(*case['args'], **case['kwargs'])
def check_case(case):
    obs = _observe(case)
    if not case['args'][0]:
        assert obs['flag'] == case['args'][1]
    assert obs['meta'] == 'red'
"""
good_code=code.replace("if not case","if case").replace("    assert obs['meta'] == 'red'",'')
p=[{'rule':'r1','index':0,'facts':'label x, flag False',
    'good':{'flag':False,'meta':'red'},'bad':{'flag':True,'meta':'red'},'alt':{'flag':False,'meta':'blue'}},
   {'rule':'r1','index':1,'facts':'label x, flag True',
    'good':{'flag':True,'meta':'red'},'bad':{'flag':False,'meta':'red'}}]
def run(src,plan=p):
    return replay.run(src,plan)
def grade(result):
    return {k:{'label':'allow' if (x['obs']['flag']==(x['index']==1)) else 'violate',
            'applies':True,'reason':'flag equality'} for k,x in result['rows'].items() if x['obs'] is not None}
class Tests(unittest.TestCase):
    def test_grounding(self):
        self.assertEqual(method.ground(R,rules),rules)
        self.assertEqual(method.ground(R,[dict(rules[0],quote="meta must be red")]),[])
    def test_blind(self):
        r=run(code)
        payload,mapping=method.blind(r,42)
        self.assertEqual(set(mapping.values()),set(r['rows']))
        for q in payload:
            self.assertEqual(set(q),{'qid','rule','facts','input','obs'})
        self.assertNotIn('verdict',json.dumps(payload))
        self.assertEqual(method.restore(mapping,{'invented':{'label':'allow'}}),{})
    def test_trigger_missed_and_dual(self):
        r=run(code)
        d=method.diagnose(r,rules,grade(r))
        self.assertIn('p0.bad', d['leaks'])
        self.assertIn('p0.alt',d['false_alarms'])
        self.assertTrue(d['suspect_source'])
        self.assertTrue(d['must_change'])
        self.assertIn('p0.real',d['must_split'])
        self.assertFalse(d['covered'])
        self.assertEqual(d['state'],'dual-risk')
    def test_conservation(self):
        a=run(code);b=run(good_code)
        self.assertTrue(method.select(a,b,rules,grade(a))[0])
        self.assertEqual(method.diagnose(b,rules,grade(b))['covered'],['r1'])
        erased=run(good_code.replace('if case','if not case'))
        self.assertFalse(method.select(b,erased,rules,grade(b))[0])
        self.assertFalse(method.select(a,erased,rules,grade(a))[0])
    def test_bad_exceptions_and_unknown(self):
        err=run(code.replace("assert obs['meta'] == 'red'","assert obs['missing']"))
        self.assertEqual(err['rows']['p0.bad']['verdict'],'error')
        self.assertFalse(method.diagnose(err,rules,grade(err))['covered'])
        b=run(good_code)
        self.assertEqual(method.diagnose(b,rules,{})['state'],'unresolved')
        self.assertFalse(method.select(b,err,rules,grade(b))[0])
    def test_freeze(self):
        a=run(good_code)
        for changed in [run(good_code.replace("('x',False)","('z',False)")),run(good_code,p[:1]),
                        run(good_code.replace("'blue'","'green'"))]:
            self.assertFalse(method.select(a,changed,rules,grade(a))[0])
    def test_skipped_call(self):
        skipped=run(good_code.replace("return target(*case['args'], **case['kwargs'])","return {'flag':True,'meta':'blue'}"))
        self.assertFalse(method.diagnose(skipped,rules,grade(skipped))['covered'])
    def test_missing_rule_and_target(self):
        actual=run(good_code,p+[dict(p[0],index=9)])
        self.assertTrue(actual['errors'])
        self.assertFalse(method.select(run(good_code),actual,rules,grade(actual))[0])
    def test_minimal_support(self):
        self.assertEqual(method.support([{'a','b'},{'b','c'},{'a','c'},{'b'}]),['a','b'])
        d=run(code.replace("if not case", "if case"))
        self.assertEqual(len(d['rows']['p0.real']['fail']),2)
        self.assertEqual(len(d['rows']['p0.real']['hit']),1)
        self.assertEqual(method.diagnose(d,rules,grade(d))['must_split'],[])
    def test_new_coverage(self):
        a=run(good_code,p[:1])
        b=run(good_code,p)
        self.assertFalse(method.select(a,b,rules,grade(a))[0])
        self.assertTrue(method.select(a,b,rules,grade(b))[0])
    def test_subprocess(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'in';b=Path(td)/'out'
            a.write_text(json.dumps({'code':good_code,'probes':p}))
            subprocess.run([sys.executable,replay.__file__,str(a),str(b)],check=True)
            self.assertEqual(json.loads(b.read_text())['rows']['p0.bad']['verdict'],'reject')
if __name__=='__main__':unittest.main()
