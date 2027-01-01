"""One controller, external model only supplies structured actions."""
import hashlib,json,time,contextlib
from pathlib import Path



HERE=Path(__file__).parent
def encode(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def valid(r):
    return bool(not r.get('error') and r.get('rows') and all(x['v'] in ('P','R') for x in r['rows']))
def provide_search(box):
    import io,tarfile
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w') as t:
        meta=tarfile.TarInfo('rg')
        data=(HERE/'rg').read_bytes()
        meta.size=len(data)
        meta.mode=0o755
        t.addfile(meta,io.BytesIO(data))
    assert box.put_archive('/usr/local/bin',buf.getvalue())
    rc,out=box.exec_run(['/usr/local/bin/rg','--version'])
    assert rc==0,out

class Arena:
    def __init__(self,c,h,put):
        self.c,self.h,self.put=c,h,put
        provide_search(c)
        put((HERE/'probe.py').read_text(),'/tmp/nt_probe.py')
        self.cache={}
    def shell(self,script):
        rc,data=self.c.exec_run(['timeout','-k','5','85','bash','-c',script],workdir='/testbed',environment=self.h.ENV)
        t=data.decode(errors='replace')
        if len(t)>4800:t=t[:3000]+'... [truncated] ...'+t[-1700:]
        return dict(exit=rc,text=t)
    def read(self,f):
        rc,b=self.c.exec_run(['cat',f])
        return '' if rc else b.decode(errors='replace')[:60000]
    def replay(self,src,patch=None):
        key=digest(encode([src,patch]))
        if key in self.cache:return self.cache[key]
        try:
            if not src.strip():raise ValueError('Missing module')
            compile(src,'test','exec')
            err=self.h._factory_oracle_code_error(src)
            if err:raise ValueError(err)
        except (SyntaxError,ValueError,TypeError) as exc:return dict(rows=[],error=str(exc))
        self.put(src,'/tmp/nt_0.py')
        self.put(encode(patch or {}),'/tmp/nt_patch.json')
        rc,data=self.c.exec_run(['timeout','-k','5','45',self.h.PYTHON,'-Bu','/tmp/nt_probe.py','0','0','test'],workdir='/testbed',environment=self.h.ENV)
        txt=data.decode(errors='replace')
        try:r=json.JSONDecoder().raw_decode(txt.rsplit('NT_RESULT=',1)[1])[0]
        except (ValueError,IndexError):return dict(rows=[],error='No probe result '+txt[-500:])
        if rc:r['error']=f'process exit {rc} '+txt[-300:]
        if valid(r):self.cache[key]=r
        return r
class Limit(Exception):pass

class Budget:
    def __init__(self,path,arm,start=0):
        self.path=path
        self.arm=arm
        self.tokens=start
        self.calls=0
        self.log=[]
    def save(self,key,obj):
        (self.path/(self.arm+'_'+key+'.json')).write_text(encode(obj))
    def ask(self,model,data,form,stage):
        stats={}
        msg=encode(data)
        if self.calls>=8:raise Limit('maximum extra replies reached')
        result=model.ask(msg,form,stats)
        self.calls+=1
        self.tokens+=stats['input']+stats['output']
        self.log.append(stats)
        self.save(str(self.calls).zfill(2),dict(stage=stage,input=data,response=result,cost=stats))
        return result

def run(R,c,put,h,path,contract,prompt,job):
    from checked import solve
    budget=Budget(path,'D')
    arena=Arena(c,h,put)
    arena.prompt=prompt
    arena.sid=job['sid']
    arena.seed=job['seed']
    arena.prefix=job['prefix']
    try:return solve(R,contract,arena,budget)
    except Exception as e:
        import traceback
        if not (path/'T1.json').exists():raise
        budget.save('interrupt',dict(error=str(e)[:400],calls=budget.calls,trace=traceback.format_exc()[-1500:]))
        return recover(path,budget)

def recover(path,budget):
    def read(name,default):
        p=path/name
        if p.exists():return json.loads(p.read_text())['code']
        p.write_text(encode(dict(code=default,sha256=digest(default),calls=budget.calls)))
        return default
    seed=read('T1.json','')
    a=read('D_selected1.json',seed)
    b=read('D_selected2.json',a)
    budget.save('end',dict(reason='interrupted',calls=budget.calls))
    return seed,b,'interrupted'
