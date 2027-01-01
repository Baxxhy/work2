from fleet import *
import gzip,base64,tarfile,io,queue,traceback
read=lambda p:json.loads(p.read_bytes())
def write(p,x):
 t=p.with_suffix('.part');t.write_text(json.dumps(x,ensure_ascii=False,indent=1));t.replace(p)
sha=lambda b:hashlib.sha256(b).hexdigest()
jobs=read(R/'jobs.json')
scripts=Path(__file__).parent
poolmax={'4x3090':30,'qmx':40,'local':20}
def deploy(h):
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w:gz') as t:
  for n in ('worker.py','method.py','probe.py','instrument.py','positive_control.py'):t.add(scripts/n,arcname=n)
 cmd=env(h)+'set -e; mkdir -p "$ROOTDG/bin"; cd "$ROOTDG/bin"; tar xzf -; sha256sum *.py; $P -c \'import os,json;print(len(json.load(open(os.environ["W"]+"/images.json"))))\''
 out=sp.check_output(command(h,cmd),input=buf.getvalue(),timeout=90).decode()
 for n in ('worker.py','method.py','probe.py','instrument.py','positive_control.py'):assert sha((scripts/n).read_bytes()) in out
 (R/'logs'/(h+'.deploy')).write_text(out)
def launch(h,s,phase,work,folder,job):
 folder.mkdir(parents=True,exist_ok=True)
 cmd=env(h)+f'export ROOTDG=$ROOTDG/{work}; mkdir -p "$ROOTDG"; cd "$ROOTDG"; exec $P -Bu ../bin/worker.py {phase} {s}'
 t=time.time()
 proc=sp.run(command(h,cmd),input=json.dumps(job).encode(),stdout=sp.PIPE,stderr=sp.STDOUT,timeout=4200)
 lines=[]
 for line in proc.stdout.splitlines():
  if line.startswith(b'DGDATA '):
   for k,txt in json.loads(gzip.decompress(base64.b64decode(line[7:]))).items():
    assert k==Path(k).name
    (folder/k).write_text(txt)
  else:lines.append(line.decode(errors='replace'))
 (folder/(phase+'-'+h+'-'+str(int(t))+'.log')).write_text('\n'.join(lines))
 assert proc.returncode==0,lines[-4:]
 if phase!='online':assert (folder/(phase+'.json')).exists()
 else:assert all((folder/(k+'.py')).exists() for k in 'BC')
def case(s):return R/'cases'/jobs[s]['case']
def stage(phase,h):
 s,=jobs
 j=jobs[s].copy()
 assert j['case']=='G036'
 d=case(s)
 j['draft_hash']=sha((d/'A.py').read_bytes())
 assert j['draft_hash']==sha(j['common']['draft'].encode())
 if phase in ('score','paired'):
  j.update(codes={k:(d/(k+'.py')).read_text() for k in 'ABC'},hashes=read(R/'frozen.json')[s])
  assert all(sha(v.encode())==j['hashes'][k] for k,v in j['codes'].items())
  if phase=='paired':j['proposal']=read(d/'validated.json')['proposal']
 event=dict(phase=phase,case='G036',host=h,start=time.time(),ok=False)
 try:
  launch(h,s,phase,'pc-'+phase,d,j)
  event.update(ok=True)
 finally:
  event.update(end=time.time());write(R/(phase+'-events.json'),[event])
  print(event,flush=True)
def gate():
 for script in ['check_selector','test_select']:
  out=sp.check_output([sys.executable,'-B',scripts/(script+'.py')])
  (R/'logs'/(script+'.log')).write_bytes(out)
  print(out.decode(),flush=True)
def main():
 s,=jobs
 assert jobs[s]['case']=='G036'
 phase=sys.argv[1]
 paths=list(scripts.glob('*.py'))+[scripts/'stages.txt']
 config=dict(model='gpt-6-luna',effort='medium',jobs=sha((R/'jobs.json').read_bytes()),scripts={f.name:sha(f.read_bytes()) for f in paths},slots=[s])
 if phase=='preflight':
  assert not (R/'protocol.json').exists()
  deploy('qmx')
  stage(phase,'qmx')
  gate()
  write(R/'protocol.json',config)
 elif phase=='formal':
  assert config==read(R/'protocol.json') and not (R/'online-events.json').exists()
  gate()
  stage('online','qmx')
  write(R/'frozen.json',{s:{k:sha((case(s)/(k+'.py')).read_bytes()) for k in 'ABC'}})
  t=tunnel()
  try:
   deploy('4x3090')
   with cf.ThreadPoolExecutor(2) as pool:
    fs=[pool.submit(stage,'score','qmx'),pool.submit(stage,'paired','4x3090')]
    for f in fs:f.result()
  finally:t.stdin.close();t.wait(20)
 else:raise ValueError(phase)
if __name__=='__main__':main()
