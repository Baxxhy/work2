import json,os,subprocess as sp,sys,time,shlex,hashlib,threading,concurrent.futures as cf
from pathlib import Path
R=Path(__file__).resolve().parents[1]
HOSTS=['4x3090','qmx','local']
def paths(h):
 suffix=h.upper().replace('-','_')
 return tuple(os.environ['DG_'+n+'_'+suffix] for n in ('PYTHON','WORKER','WORKDIR'))
def command(h,cmd):
 return (['bash','-c'] if h=='local' else ['ssh','-T','-o','BatchMode=yes','-o','ClearAllForwardings=yes','-o','ConnectTimeout=15','-o','ServerAliveInterval=20',h])+[cmd]
def env(h):
 py,w,work=map(shlex.quote,paths(h))
 return f'export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 W={w} ROOTDG={work} P={py} PYTHONPATH={w} HOSTDG={h}; cd $W && export PATH="$(dirname "$($P -c \'import json;print(json.load(open("machine.json"))["cli"])\')"):$PATH"; '
class Ready:
 stdin=None
 def __init__(self):self.stdin=self
 def close(self):pass
 def wait(self,*args):pass
def tunnel():
 # Site-managed connectivity is a prerequisite for the public runner.
 return Ready()
def pre(h):
 cmd=env(h)+'''set -e; codex --version; codex login status; export DOCKER_HOST=$(grep -o 'unix://[^"]*' run.py|head -1); docker info --format '{{.DockerRootDir}} {{.ContainersRunning}}'; sha256sum native/transport.py; $P -Bu native/transport.py'''
 with open(R/'logs'/(h+'.ping'),'w') as f:sp.run(command(h,cmd),stdout=f,stderr=sp.STDOUT,timeout=320,check=True)
if __name__=='__main__':
 t=tunnel()
 try:
  with cf.ThreadPoolExecutor(3) as ex:list(ex.map(pre,HOSTS))
 finally:t.stdin.close();t.wait(15)
