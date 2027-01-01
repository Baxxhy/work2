"""Offline diagnostic only. Uses evaluator information. Never use this in generation or report as a method."""
import sys,csv,ast,json
from pathlib import Path
home=Path(__file__).resolve().parent
i=sys.argv[1]
w=home.parent.parent/'specduel_lite/native_full_exact/worker'
sys.path.insert(0,str(w))
sys.argv=['node.py','standalone_sdk']
from node import p,root,harness,save,read,sha
import score
p.OUT=harness.HERE=home/'offline_prefix'/i
r=next(x for x in csv.DictReader(open(home/'checked_prefixes.csv',encoding='utf-8-sig')) if x['candidate']=='1' and x['arm']=='B1' and x['side']=='M' and x['id']==i)
s=r['slot']
old=read(w.parent/'out'/s/'sdk/lock.json')['code']
k=int(r['latest_needed'])
assert old.count('build_cases')==1 and '_original_cases' not in old
new=old.replace('def build_cases(', 'def _original_cases(')+f'''

def build_cases():
    from itertools import islice
    seq = iter(_original_cases())
    try:
        yield from islice(seq,{k})
    finally:
        if hasattr(seq,"close"):
            seq.close()
'''
def check(src):return ast.get_source_segment(src,next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='check_case'))
assert check(old)==check(new)
save(p.OUT/s/'sdk/lock.json',{'code':new})
if not (p.OUT/s/'eval/lock.json').exists():score.grade(s,'eval',{'sdk':sha(new)})
r=read(p.OUT/s/'eval/lock.json')
assert r['sha']=={'sdk':sha(new)}
print(i,k,r['metrics'])
