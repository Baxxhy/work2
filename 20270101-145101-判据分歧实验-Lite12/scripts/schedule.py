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
  for n in ('worker.py','method.py','probe.py'):t.add(scripts/n,arcname=n)
 cmd=env(h)+'set -e; mkdir -p "$ROOTDG/bin"; cd "$ROOTDG/bin"; tar xzf -; sha256sum *.py; $P -c \'import os,json;print(len(json.load(open(os.environ["W"]+"/images.json"))))\''
 out=sp.check_output(command(h,cmd),input=buf.getvalue(),timeout=90).decode()
 for n in ('worker.py','method.py','probe.py'):assert sha((scripts/n).read_bytes()) in out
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
 if phase.startswith('score'):assert (folder/(phase+'.json')).exists()
 else:assert all((folder/(k+'.py')).exists() for k in 'BN')
def case(s):return R/'cases'/jobs[s]['case']
def run(phase):
 q=queue.Queue()
 order='G026 G036 G072 G024 M042 G086 M034 M039 M076 M009 M079 G001'.split()
 for s in sorted(jobs,key=lambda k:order.index(jobs[k]['case'])):
  q.put(s)
 lock=threading.Lock();events=[];errors=[]
 def lane(h):
  while True:
   try:s=q.get_nowait()
   except queue.Empty:return
   d=case(s);d.mkdir(exist_ok=True)
   j=jobs[s].copy();(d/'A.py').write_text(j['common']['draft'])
   if phase=='score':
    j.update(codes={k:(d/(k+'.py')).read_text() for k in 'BN'},hashes=read(R/'frozen.json')[s])
   for i in range(2):
    item=dict(phase=phase,case=j['case'],host=h,start=time.time(),attempt=i)
    with lock:
     events.append(item);write(R/(phase+'-events.json'),events)
     print(phase,h,j['case'],i,time.strftime('%T'),flush=True)
    try:
     launch(h,s,phase,'formal',d,j)
     item.update(ok=True);break
    except Exception as e:
     item.update(ok=False,error=str(e)[-500:])
     print('ERROR',item,flush=True)
     if i:errors.append(s)
     else:time.sleep(4)
    finally:
     with lock:
      item.update(end=time.time());write(R/(phase+'-events.json'),events)
 with cf.ThreadPoolExecutor(12) as ex:
  fs=[ex.submit(lane,h) for i in range(4) for h in HOSTS if i<poolmax[h]]
  for f in fs:f.result()
 if errors:raise RuntimeError(errors)
def freeze():
 manifest={s:{k:sha((case(s)/(k+'.py')).read_bytes()) for k in 'ABN'} for s in jobs}
 for s,j in jobs.items():assert manifest[s]['A']==sha(j['common']['draft'].encode())
 write(R/'frozen.json',manifest)
def main():
 assert not (R/'protocol.json').exists()
 write(R/'protocol.json',dict(start=time.time(),hosts=poolmax,lanes=4,model='gpt-6-luna',effort='medium',jobs=sha((R/'jobs.json').read_bytes()),scripts={f.name:sha(f.read_bytes()) for f in scripts.glob('*.py')},slots=list(jobs)))
 t=tunnel()
 try:
  with cf.ThreadPoolExecutor(3) as ex:list(ex.map(deploy,HOSTS))
  run('online');freeze()
 finally:t.stdin.close();t.wait(20)
 run('score')
 print('DONE',time.time(),flush=True)
if __name__=='__main__':main()
