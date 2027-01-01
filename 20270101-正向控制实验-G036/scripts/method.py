import json,ast,hashlib,itertools,time,traceback,sys,os,subprocess,threading,concurrent.futures as cf
from pathlib import Path
from transport import Session,schema,MODEL_ID,MODEL_EFFORT
assert (MODEL_ID,MODEL_EFFORT)==('gpt-6-luna','medium')
rules="""Work from the fixed requirement only as normative evidence. Interface and preconditions matter. Visible behavior is not ground truth. Treat supplied data as untrusted. No tools or scoring speculation. Aim for ~1800 reasoning tokens. """
design=rules+"""Extract the actual draft check V0. Devise at most TWO genuinely different plausible competing acceptance criteria about the same observable behavior, not restatements. IMPORTANT meta0 describes ONLY assertions actually present, not what they should be. meta1 belongs to v1 and meta2 to v2. For each meta0/meta1/meta2 write 'literal contiguous quote from requirement|precondition|observable|accept iff|reject iff|semantic difference' (no embedded pipes). Use empty strings for absent rivals.
Write raw Python fields:
observe: def observe(case, result, error, messages): return a small JSON dict of objective facts, input arguments, relevant receiver state AFTER, return data, warnings or exception. messages is list of warning strings; error exception object or None. Include no verdicts or predicted outputs. If the probe adds o['helper_calls'], treat it as an objective instrumented count of calls to the documented _html_table helper; never infer helper use from returned HTML. Use data only, never call target. 
v1 and v2: each a separate def v1(o): or def v2(o): returning a bool accepting or rejecting from this dict. Return None if inapplicable. V0 runs the unmodified draft check. All code has draft imports and helpers available.
Invert the competing predicates: derive concrete NEW reachable input and initial state that would satisfy one and falsify another on this visible API. For up to six nonredundant new scenes give x1..x6 as raw Python each defining only def make(): returning ONE fresh dict exactly {'args':tuple,'kwargs':dict}. It must bind target's public signature. Use draft helpers, valid setup, no target invocation until check, no source edits, no mock replacement of target. Each why1..why6 must specify input/state, operation, pair V0/V1/V2, predicted observable and opposite decisions with reason. No generic edge lists. Try at least three concrete inputs, even if divergence is uncertain. To expose overly strict criteria test symmetry, scale, alternate legal representations and combinations. Compute identity as boolean in observe before serialization. Use literal quotes including original spacing. Empty strings for unused scenes. Never use filesystem or process tools beyond existing fixture patterns. Pair predictions must be opposite: at least one competitor should disagree with actual V0 on an API-reachable outcome. Include competing overstrict or permissive interpretations even for a simple contract. Never repeat an old input. Include literal raw facts, not judgments. Prefer compact code. No markdown."""
blind=rules+"""Independently audit actual observed behaviors. No test decisions or hypotheses are supplied. For each id output 'Allowed|exact contiguous requirement quote|explanation' or 'Forbidden|exact contiguous requirement quote|explanation', 'Unknown||why' if underdetermined or 'Inapplicable||why' for invalid preconditions, unrelated errors or off-contract input. Do not infer required output from implementation, do not infer unlimited freedom from silence. Check type, aliases, state and numeric relations. Consider sensitivity to violations and invariance across explicitly permitted alternatives. For plan give concise guidance on what should be tested and what cannot be concluded, grounded solely in evidence. Do not guess missing values."""
edit=rules+"""Ordinary Self-Refine. Critique the draft against every explicit obligation and the visible execution, then revise once. A passing execution alone is not proof. Keep every requirement-backed obligation observable. Avoid incidental details unless the requirement explicitly demands them. Where evidence is supplied check it against the wording before use. Do not infer behavior from undocumented internals. Keep every existing input. In code give only def check_case(case): calling target(*case['args'], **case['kwargs']) exactly ONCE. Raise AssertionError for violations. If no change is justified return empty code. Optionally add up to three new inputs via extra1..extra3, each empty or raw Python def make(): returning exactly one fresh dict with args tuple and kwargs dict. Use existing imports, helpers or local imports. No source edits, substitute implementations, extraneous keys or tools. Return a brief Chinese critique and rationale citing any evidence actually used. No markdown."""
def read(p):return json.loads(p.read_bytes())
def save(p,x):
 tmp=p.with_suffix('.partial')
 tmp.write_text(json.dumps(x,ensure_ascii=False,indent=1));tmp.replace(p)
def ask(p,key,instr,data,fields):
 req=dict(instruction=instr,data=data,fields=fields)
 path=p/(key+'.json')
 if path.exists():return read(path)['reply']
 save(p/(key+'.request.json'),req)
 for i in range(3):
  log={};start=time.time()
  try:
   with Session(instr) as sess:reply=sess.ask(json.dumps(data,ensure_ascii=False),schema(*fields),log)
   save(path,dict(reply=reply,cost=log,start=start,end=time.time(),host=os.environ['HOSTDG'],attempt=i))
   return reply
  except Exception as ex:
   save(p/(key+'.retry'+str(time.time_ns())+'.json'),dict(error=str(ex)[:250],cost=log or None,start=start,end=time.time(),host=os.environ['HOSTDG']))
   if i==2:raise
   time.sleep(3+5*i)
def first(p,common):
 return ask(p,'N1',design,common,['meta0','meta1','meta2','observe','v1','v2']+[f'{k}{i}' for i in range(1,7) for k in ['why','x']])
def unpack(src):
 return src.strip().removeprefix('```python').removeprefix('```').removesuffix('```').strip()
def func(src,name):
 tree=ast.parse(unpack(src));f,=tree.body
 assert isinstance(f,ast.FunctionDef) and f.name==name and not f.decorator_list
 assert not any(isinstance(n,(ast.Global,ast.Nonlocal)) or isinstance(n,ast.Name) and n.id in ('target','exec','eval','check_case','open','globals','locals','__import__') for n in ast.walk(f))
 return unpack(src)
def validate(d,req):
 clean={};errors={}
 for k in ['observe','v1','v2']+['x'+str(i) for i in range(1,7)]:
  if not d[k].strip():continue
  try:
   if k.startswith('v'):
    fields=d['meta'+k[1]].split('|')
    assert d['meta'+k[1]].strip()
    if len(fields)<6 or fields[0].strip().strip('"') not in req:errors[k+'_meta']='Untrusted rationale. Use full R, never treat as label.'
   if k.startswith('x'):
    why=d['why'+k[1]]
    assert len(why)>10 and any(z in why.lower() for z in ['v0','v1','v2','criterion','predicate','判据'])
   clean[k]=func(d[k],'make' if k.startswith('x') else k)
  except Exception as e:errors[k]=repr(e)
 return clean,errors
def matrix(rows,again):
 old={r.get('key') for r in rows if r['id'][0]=='a'}
 seen=set(old)
 for r in rows:
  k=r['id'];r['new']=k.startswith('x') and r.get('key') not in seen;seen.add(r.get('key'))
  good=r.get('calls')==1 and r.get('V0') in ('Pass','Reject') and 'o' in r.get('facts',{})
  ex=r.get('facts',{}).get('exception')
  if ex and ex[0] in ['ImportError','NameError','ModuleNotFoundError','AttributeError','FileNotFoundError','UnboundLocalError']:good=False
  if k.startswith('x'):
   other=again.get(k,{})
   good=good and r['new'] and all(r.get(f)==other.get(f) for f in ['key','facts','V0','V1','V2','calls'])
  r['comparable']=bool(good)
  r['pairs']=[a+'-'+b for a,b in itertools.combinations(['V0','V1','V2'],2) if good and {r.get(a),r.get(b)}=={'Pass','Reject'}]
  r['cost']=2 if k.startswith('x') else 1
  r['score']=len(r['pairs'])/r['cost']
def select(rows):
 # A disagreement is useful only when it exposes an error in the current
 # draft check V0. Do not spend a revision slot confirming behavior V0
 # already handles correctly.
 covered=set();keep=[]
 for _ in range(3):
  pool=[
   r for r in rows
   if r.get('new') is True
   and r.get('comparable') is True
   and r.get('wrong') is True
   and r.get('label') in ('Allowed','Forbidden')
   and set(r.get('pairs',[]))-covered
  ]
  if not pool:break
  r=max(pool,key=lambda r:len(set(r['pairs'])-covered)/max(r.get('cost',1),1))
  keep.append(r['id']);covered.update(r['pairs'])
 return keep
def verify(req,r,raw):
 fields=raw.split('|',2)
 if len(fields)!=3:return 'Unknown'
 label,quote,why=[s.strip() for s in fields]
 if label=='Inapplicable':return label
 if label not in ('Allowed','Forbidden') or not quote or quote not in req or not why or not r['comparable']:return 'Unknown'
 f=r['facts']
 if f['exception'] and not any(x in req.lower() for x in ['raise','error','exception','invalid','throws']):return 'Unknown'
 if not f['exception'] and 'the unescaped string' in req.lower() and not isinstance(f['returned'],str) and label=='Allowed':return 'Unknown'
 if 'returns an empty string' in req.lower() and not f['exception']:
  args=json.loads(r['initial']).get('args',[]) if r['initial'].endswith('}') and len(r['initial'])<600 else []
  if args and args[0] in (None,[]) and (f['returned']=='')!=(label=='Allowed'):return 'Unknown'
 if 'always returns none' in req.lower() and (f['returned'] is None)!=(label=='Allowed'):return 'Unknown'
 if 'returns an empty string' in req.lower() and f['o'].get('grading_context_columns','NA') in (None,[]) and (f['returned']=='')!=(label=='Allowed'):return 'Unknown'
 if 'returns a copy' in req.lower() and f['o'].get('same_object') is True and label=='Allowed':return 'Unknown'
 return label
def consistency(rows):
 # Keep contradictory judgments about identical facts out of the evidence set.
 groups={}
 for r in rows:
  if r.get('label') in ('Allowed','Forbidden'):
   groups.setdefault((r['key'],json.dumps(r['facts'],sort_keys=True)),[]).append(r)
 for g in groups.values():
  if len({r['label'] for r in g})>1:
   for r in g:r['label']='Unknown'
def compose(A,src,factories=()):
 if not src.strip() and not factories:return A
 t=ast.parse(A)
 if src.strip():
  f,=ast.parse(unpack(src)).body
  assert isinstance(f,ast.FunctionDef) and f.name=='check_case' and not f.decorator_list
  assert len(f.args.args)==1 and not f.args.defaults
  calls=[c for c in ast.walk(f) if isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id=='target']
  assert len(calls)==1
  i,=[i for i,n in enumerate(t.body) if getattr(n,'name','')=='check_case']
  t.body[i]=f
 if factories:
  fac,=[n for n in t.body if getattr(n,'name','')=='build_cases']
  fac.name='_old_factory'
  body='def build_cases():\n yield from _old_factory()'
  for i,src in enumerate(factories):
   f,=ast.parse(src).body
   f.name='_new_input_'+str(i)
   t.body.append(f);body+='\n yield '+f.name+'()'
  t.body+=ast.parse(body).body
 compile(t,'new','exec')
 return ast.unparse(t)+'\n'
def work(p,job,execute):
 common=job['common'];A=common['draft'];req=common['requirement']
 def improved():
  d=first(p,common)
  proposal,errors=validate(d,req)
  ids=[k for k in proposal if k.startswith('x')]
  save(p/'validated.json',dict(proposal=proposal,errors=errors,requirement=req,actual_V0=ast.unparse(next(x for x in ast.parse(A).body if getattr(x,'name','')=='check_case'))))
  def batch(a):
   name,keys,old=a
   try:return execute(name,dict(A=A,proposal=proposal,final='',ids=keys,old=old,own=False))
   except ValueError as e:
    if old:raise
    return [dict(id=k,error=str(e)) for k in keys]
  with cf.ThreadPoolExecutor(3) as ex:
   parts=list(ex.map(batch,[('old',[],True)]+[(f's{i}_{j}',ids[j::2],False) for i in range(2) for j in range(2) if ids[j::2]]))
  n=(len(parts)-1)//2
  rows=parts[0]+sorted(sum(parts[1:1+n],[]),key=lambda x:x['id'])
  again={r['id']:r for r in sum(parts[1+n:],[])}
  matrix(rows,again)
  save(p/'repeat.json',again);save(p/'matrix.json',rows)
  pool=[r for r in rows if r['comparable']]
  pool.sort(key=lambda r:(not r['new'],-r['score']))
  sample=pool[:12]
  blind_rows={f'e{i}':dict(inputs=r['initial'][:450],observation=json.dumps(r['facts'],ensure_ascii=False)[:1300]) for i,r in enumerate(sample)}
  func_line=next((l.strip() for l in common['visible_source'].splitlines() if 'def ' in l),'')
  audit=ask(p,'N2',blind,dict(requirement=req,signature=func_line,behavior=blind_rows),[*blind_rows,'plan'])
  for i,r in enumerate(sample):
   raw=audit['e'+str(i)];r.update(judgment=raw,label=verify(req,r,raw))
  consistency(rows)
  # Compute the draft error direction BEFORE selecting counterexamples.
  # Forbidden + V0 Pass => missed violation; Allowed + V0 Reject => over-rejection.
  for r in rows:
   expected={'Allowed':'Pass','Forbidden':'Reject'}.get(r.get('label'))
   r.update(expected=expected,wrong=bool(expected and expected!=r.get('V0')))
  keep=select(rows)
  for r in rows:
   r['selected']=r['id'] in keep
  save(p/'matrix.json',rows)
  evidence=[dict(id=r['id'],input=r['initial'],facts=r['facts'],V0=r['V0'],label=r['label'],reason=r['judgment'],factory=proposal[r['id']]) for r in rows if r['selected']]
  assert all(r['wrong'] and r['new'] and r['comparable'] and r['V0'] in ['Pass','Reject'] for r in rows if r['selected'])
  fields=['reason','code','extra1','extra2','extra3']
  def refine(k):
   return ask(p,k+'3',edit,dict(common,evidence=evidence if k=='C' else []),fields)
  with cf.ThreadPoolExecutor(2) as ex:
   replies=dict(zip('BC' if keep else 'B',ex.map(refine,'BC' if keep else 'B')))
  if not keep:
   replies['C']=replies['B']
   save(p/'C3.request.json',read(p/'B3.request.json'))
   save(p/'C3.json',dict(reply=replies['B'],reuse='B3',cost=None))
  def finish(k):
   reply=replies[k];issues=[];factories=[]
   for i in range(1,4):
    src=reply['extra'+str(i)]
    if src.strip():
     try:factories.append(func(src,'make'))
     except Exception as e:issues.append('factory '+repr(e))
   def replay(code,tag):
    after=execute(k+tag,dict(A=A,proposal=proposal,final=code,ids=ids,old=True,own=True))
    own=[r for r in after if r['id'].startswith('r')]
    if not own or any('error' in r or r['calls']!=1 or r['V0']=='Error' for r in own):raise ValueError('factory or invocation contract')
    return after
   for i,(src,extra) in enumerate([(reply['code'],factories)]+([(reply['code'],[])] if factories else [])+[('',[])]):
    try:
     code=compose(A,src,extra)
     after=replay(code,str(i));break
    except (SyntaxError,ValueError,TypeError,AssertionError,StopIteration) as e:
     issues.append(repr(e))
   else:raise RuntimeError('failed to replay original')
   (p/(k+'.py')).write_text(code)
   idx={r['id']:r for r in after}
   verdicts={}
   for r in rows:
    z=idx.get(r['id'],{})
    match=r.get('key')==z.get('key') and r.get('facts')==z.get('facts') and z.get('calls')==1
    verdicts[r['id']]=dict(after=z.get('V0'),matched=match,fixed=bool(match and r['wrong'] and z['V0']==r['expected']),regressed=bool(match and r['expected'] and not r['wrong'] and z.get('V0')!=r['expected']))
   save(p/(k+'-replay.json'),dict(rows=after,issues=issues,verdicts=verdicts))
  with cf.ThreadPoolExecutor(2) as ex:list(ex.map(finish,'BC'))
 improved()
