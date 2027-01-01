import unittest
from requirement_contract import Contract
from evidence_gate import Bank,additions,decide
from review import isolated

class GateTest(unittest.TestCase):
    def setUp(self):
        self.c=Contract.freeze('return x',dict(freedom=[],obligations=[dict(quote='return x',must='x')]))
        self.a=dict(quote='return x',obligation='O1',reason='observed x')
        self.b=Bank(self.c)
        self.b.add([dict(id=k,stable=True,fingerprint=k) for k in 'afu'],
                   [dict(self.a,id=k,label=v) for k,v in zip('afu',['Allowed','Forbidden','Unknown'])])
        self.prev={'a':dict(v='P',checks=[2]),'f':dict(v='P',checks=[2])}
        self.new=dict(self.prev,f=dict(v='R',checks=[2]))
    def run_gate(self,after,extra=None):
        return decide(self.c,self.b,self.prev,after,extra or {},[],dict(rows=[dict(v='P',calls=1)]))
    def test_gain(self):
        self.assertTrue(self.run_gate(self.new)['adopt'])
        self.assertFalse(self.run_gate(self.prev)['adopt'])
    def test_regression(self):
        for outcome in 'RE':
            self.assertFalse(self.run_gate(dict(self.new,a=dict(v=outcome,checks=[])))['adopt'])
    def test_wrong_quote(self):
        self.b.add([dict(id='bad',stable=True,fingerprint='b')],[dict(self.a,id='bad',label='Allowed',quote='not quoted')])
        self.assertEqual(len(self.b.export()['unknown_witnesses']),2)
    def test_link(self):
        new=additions('assert x','assert x\nassert x==3\nraise AssertionError()')
        self.assertEqual(len(new),2)
        self.assertFalse(self.run_gate(self.new,new)['adopt'])
    def test_copy(self):
        self.c.get()['obligations'].clear()
        self.assertEqual(self.c.quotes,{'O1':'return x'})
        with self.assertRaises(ValueError):isolated(None,'requirement',self.c,{'r':dict(v='R')})
    def test_conflict(self):
        b=Bank(self.c)
        b.add([dict(id=k,stable=True,fingerprint='same') for k in 'af'],
              [dict(self.a,id=k,label=v) for k,v in zip('af',['Allowed','Forbidden'])])
        self.assertEqual(len(b.export()['unknown_witnesses']),2)
    def test_secondary_exception_not_a_witness(self):
        for label in ['Allowed','Forbidden']:
            for error in ['TypeError','AttributeError']:
                b=Bank(self.c)
                b.add([dict(id='x',stable=True,fingerprint='x',observation={'effect':f"(7, <class '{error}'>)"})],
                      [dict(self.a,id='x',label=label)])
                self.assertEqual(len(b.export()['unknown_witnesses']),1)
