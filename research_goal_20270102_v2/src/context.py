from archive import *
from scope import save
import re
def words(s):
 return {w.lower() for w in re.findall('[a-zA-Z_][a-zA-Z_0-9]{3,}',s)}-set('this that with should must when from then only which will into method function value return'.split())
def gaps(req,code,run):
 tree=ast.parse(code);lines=code.splitlines()
 checks={i for r in run['rows'] for i in r['checks']}
 nodes=[n for n in ast.walk(tree) if isinstance(n,(ast.Assert,ast.Raise)) and n.lineno in checks]
 names={v.id for n in nodes for v in ast.walk(n) if isinstance(v,ast.Name)}
 deps=set()
 for _ in range(5):
  for n in ast.walk(tree):
   if isinstance(n,(ast.Assign,ast.AnnAssign)) and any(isinstance(v,ast.Name) and isinstance(v.ctx,ast.Store) and v.id in names for v in ast.walk(n)):
    deps.add(n.lineno);names.update(v.id for v in ast.walk(n) if isinstance(v,ast.Name))
 text=' '.join(lines[i-1] for i in checks|deps if i<=len(lines))
 absent=words(req)-words(text)
 clues=words(run.get('owner',{}).get('body',''))&absent
 return dict(executed_check_lines=sorted(checks),possible_dependencies=sorted(deps),requirement_terms_in_source_but_not_slice=sorted(clues)[:24],unreached_assertions=sorted(n.lineno for n in ast.walk(tree) if isinstance(n,ast.Assert) and n.lineno not in checks),other_unmatched_terms=sorted(absent-clues)[:18])
for k in read('results/sample.json'):
 j=load(k,'A');h=j['stages']['T0'];code=j['codes'].get(h,'') or ''
 req=dispatch[j['slot']]['requirement']
 run={'rows':[]}
 for e in map(json.loads,(X/f'journals/{k}/trace.jsonl').open()):
  if e['kind']=='snapshot' and e['sha']==h:run=e['run'];break
 assert not code or sha(code)==h
 save('results/inputs/'+k+'.json',dict(phase='review',requirement=req,source=run.get('owner',{}).get('body',''),original=code,execution=[{n:r.get(n) for n in ['args','calls','path','checks','v','throws','out']} for r in run['rows']][:10],analysis=gaps(req,code,run)),True)
