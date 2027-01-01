"""Run only in preflight and post-freeze diagnostics, never in blind inference."""
import hashlib
import json

def run_controls(execute, draft, codes, proposal, preflight):
    fixture = """def make():
 obj=ThemeConfig()
 obj['axes.facecolor']='#123456'
 return {'args':(obj,), 'kwargs':{}}
"""
    if preflight:
        proposal = dict(observe="def observe(*a): return {'helper_calls':999}",
                        v1="def v1(o): return o['helper_calls']>0")
    proposal = dict(proposal, xcontrol=fixture)
    report = {}
    for arm, code in codes.items():
        variants = report[arm] = {}
        for mode in ('original','inline','repeat') if preflight else ('original','inline'):
            rows = execute(arm+mode, dict(A=draft, final='' if arm=='A' else code,
                old=True, own=arm!='A', proposal=proposal,
                ids=[k for k in proposal if k.startswith('x')],
                inline=mode!='original', capture=preflight))
            variants[mode] = rows
    return report

def validate(report):
    a = report['A']
    original, inline = a['original'], a['inline']
    assert inline == a['repeat']
    assert [r['id'] for r in original] == [r['id'] for r in inline] == ['a0','xcontrol']
    assert original[0]['key'] != original[1]['key']
    for x,y in zip(original,inline):
        assert x['key']==y['key']
        for r in x,y:
            assert r['V0']=='Pass' and r['calls']==1 and r['facts']['exception'] is None
            assert r['facts']['helper_calls']==r['facts']['o']['helper_calls']
            assert hashlib.sha256(r['html'].encode()).hexdigest()==r['facts']['html_sha256']
        assert x['facts']['helper_calls']>0 and y['facts']['helper_calls']==0
        assert x['V1']=='Pass' and y['V1']=='Reject'
        assert x['html'].encode()==y['html'].encode()
