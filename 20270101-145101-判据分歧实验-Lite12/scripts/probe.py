# Executed only in a disposable, network-disabled benchmark container.
import json,re,inspect,hashlib,traceback,warnings,copy
def safe(v,d=0):
 if v is None or isinstance(v,(bool,int,float)):return v
 if isinstance(v,str):return v[:320]
 if d<3:
  if isinstance(v,dict):return {str(k)[:100]:safe(x,d+1) for k,x in list(v.items())[:12]}
  if isinstance(v,(list,tuple)):return [safe(x,d+1) for x in v[:12]]
  if isinstance(v,set):return sorted(str(x) for x in v)[:10]
  if hasattr(v,'__dict__'):return {'cls':type(v).__name__,'fields':safe(vars(v),d+1)}
 return re.sub('0x[0-9a-f]+|/tmp/tmp[\\w-]+','*',repr(v)[:240])
def clean(v):
 return re.sub('0x[0-9a-f]{7,}|/tmp/tmp[\\w-]+','*',json.dumps(v,sort_keys=True,default=str,ensure_ascii=False))
def run():
 ns={};exec(data['A'],ns)
 real=ns['target']
 ext=ns.copy()
 for k in ['observe','v1','v2']:
  try:exec(data['proposal'].get(k,''),ext)
  except Exception:pass
 def one(case,check,label):
  assert type(case)==dict and set(case)=={'args','kwargs'} and isinstance(case['args'],(tuple,list)) and isinstance(case['kwargs'],dict)
  inspect.signature(real).bind(*case['args'],**case['kwargs'])
  initial=safe(case)
  sig=hashlib.sha256(clean(initial).encode()).hexdigest()
  ev=[];msgs=[]
  base=warnings._showwarnmsg
  def record(w):
   msgs.append(str(w.message)[:300]);return base(w)
  def wrap(*a,**kw):
   result=error=None
   try:
    result=real(*a,**kw)
    return result
   except Exception as e:
    error=e;raise
   finally:
    facts=dict(returned=safe(result),exception=None if error is None else [type(error).__name__,str(error)[:250]],messages=msgs[:5])
    try:
     o=ext['observe'](case,result,error,list(msgs))
     if not isinstance(o,dict):raise ValueError('projection')
     facts['o']=json.loads(clean(o))
    except Exception as e:facts['projection_error']=str(e)[:180]
    ev.append(facts)
  scope=check.__globals__;scope['target']=wrap
  warnings._showwarnmsg=record
  verdict='Pass';detail=''
  try:check(case)
  except AssertionError as e:verdict='Reject';detail=str(e)[:200]
  except Exception as e:verdict='Error';detail=type(e).__name__+': '+str(e)[:200]
  finally:
   warnings._showwarnmsg=base;scope['target']=real
  row=dict(id=label,key=sig,initial=clean(initial)[:600],V0=verdict,detail=detail,calls=len(ev))
  if len(ev)!=1:return row
  facts=ev[0];row['facts']=facts
  for k in ['v1','v2']:
   try:
    v=ext[k](copy.deepcopy(facts['o']))
    row[k.upper()]='Pass' if v is True else 'Reject' if v is False else 'NA'
   except Exception as e:row[k.upper()]='Error';row[k+'error']=str(e)[:180]
  return row
 result=[]
 test=ns.copy()
 if data['final']:
  test={};exec(data['final'],test)
  assert test['target'] is real or (test['target'].__qualname__,test['target'].__module__)==(real.__qualname__,real.__module__)
 def attempt(label,make):
  try:result.append(one(make(),test['check_case'],label))
  except Exception as e:result.append(dict(id=label,error=type(e).__name__+': '+str(e)[:280]))
 if data['old']:
  for i,c in enumerate(ns['build_cases']()):attempt('a'+str(i),lambda:c)
 if data['own']:
  for i,c in enumerate(test['build_cases']()):attempt('r'+str(i),lambda:c)
 for k in data['ids']:
  def factory():
   env=ns.copy();exec(data['proposal'][k],env);return env['make']()
  attempt(k,factory)
 return result
try:print('DGMATRIX'+json.dumps(run(),default=str,ensure_ascii=False))
except Exception:print('DGERR'+traceback.format_exc()[-850:])
