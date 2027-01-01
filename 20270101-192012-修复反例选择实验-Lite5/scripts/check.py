import ast,sys,inspect,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
for p in root.glob('*.py'):compile(p.read_text(),str(p),'exec')
def signature(p):return {x.name:ast.dump(x) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
before=signature(Path(sys.argv[1])/'scripts/method.py');after=signature(root/'method.py')
for k in before:
 if k!='work':assert before[k]==after[k],k
import method
assert str(inspect.signature(method.work))=='(p, job, execute)'
assert str(inspect.signature(method.select))=='(rows)'
print('PASS syntax, worker interface, unchanged search, matrix, selection, verification and composition functions')
