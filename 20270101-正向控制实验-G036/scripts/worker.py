import sys,os,json,types,time,hashlib,traceback,gzip,base64,shutil,subprocess
from pathlib import Path
W=Path(os.environ['W'])
R=Path(os.environ['ROOTDG'])
S=Path(__file__).resolve().parent
phase,s=sys.argv[1:]
D=R/s
p=D/'evidence'
p.mkdir(exist_ok=True,parents=True)
def emit():
 files={q.name:q.read_text() for q in p.iterdir() if q.is_file() and not q.name.endswith('.partial')}
 print('DGDATA '+base64.b64encode(gzip.compress(json.dumps(files).encode())).decode(),flush=True)
def read(q):return json.loads(q.read_bytes())
job=json.load(sys.stdin)
A=job['common']['draft']
assert job['case']=='G036' and phase in ('preflight','online','paired','score')
assert hashlib.sha256(A.encode()).hexdigest()==job['draft_hash']
assert subprocess.check_output(['codex','--version'],text=True).strip()=='codex-cli 0.167.2'
for name,txt in job.pop('resume',{}).items():
 assert Path(name).name==name
 if not (p/name).exists():(p/name).write_text(txt)
sys.path.insert(0,str(W))
import harness as h,ram,docker
def offline(*a,**kw):raise RuntimeError('no pull')
docker.api.client.APIClient.pull=docker.models.images.ImageCollection.pull=offline
h.HERE=D
row=h.dispatch[s]
assert (row['iid'],row['sid'],row['requirement'])==(job['iid'],job['sid'],job['common']['requirement'])
img,iid=read(W/'images.json')[row['iid']]
worker=types.ModuleType('worker')
worker.mount=ram.mount
worker.BASE=worker.ROOT=W
worker.read=read
sys.modules['worker']=worker
import prebuilt
prebuilt.install('eval')
worker.mount(img,iid,R/'dotfiles','dg5-'+phase+'-'+s)
sys.path[:0]=[str(S),str(W/'native')]
import method as m
group=row['name'][0]
def visible(work,prompt,c,put,arms):
 assert c.image.id==iid and row['requirement'] in prompt and c.attrs['HostConfig']['NetworkMode']=='none'
 assert hashlib.sha256(prompt.encode()).hexdigest()==read(W/'machine.json')['prompts'][s]
 def execute(key,data):
  if phase=='online':data['inline']=True
  dest='/tmp/dg_'+key+'.py'
  put('data='+repr(data)+'\n'+(S/'instrument.py').read_text()+'\n'+(S/'probe.py').read_text(),dest)
  rc,b=c.exec_run(['timeout','-k','3','230',h.PYTHON,'-B',dest],workdir='/testbed',environment=h.ENV)
  t=b.decode(errors='replace')
  if rc or 'DGMATRIX' not in t:raise ValueError((rc,t[-850:]))
  return json.loads(t.rsplit('DGMATRIX',1)[1].splitlines()[0])
 if phase=='online':
  m.work(p,job,execute)
 else:
  from positive_control import run_controls,validate
  pre=phase=='preflight'
  report=run_controls(execute,A,{'A':A} if pre else job['codes'],job.get('proposal',{}),pre)
  m.save(p/(phase+'.json'),report)
  if pre:validate(report)
 (work/'A').mkdir(exist_ok=True)
 h.r.dump(work/'A/done.json',dict(code=A))
 return A
try:
 if phase.startswith('score'):
  todo=job['codes']
  assert all(hashlib.sha256(v.encode()).hexdigest()==job['hashes'][k] for k,v in todo.items())
  cfg=h.setup([s],group,phase,arms=''.join(todo),jobs=3)
  h.r.load=lambda directory,key:todo[key]
  h.r.score(*cfg)
  m.save(p/(phase+'.json'),{a:read(h.r.output/a/'metrics.json')[s] for a in todo})
 else:
  h.r.generate=visible
  cfg=h.setup([s],group,phase+str(time.time_ns()),arms='A',jobs=1)
  executor=h.r.stage2.BaselineExecutor(cfg[0],cfg[1],cfg[3])
  item,=executor._expand_tasks_for_harness(cfg[2])
  (h.r.root/s).mkdir(parents=True,exist_ok=True)
  res=executor._run_single(item,cfg[0].baselines[0])
  assert (h.r.root/s/'A/done.json').exists(),res.raw_output[-250:]
finally:emit()
