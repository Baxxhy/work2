from archive import *
import ast
def release():
 scripts=dest/'scripts';scripts.mkdir(exist_ok=True)
 for n in ('schedule','probe','method','worker','prepare'):
  shutil.copy(R/'scripts'/(n+'.py'),scripts)
 for f in ('audit_ids.py','archive.py','public.py','report.py'):shutil.copy(f,scripts)
 shutil.copy('verify.py',dest);shutil.copy('full_audit.json',dest)
 for f in ['METHOD.md','EXPERIMENTS.md']:shutil.copy(f,dest)
 envfile=(R/'scripts/fleet.py').read_text()
 envfile=envfile[:envfile.index('def paths')]+"""def paths(h):
 suffix=h.upper().replace('-','_')
 return tuple(os.environ['DG_'+n+'_'+suffix] for n in ('PYTHON','WORKER','WORKDIR'))
def command(h,cmd):
 return (['bash','-c'] if h=='local' else ['ssh','-T','-o','BatchMode=yes','-o','ClearAllForwardings=yes','-o','ConnectTimeout=15','-o','ServerAliveInterval=20',h])+[cmd]
def env(h):
 py,w,work=map(shlex.quote,paths(h))
 return f'export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 W={w} ROOTDG={work} P={py} PYTHONPATH={w} HOSTDG={h}; cd $W && export PATH="$(dirname "$($P -c \\'import json;print(json.load(open("machine.json"))["cli"])\\')"):$PATH"; '
class Ready:
 stdin=None
 def __init__(self):self.stdin=self
 def close(self):pass
 def wait(self,*args):pass
def tunnel():
 # Site-managed connectivity is a prerequisite for the public runner.
 return Ready()
"""+envfile[envfile.index('def pre('):]
 (scripts/'fleet.py').write_text(envfile)
 for path in scripts.glob('*.py'):ast.parse(path.read_text())
 ck=[]
 for h in ('4x3090','qmx','local'):
  raw=(R/'logs'/(h+'.ping')).read_text()
  for r in raw.splitlines():
   if r.startswith('SDK OK '):
    c=ast.literal_eval(r[7:])
    ck.append(dict(host=h,stage='ping',net=net(c),**c))
 for d in [R/'tech/format-probe/evidence',R/'tech/mechanism',*(R/'localwork').glob('*/evidence')]:
  for p in d.glob('[BN][123].json'):
   item=get(p)
   if any(x.get('start')==item['start'] for x in ck):continue
   ck.append(dict(host=item['host'],stage='technical',start=item['start'],net=net(item['cost']),**item['cost']))
 write(dest/'preflight.json',ck)
 print('preflight',Counter(x['stage'] for x in ck),{s:sum(c['net'] for c in ck if c['stage']==s) for s in ['ping','technical']})
 for p in dest.glob('cases/*/*.request.json'):
  d=get(p)
  if 'visible_source' in d['data']:
   src=d['data'].pop('visible_source')
   d['data']['source_sha256']=hashlib.sha256(src.encode()).hexdigest()
   write(p,d)
if __name__=='__main__':release()
