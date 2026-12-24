import json
import unittest

from observe import run
from policy import apply, gaps, gate, judgments, proposals, quote_in, fingerprint, setup_failure
from agent import action, public_prompt

BASIC = """from posixpath import basename as target
def build_cases():
    yield {'args': ('a/x',),'kwargs':{}}
def check_case(case):
    y=target(*case['args'],**case['kwargs'])
    assert y
"""
PROBE = dict(anchor=0,factory="def build_cases(): yield {'args': ('a/y',), 'kwargs':{}}",
             necessary="y == args[0][-1]")
RIGHT = BASIC.replace('assert y',"assert y == case['args'][0][-1]")


class Diagnostics(unittest.TestCase):
    def test_opaque_state(self):
        code = """from builtins import vars as target
class T:
    def __init__(self,value):
        self.value = value
def build_cases():
    yield dict(args=(T(1),),kwargs={})
    yield dict(args=(T(2),),kwargs={})
def check_case(case):
    assert target(*case['args'],**case['kwargs'])
"""
        before=run(code)
        self.assertEqual(fingerprint(before['n0']),fingerprint(before['n1']))
        after=run(code,detail=True)
        self.assertNotEqual(fingerprint(after['n0']),fingerprint(after['n1']))

    def test_setup_must_be_native(self):
        rows=run(BASIC.replace("yield {","raise ValueError('not ready')\n    yield {").replace(
            'def build_cases(): raise','def build_cases():\n    raise'))
        self.assertFalse(setup_failure(rows,'native complete 1'))
        self.assertTrue(setup_failure(rows,'in build_cases\nValueError: not ready'))

    def test_reverse(self):
        a = run(BASIC,probes=[PROBE])
        self.assertTrue(a['p0']['fact'])
        self.assertFalse(a['r0']['fact'])
        self.assertEqual(a['r0']['state'],'pass')
        self.assertEqual(a['p0']['calls'],[dict(y="'y'")])
        self.assertTrue(a['r0']['offline'])
        b = run(RIGHT,BASIC,[PROBE],True)
        labels = {'r0':dict(label='VIOLATED')}
        self.assertEqual(gaps(a,labels),{'r0':'false_accept'})
        self.assertEqual(gaps(b,labels),{})
        self.assertEqual(gate(a,b,labels,dict(safe=True,r0=dict(same_violation=True)))[1:],([],['r0']))

    def test_false_acceptance_veto(self):
        a = run(RIGHT,probes=[PROBE])
        b = run(BASIC,RIGHT,[PROBE],True)
        self.assertIn('r0 counterexample',gate(a,b,{'r0':dict(label='VIOLATED')},{'safe':True})[1])

    def test_false_rejection_and_skip(self):
        initial = BASIC.replace('assert y','assert not y')
        a = run(initial)
        b = run(BASIC,initial,previous=True)
        labels = {'n0':dict(label='SUPPORTED')}
        self.assertEqual(gate(a,b,labels,{'safe':True})[1:],([],['n0']))
        c = run(BASIC.replace('assert y','return'),initial,previous=True)
        self.assertEqual(gate(a,c,{},dict(safe=True))[0]['n0']['change'],'fail->skip')
        self.assertTrue(gate(a,c,{},dict(safe=True))[1])

    def test_different_failure(self):
        src = RIGHT.replace("[-1]","[0]")
        a = run(src)
        b = run(BASIC.replace('assert y','assert False'),src,previous=True)
        self.assertTrue(gate(a,b,{},dict(safe=True))[1])

    def test_low_risk_renaming(self):
        a = run(BASIC)
        b = run(BASIC.replace('y=', 'value=').replace('assert y','assert value'),BASIC,previous=True)
        self.assertFalse(gate(a,b,{},dict(safe=True))[1])

    def test_exception_and_freshness(self):
        code = """from json import loads as target
shared=['?', '1']
def build_cases():
    for s in shared:
        yield dict(args=(s,),kwargs={})
def check_case(case):
    shared.clear()
    y=target(*case['args'],**case['kwargs'])
    assert y==1
"""
        a = run(code)
        self.assertEqual(a['n0']['state'],'error')
        self.assertEqual(a['n1']['state'],'pass')

    def test_method_assertion(self):
        code=BASIC.replace('assert y', 'from unittest.mock import Mock\n    m = Mock()\n    m(y)\n    m.assert_called_once_with(y)')
        r=run(code)['n0']
        self.assertEqual(r['state'],'pass')
        self.assertIn('assert_called_once_with',str(r['checks']))

    def test_no_reverse_mutable(self):
        m = BASIC.replace('assert y','assert y').replace('from posixpath import basename as target','from shlex import split as target')
        self.assertEqual(run(m,probes=[PROBE])['r0']['state'],'unsupported')

    def test_multicall(self):
        x = BASIC.replace('assert y',"assert y==target(*case['args'],**case['kwargs'])")
        r=run(x,probes=[PROBE])
        self.assertEqual(len(r['n0']['calls']),2)
        self.assertEqual(r['r0']['state'],'unsupported')

    def test_rejection_provenance(self):
        labels = dict(n0=dict(label='SUPPORTED',reason='test',quote='absent',in_contract=True))
        self.assertFalse(judgments(json.dumps(labels),run(BASIC),'hello'))
        self.assertTrue(quote_in('hello','this is hello'))
        self.assertFalse(quote_in('  ',' '))
        self.assertEqual(proposals(json.dumps([dict(PROBE,quote='hello')]*2),'hello'),[dict(PROBE,quote='hello')])

    def test_input(self):
        self.assertEqual(action('TEST\nprint(2)'),('TEST','print(2)'))
        self.assertEqual(apply(BASIC,'{}')[0],BASIC)
        prefix = 'Write '+chr(96)+'/tmp/eval_output.json'+chr(96)+' as soon'
        self.assertNotIn('secret',public_prompt(prefix+' secret Do not spend effort covering unrelated functions'))
