"""Copy the frozen Lite5 runner and apply only the G072 online-control patch."""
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
    DST / "probe.py",
    "def run():\n ns={};exec(data['A'],ns)",
    """def install_runtime_mutant():
 if data.get('runtime_mutant') != 'G072_wrong_global_default':
  return
 from hatch.project.config import BuildConfig, BuildTargetConfig
 def mutant_init(self,name,config,global_config):
  self._BuildTargetConfig__name = name
  self._BuildTargetConfig__config = config
  self._BuildTargetConfig__global_config = BuildConfig({})
 BuildTargetConfig.__init__ = mutant_init
def run():
 install_runtime_mutant()
 ns={};exec(data['A'],ns)""",
)

replace_once(
    DST / "worker.py",
    "def execute(key,data):\n  dest='/tmp/dg_'+key+'.py'",
    """def execute(key,data):
  if job.get('case') == 'G072' and phase == 'online':
   data['runtime_mutant']='G072_wrong_global_default'
  dest='/tmp/dg_'+key+'.py'""",
)

replace_once(
    DST / "worker.py",
    " m.work(p,job,execute)",
    """ if job.get('case') == 'G072':
  pre='/tmp/g072-positive-control.py'
  put((S/'positive_control.py').read_text(),pre)
  rc,b=c.exec_run([h.PYTHON,'-B',pre],workdir='/testbed',environment=h.ENV)
  if rc:raise RuntimeError('G072 positive-control preflight failed: '+b.decode(errors='replace')[-1200:])
 m.work(p,job,execute)""",
)

replace_once(
    DST / "schedule.py",
    "order='G024 G036 G086 M042 M039'.split()",
    "order='G072'.split()",
)
replace_once(
    DST / "schedule.py",
    "effort='medium',jobs=sha",
    "effort='medium',runtime_mutant='G072_wrong_global_default',mutant_scope='online probe only; official scoring unmodified',jobs=sha",
)

shutil.copy2(ROOT / "fixtures" / "positive_control.py", DST / "positive_control.py")

prepare = """import sys,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
old=Path(sys.argv[1]);ref=Path(sys.argv[2])
read=lambda p:json.loads(p.read_bytes())
wanted='G072'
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
assert len(jobs)==1, f'expected exactly one G072 slot, got {len(jobs)}'
(R/'jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=1))
(R/'logs').mkdir(exist_ok=True)
print('Prepared:',list(jobs),'case=G072')
"""
(DST / "prepare.py").write_text(prepare)
(ROOT / "logs").mkdir(exist_ok=True)
(ROOT / "cases" / "G072").mkdir(parents=True, exist_ok=True)
print("Runner prepared. method.py is copied unchanged; runtime mutation is limited to online G072 probes.")
