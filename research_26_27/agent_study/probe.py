import json,sys,ast,difflib
from pathlib import Path
home=Path(__file__).resolve().parent
i=sys.argv[1]
arm={'147':'B5','168':'B1','219':'B5','265':'B4'}[i]
w=home.parent.parent/'specduel_lite'/('native_full_exact' if arm=='B1' else 'native_history_238')/'worker'
sys.path.insert(0,str(w))
sys.argv=['node.py','standalone_sdk']
from node import p,root,harness,save,read,sha
import score
p.OUT=harness.HERE=home/'replay'/i
x=next(x for x in read(home/'cases.json') if x['id']==i and x['arm']==arm)
s=x['slot'];old=x['code']
if i=='265':new=old.replace(', float("nan")','')
if i=='219':new=old.replace('        _ = instance.envs\n','')
if i=='168':new=''.join(l for l in old.splitlines(True) if 'pa.struct([])' not in l)
if i=='147':
 lines=old.splitlines(True)
 new=''.join(l for l in lines if not ('yield ' in l and any("'kwargs': {'"+k+"':" in l for k in ['on','left_on','right_on','left_index','right_index'])))
assert old!=new and old.split('def check_case')[1]==new.split('def check_case')[1]
ast.parse(new)
(home/f'{i}.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=arm,tofile='input_only')))
file=p.OUT/s/'sdk/lock.json'
save(file,{'code':new})
if not (p.OUT/s/'eval/lock.json').exists():score.grade(s,'eval',{'sdk':sha(new)})
r=read(p.OUT/s/'eval/lock.json')
assert r['sha']=={'sdk':sha(new)}
print(i,arm,r['metrics'])
