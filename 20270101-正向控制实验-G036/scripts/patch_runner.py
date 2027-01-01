"""Copy the frozen Lite5 runner and apply the G036 online-control patch."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SRC = REPO / "20270101-192012-修复反例选择实验-Lite5" / "scripts"
DST = ROOT / "scripts"
DST.mkdir(exist_ok=True)

for name in ("method.py", "probe.py", "worker.py", "schedule.py", "fleet.py", "test_select.py"):
    shutil.copy2(SRC / name, DST / name)


def replace_once(path, old, new):
    text = path.read_text()
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{path.name}: expected one patch point, found {count}")
    path.write_text(text.replace(old, new))


replace_once(
    DST / "method.py",
    "Include no verdicts or predicted outputs. Use data only, never call target.",
    "Include no verdicts or predicted outputs. If the probe adds o['helper_calls'], treat it as an objective instrumented count of calls to the documented _html_table helper; never infer helper use from returned HTML. Use data only, never call target.",
)

probe = DST/'probe.py'
replace_once(probe, '  initial=safe(case)\n  sig=hashlib.sha256(clean(initial).encode()).hexdigest()', """  obj=case['args'][0] if case['args'] else case['kwargs']['self']
  assert isinstance(obj,ThemeConfig)
  items=list(obj.items())
  initial=clean({'type':type(obj).__name__,'items':items})
  sig=hashlib.sha256(initial.encode()).hexdigest()
  defaults=ThemeConfig()
  initial=dict(changed={k:v for k,v in items if k not in defaults or repr(v)!=repr(defaults[k])},
               removed=[k for k in defaults if k not in obj],size=len(obj),sample=safe(obj))""")
replace_once(probe,'    result=real(*a,**kw)',"""    with measured() as hits:
     result=real(*a,**kw)""")
replace_once(probe,'facts=dict(returned=',"""facts=dict(helper_calls=len(hits),html_sha256=hashlib.sha256(result.encode()).hexdigest() if isinstance(result,str) else None,returned=""")
replace_once(probe,"facts['o']=json.loads(clean(o))","facts['o']=json.loads(clean(o));facts['o']['helper_calls']=len(hits)")
replace_once(probe,'    ev.append(facts)',"""    if data.get('capture'):facts['html']=result
    ev.append(facts)""")
replace_once(probe,"  for k in ['v1','v2']:", """  if data.get('capture'):row['html']=facts.pop('html')
  for k in ['v1','v2']:""")
replace_once(probe,"try:print('DGMATRIX'+json.dumps(run(),default=str,ensure_ascii=False))","""try:
 prior=ThemeConfig._repr_html_,ThemeConfig._html_table,sys.getprofile()
 with implementation(data['inline']):
  rows=run()
 assert prior==(ThemeConfig._repr_html_,ThemeConfig._html_table,sys.getprofile())
 print('DGMATRIX'+json.dumps(rows,default=str,ensure_ascii=False))""")

worker=DST/'worker.py'
replace_once(worker,"A=job['common']['draft']","""A=job['common']['draft']
assert job['case']=='G036' and phase in ('preflight','online','paired','score')
assert hashlib.sha256(A.encode()).hexdigest()==job['draft_hash']""")
replace_once(worker,"  dest='/tmp/dg_'+key+'.py'","""  if phase=='online':data['inline']=True
  dest='/tmp/dg_'+key+'.py'""")
replace_once(worker,"+(S/'probe.py').read_text()", "+(S/'instrument.py').read_text()+'\\n'+(S/'probe.py').read_text()")
replace_once(worker," m.work(p,job,execute)",""" if phase=='online':
  m.work(p,job,execute)
 else:
  from positive_control import run_controls,validate
  pre=phase=='preflight'
  report=run_controls(execute,A,{'A':A} if pre else job['codes'],job.get('proposal',{}),pre)
  m.save(p/(phase+'.json'),report)
  if pre:validate(report)""")
replace_once(worker,'jobs=2','jobs=3')
shutil.copy2(ROOT/'fixtures'/'positive_control.py',DST/'positive_control.py')
schedule=DST/'schedule.py'
names="('worker.py','method.py','probe.py')"
assert schedule.read_text().count(names)==2
schedule.write_text(schedule.read_text().split('def run(phase):')[0].replace(names,"('worker.py','method.py','probe.py','instrument.py','positive_control.py')") + (DST/'stages.txt').read_text())
replace_once(schedule,"if phase.startswith('score'):","if phase!='online':")
for path in DST.glob('*.py'):
    compile(path.read_bytes(),str(path),'exec')
