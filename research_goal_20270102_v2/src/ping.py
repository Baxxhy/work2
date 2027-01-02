from fleet import *
import shlex
body="""import checkout,json
checkout.checkruntime()
with checkout.backend()() as s:
 log={}
 print(s.ask('test','Return ok true.',json.dumps(dict(phase='ping')),dict(type='object',additionalProperties=False,properties={'ok':{'type':'boolean'}},required=['ok']),log))
 print(json.dumps(log))
"""
def ping(h):
 p=subprocess.run(command(h,deploy(h)+' -c '+shlex.quote(body)),capture_output=True,timeout=130)
 print(h,p.returncode,p.stdout.decode()[-290:],p.stderr.decode()[-300:],flush=True)
with tunnel(True),cf.ThreadPoolExecutor(3) as ex:list(ex.map(ping,HOSTS))
