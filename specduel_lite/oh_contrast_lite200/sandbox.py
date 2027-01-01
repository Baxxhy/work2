"""Typed and output-bounded tools confined to a disposable, offline checkout."""
import json
import re
from pathlib import Path, PurePosixPath
import worker as w
from cards import compact
HERE=Path(__file__).resolve().parent
PY='/opt/miniconda3/envs/testbed/bin/python'
ENV=dict(PYTHONPATH='/testbed',PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',
         OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',
         PATH='/opt/miniconda3/envs/testbed/bin:/opt/miniconda3/bin:/usr/bin:/bin',HF_HUB_OFFLINE='1')

def clip(text,n):
    send=text.strip()
    return send if len(send)<=n else send[:(n*2)//3]+'\n[… omitted …]\n'+send[-n//3:]

def path_in_repo(value):
    name=value.strip().removeprefix('/testbed/').removeprefix('./')
    path=PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or path.suffix not in ('.py','.rst','.md','.pyi','.toml','.txt'):
        raise ValueError('Use a relative repository source path.')
    return str(path)

class Sandbox:
    def __init__(self,c,check,bench,cache):
        self.c=c
        self.check=check
        self.options=[]
        self.guide=(bench/'factory_oracle_harness_guide.md').read_text()
        assert c.attrs['HostConfig']['NetworkMode']=='none'
        files={k+'.py':(HERE/(k+'.py')).read_bytes() for k in ('cards','retrieve','extract','rank_bm25','probe')}
        w.put_files(c,{**files,'driver.py':(bench/'eval_pipeline/factory_oracle_driver.py').read_bytes(),
                      'rg':(cache/'rg').read_bytes(),'guide.md':self.guide})
        w.check(c,'chmod 755 /tmp/rg && cp /tmp/guide.md /testbed/factory_oracle_harness_guide.md')

    def run(self,argv,timeout=40):
        rc,data=self.c.exec_run(['timeout','-k','3',str(timeout)]+argv,workdir='/testbed',environment=ENV)
        return rc,data.decode(errors='replace')

    def index(self,req,hints):
        w.put_files(self.c,{'goal.json':json.dumps(dict(requirement=req,hints=hints))})
        rc,data=self.run([PY,'-B','/tmp/cards.py'],210)
        if rc: return {'error':data[-380:],'candidates':[],'definitions':0,'edges':0,'compact':'Use search.'}
        idx=json.loads(data.splitlines()[-1])
        self.options=idx['candidates']
        return dict(idx,compact=compact(idx))

    def load(self,value):
        found=re.fullmatch(r'(.+?):(\d+)(?:-(\d+))?',value.strip())
        name=path_in_repo(found[1] if found else value)
        start=max(1,int(found[2])) if found else 1
        end=min(start+184,max(start,int(found[3]))) if found and found[3] else start+108
        rc,text=self.run(['sed','-n',f'{start},{end}p','--',name])
        return clip(text,6500)

    def focus(self,value):
        out=[]
        numbers=[int(x) for x in re.findall(r'\d+',value)[:2]]
        for n in numbers:
            if n<1 or n>len(self.options):continue
            x=self.options[n-1]
            r=f"{x['file']}:{x['line']}"
            top=self.load(r)
            out.append(f"{r} {x['id']}\ncallers {x['callers'][:3]}\ncalled {x['called'][:4]}\n" +
                       clip(top,4700 if len(numbers)==1 else 3100)+'\n'+'\n'.join(x['sites'][:4]))
        return clip('\n'.join(out),7400) or 'Use one or two numbers from the candidate list.'

    def tool(self,op,value):
        try:
            if op=='focus':return self.focus(value)
            if op=='read':return self.load(value)
            if op=='search':
                path='.'
                if '::' in value and value.split('::',1)[0].endswith('.py'):
                    path, value=value.split('::',1)
                    path=path_in_repo(path)
                cmd=['/tmp/rg','--sort','path','-n','-m','6','--max-columns','200','-g','*.py','--',value,path]
                rc,data=self.run(cmd,18)
                if rc==1:return 'No match.'
                # Put library code first, preserving a few usage examples.
                rows=data.splitlines()
                lib=[x for x in rows if not re.search(r'(^|/)(?:test[s]?/|test_)',x)]
                uses=[x for x in rows if re.search(r'(^|/)(?:test[s]?/|test_)',x)]
                return clip('\n'.join(lib[:32]+uses[:14]),5400)
            if op=='probe':
                rc,data=self.run([PY,'-B','-c',value])
                return f'rc={rc}\n'+clip(data,4800)
            raise ValueError('Unknown operation')
        except (TypeError,ValueError,OverflowError) as exc:return str(exc)[:230]

    def run_probe(self,*args):
        rc,text=self.run([PY,'-B','/tmp/probe.py',*args],65 if not args else 30)
        if not rc and 'PROBE_RESULT=' in text:
            try:return json.JSONDecoder().raw_decode(text.rsplit('PROBE_RESULT=',1)[1])[0]
            except ValueError:pass
        return {'error':f'run failed ({rc}) '+text[-480:],'rows':[]}

    def trial(self,src):
        try:
            compile(src,'candidate.py','exec')
            err=self.check(src)
            if err:return dict(error=err,rows=[])
        except Exception as e:return dict(error=str(e),rows=[])
        w.put_files(self.c,{'candidate.py':src})
        return self.run_probe()

    def recheck(self,previous,current):
        w.put_files(self.c,{'prior.py':previous,'candidate.py':current})
        return self.run_probe('recheck')

    def read_file(self,path):
        rc,data=self.run(['bash','-c','test -f "$1" && head -c 2000000 -- "$1"','file',path],10)
        return data if rc==0 else ''

    def write_file(self,path,value):
        p=PurePosixPath(path)
        if '..' in p.parts or p.parts[:2]!=('/','tmp') or len(p.parts)<3:
            raise ValueError('Only /tmp files may be written.')
        import uuid
        tmp='new-'+uuid.uuid4().hex
        w.put_files(self.c,{tmp:value})
        rc,text=self.run(['mv','-fT','--','/tmp/'+tmp,str(p)],10)
        if rc:raise ValueError(text)
