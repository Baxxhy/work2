import json,csv,ast,textwrap,re,collections as c,pathlib
def read(p):return json.load(open(p))
rows=list(csv.DictReader(open('results/audit.csv')))
k=read('results/sample.json')
assert len(set(k))==60 and all('G'+x[1:] in k and 'M'+x[1:] in k for x in k)
assert len(rows)==len(set(x['key'] for x in rows))==200
for name,t in [('none',[x for x in rows if x['none']=='1']),('sample',[x for x in rows if x['key'] in k])]:
 print(name,len(t),len({x['key'][1:] for x in t}),len({x['repo'] for x in t}),c.Counter(x['phenotype'] for x in t),c.Counter((x['side'],x['phenotype']) for x in t if x['entry_ABC']=='1'),c.Counter(x['observed'] for x in t))
 if name=='sample':assert all(x['trial']=='0' for x in t)
counts=c.Counter()
for key in k:
 q=read('results/inputs/'+key+'.json');a=q['analysis'];clues=set(a['requirement_terms_in_source_but_not_slice'])
 if not q['original']:continue
 counts['clues']+=bool(clues);counts['terms']+=len(clues);counts['unreached']+=bool(a['unreached_assertions'])
 try:tree=ast.parse(textwrap.dedent(q['source']))
 except SyntaxError:counts['syntax']+=1;continue
 for n in ast.walk(tree):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Module)) and ast.get_docstring(n) is not None:n.body=n.body[1:]
 counts['parseable_terms']+=len(clues);counts['parsed_with_clues']+=bool(clues)
 clean=set(re.findall('[a-zA-Z_][a-zA-Z_0-9]{3,}',ast.unparse(tree).lower()))
 counts['absent_after_clean']+=len(clues-clean);counts['all_absent']+=bool(clues) and not clues&clean
print(counts)
print(c.Counter((a,n) for v in read('results/freeze1.json')['tasks'].values() for a,n in v['notes'].items()))
