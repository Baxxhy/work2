"""Use preflight observations only. This deterministic check is not N2."""
import ast,itertools,json
from pathlib import Path
from positive_control import validate
S=Path(__file__).resolve().parent
D=S.parent/'cases'/'G036'
report=json.loads((D/'preflight.json').read_bytes())
validate(report)
req=(D/'requirement.txt').read_text()
quote='The method uses the internal _html_table helper to generate the table rows'
assert quote in req
tree=ast.parse((S/'method.py').read_text())
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('select','verify','matrix')]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'method.py','exec'))
a=report['A']
for mode in ('original','inline'):
 rows=a[mode]
 matrix(rows,{r['id']:r for r in a['repeat' if mode=='inline' else mode]})
 r=rows[-1]
 label='Forbidden' if r['facts']['helper_calls']==0 else 'Allowed'
 r['label']=verify(req,r,label+'|'+quote+'|observed calls '+str(r['facts']['helper_calls']))
 assert r['label']==label
 r['wrong']=r['V0']!=dict(Forbidden='Reject',Allowed='Pass')[label]
 selected=select(rows)
 assert selected==(['xcontrol'] if mode=='inline' else [])
 print(mode,r['V0'],r['V1'],r['facts']['helper_calls'],label,selected)
