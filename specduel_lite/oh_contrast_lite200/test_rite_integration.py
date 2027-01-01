"""Two real probe processes per construction; no model/network required."""
import json,tempfile,unittest
from rite import Rite
from test_protocol import Box,R,TEST,FIXED,ROLE

class Replies:
    def ask(self,role,system,msg,schema,cost):
        payload=json.loads(msg)
        if role=='spec':return ROLE
        if role=='challenge':
            return {name:dict(obligation='O1',scenario=str(n),target_behavior='double',observe='def observe(case,result,error): return result',
                         expected_observation='2n',build_cases="def build_cases():\n yield {'args':("+str(n)+",),'kwargs':{}}")
                    for name,n in [('allowed',2),('forbidden',3)]}
        data=payload['observations']
        if role=='support':
            return dict(results=[dict(id=k,quote=R,obligation='O1',reason='double',supported=True)
                                 for k in data['checks']])
        assert role=='requirement' and set(payload)=={'contract','observations'}
        assert all('v' not in row and 'direction' not in row for row in data.values())
        assert all(x['effect']=='4' for x in data.values())
        return {k:dict(quote=R,obligation='O1',reason='actual product',
                 label='Allowed' if '(2,)' in row['args'] and row['out']==['4'] else 'Forbidden') for k,row in data.items()}

class Control(unittest.TestCase):
    def test_real_replay(self):
        with tempfile.TemporaryDirectory() as d:
            box=Box(d)
            (box.root/'parcel.py').write_text('def double(n):return 4\n')
            engine=Rite(box,Replies(),R,'public','args',lambda *a,**kw:None)
            engine.configure('C',dict(network='none'))
            engine.begin()
            def submit(src):
                box.write_file('cert.py',src)
                return engine.challenge('')
            submit(TEST)
            self.assertEqual(len(engine.bank.export()['allowed_witnesses']),1)
            self.assertEqual(len(engine.bank.export()['forbidden_witnesses']),1)
            self.assertTrue(submit(FIXED)['adopted'])
            before=engine.best
            self.assertFalse(submit(TEST.replace('>=0','==4'))['adopted'])
            self.assertEqual(engine.finalize()['stages']['T2'],before)
            self.assertEqual(box.read_file('cert.py'),FIXED)
            engine.H['freedom'].append('unexpected')
            with self.assertRaises(ValueError):engine.frozen()
