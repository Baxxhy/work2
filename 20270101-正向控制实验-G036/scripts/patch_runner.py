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

replace_once(
    DST / "probe.py",
    "def run():\n ns={};exec(data['A'],ns)",
    """def install_runtime_mutant():
 if data.get('runtime_mutant') != 'G036_inline_html':
  return
 from seaborn._core.plot import ThemeConfig
 def inline_without_helper(self):
  rows=[f"<tr><td>{key}:</td><td style='text-align:left'>{value!r}</td></tr>" for key,value in self.items()]
  return "<div style='height: 300px'>\\n<div style='border-style: inset; border-width: 2px'>\\n<table>\\n" + "\\n".join(rows) + "\\n</table>\\n</div>\\n</div>"
 ThemeConfig._repr_html_ = inline_without_helper
def run():
 install_runtime_mutant()
 ns={};exec(data['A'],ns)""",
)

replace_once(
    DST / "probe.py",
    "  inspect.signature(real).bind(*case['args'],**case['kwargs'])\n  initial=safe(case)",
    """  inspect.signature(real).bind(*case['args'],**case['kwargs'])
  helper_obj = case['args'][0] if data.get('runtime_mutant') == 'G036_inline_html' and case['args'] else None
  helper_original = None
  helper_calls = []
  if helper_obj is not None and hasattr(helper_obj, '_html_table'):
   helper_original = helper_obj._html_table
   def tracked_helper(*args, **kwargs):
    helper_calls.append(1)
    return helper_original(*args, **kwargs)
   helper_obj._html_table = tracked_helper
  initial=safe(case)""",
)

replace_once(
    DST / "probe.py",
    "  finally:\n   warnings._showwarnmsg=base;scope['target']=real\n  row=dict(id=label,key=sig,initial=clean(initial)[:600],V0=verdict,detail=detail,calls=len(ev))\n  if len(ev)!=1:return row\n  facts=ev[0];row['facts']=facts",
    """  finally:
   if helper_original is not None:
    helper_obj._html_table=helper_original
   warnings._showwarnmsg=base;scope['target']=real
  row=dict(id=label,key=sig,initial=clean(initial)[:600],V0=verdict,detail=detail,calls=len(ev))
  if len(ev)!=1:return row
  facts=ev[0]
  if helper_original is not None and isinstance(facts.get('o'),dict):
   facts['o']['helper_calls']=len(helper_calls)
  row['facts']=facts""",
)

replace_once(
    DST / "worker.py",
    "def execute(key,data):\n  dest='/tmp/dg_'+key+'.py'",
    """def execute(key,data):
  if job.get('case') == 'G036' and phase == 'online':
   data['runtime_mutant']='G036_inline_html'
  dest='/tmp/dg_'+key+'.py'""",
)

replace_once(
    DST / "worker.py",
    " m.work(p,job,execute)",
    """ if job.get('case') == 'G036':
  pre='/tmp/g036-positive-control.py'
  put((S/'positive_control.py').read_text(),pre)
  rc,b=c.exec_run([h.PYTHON,'-B',pre],workdir='/testbed',environment=h.ENV)
  if rc:raise RuntimeError('G036 positive-control preflight failed: '+b.decode(errors='replace')[-1200:])
  (p/'positive-control-preflight.log').write_text(b.decode(errors='replace'))
 m.work(p,job,execute)""",
)

replace_once(
    DST / "schedule.py",
    "for n in ('worker.py','method.py','probe.py'):t.add(scripts/n,arcname=n)",
    "for n in ('worker.py','method.py','probe.py','positive_control.py'):t.add(scripts/n,arcname=n)",
)
replace_once(
    DST / "schedule.py",
    "for n in ('worker.py','method.py','probe.py'):assert sha((scripts/n).read_bytes()) in out",
    "for n in ('worker.py','method.py','probe.py','positive_control.py'):assert sha((scripts/n).read_bytes()) in out",
)
replace_once(
    DST / "schedule.py",
    "order='G024 G036 G086 M042 M039'.split()",
    "order='G036'.split()",
)
replace_once(
    DST / "schedule.py",
    "effort='medium',jobs=sha",
    "effort='medium',runtime_mutant='G036_inline_html',mutant_scope='online probe only; official scoring unmodified',jobs=sha",
)

shutil.copy2(ROOT / "fixtures" / "positive_control.py", DST / "positive_control.py")

prepare = """import sys,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
old=Path(sys.argv[1]);ref=Path(sys.argv[2])
read=lambda p:json.loads(p.read_bytes())
wanted='G036'
jobs={}
for slot,v in read(old/'jobs.json').items():
 if v['case']!=wanted:continue
 case=ref/'cases'/wanted
 src=(case/'A.py').read_bytes()
 assert src==v['common']['draft'].encode()
 assert hashlib.sha256(src).hexdigest()==read(ref/'frozen.json')[slot]['A']
 req=(case/'requirement.txt').read_text()
 assert req==v['common']['requirement']
 jobs[slot]={k:v[k] for k in ('case','common','iid','sid')}
 scores=read(case/'scores.json')
 (R/'cases'/wanted/'baseline.json').write_text(json.dumps(scores['A'],ensure_ascii=False,indent=1))
 (R/'cases'/wanted/'A.py').write_bytes(src)
 (R/'cases'/wanted/'requirement.txt').write_text(req)
assert len(jobs)==1, f'expected exactly one G036 slot, got {len(jobs)}'
(R/'jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=1))
(R/'logs').mkdir(exist_ok=True)
print('Prepared:',list(jobs),'case=G036')
"""
(DST / "prepare.py").write_text(prepare)
(ROOT / "logs").mkdir(exist_ok=True)
(ROOT / "cases" / "G036").mkdir(parents=True, exist_ok=True)
print("Runner prepared. select() is copied unchanged; only the G036 observation prompt and online probe are extended.")
