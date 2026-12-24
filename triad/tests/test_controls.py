import inspect,unittest
import method,prompts,replay
from test_method import rules,code,good_code,p,grade,run


class Controls(unittest.TestCase):
    def test_frozen_recovery(self):
        a=run(code)
        g=grade(a)
        bad=run(good_code.replace("== case['args'][1]", "== obs['extra']"))
        allowed,why=method.select(a,bad,rules,g)
        self.assertFalse(allowed)
        self.assertTrue(method.retry(why,12))
        self.assertFalse(method.retry(why,4))
        self.assertFalse(method.retry('no demonstrated improvement',30))
        self.assertTrue(method.select(a,run(good_code),rules,g)[0])

    def test_factory_frozen_outside_plan(self):
        a=run(good_code,p[:1])
        b=run(good_code.replace("('x',True)","('z',True)"),p[:1])
        self.assertEqual(len(a['factory']),2)
        self.assertIn('factory',method.select(a,b,rules,grade(a))[1])

    def test_no_hidden_factory_crash(self):
        b=run(good_code.replace("if case", "if case['args'][1]: 1/0\n    if case"),p[:1])
        self.assertTrue(b['errors'])

    def test_frozen_undocumented_failure(self):
        a=run(good_code,p[1:])
        b=run(good_code.replace("if case","if False and case"),p[1:])
        self.assertIn('unexplained',method.select(a,b,rules,grade(a))[1])

    def test_duplicated_witnesses(self):
        r=run(good_code,[dict(p[0],alt=p[0]['good'])]*2)
        self.assertNotIn('p0.alt',r['rows'])
        self.assertEqual(len(method.diagnose(r,rules,grade(r))['contrasts']),1)
        self.assertFalse(method.select(run(good_code,p[:1]),r,rules,grade(r))[0])

    def test_factorization(self):
        plan=[dict(p[0],alt=None,bad={'flag':True,'meta':'blue'})]
        del plan[0]['alt']
        r=run(code,plan)
        self.assertEqual(set(tuple(sorted(row['obs'].items())) for row in r['rows'].values()),
                         {tuple(sorted(dict(flag=f,meta=m).items())) for f in [True,False] for m in ['red','blue']})
        self.assertTrue(method.diagnose(r,rules,grade(r))['leaks'])

    def test_reject_on_nuisance(self):
        a=run(code,[dict(p[0],bad={'flag':True,'meta':'blue'})])
        self.assertFalse(method.diagnose(a,rules,grade(a))['covered'])
        b=run(good_code,[dict(p[0],bad={'flag':True,'meta':'blue'})])
        self.assertTrue(method.diagnose(b,rules,grade(b))['covered'])

    def test_nonfinite_observation(self):
        r=run(good_code.replace("'meta':'blue'","'meta':float('nan')"))
        self.assertTrue(r['errors'])
        self.assertFalse(method.diagnose(r,rules,grade(r))['covered'])

    def test_different_prompt_prefixes(self):
        template='Write '+chr(96)+'/tmp/eval_output.json'+chr(96)+' as soon as X. Do not spend effort covering unrelated functions. R'
        self.assertEqual(prompts.construct(template,rules),prompts.construct(template.replace('as X','as Y'),rules))

    def test_exclusive_calls(self):
        invalid=run(good_code.replace('if case', 'obs2 = _observe(case)\n    if case'))
        self.assertTrue(invalid['errors'])
        self.assertFalse(method.select(run(good_code),invalid,rules,grade(invalid))[0])

    def test_no_unexplained_green(self):
        a=run(good_code)
        b=run(good_code.replace("if case", "if not case"))
        self.assertIn("unexplained",method.select(a,b,rules,{})[1])

    def test_unknown_cannot_prove_coverage(self):
        a=run(good_code)
        g=grade(a)
        for key in g:
            if key.endswith('.bad') or key.endswith('.real'):g[key]['applies']=False
        self.assertFalse(method.diagnose(a,rules,g)['covered'])

    def test_wrong_rule(self):
        a=run(good_code,[dict(p[0],rule='not-a-rule')])
        self.assertFalse(method.diagnose(a,rules,grade(a))['covered'])

    def test_default_entry(self):
        self.assertNotIn('spec_id',inspect.getsource(method))
