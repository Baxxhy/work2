from audit import *
def check(i):
 f,t,s,n=evidence(i);r=results[str(i)]
 target=fs(group[i])[f].splitlines()
 pats={17:'(cosmo != newcosmo)',27:'c.format.recformat == "i2"',28:'fits.TableHDU(data=tbdata)',65:'pytest.raises(InvalidUrlException',66:'headers["Authorization"] = "Bearer my-token"',68:'(None, 120, False)',141:'pd.concat([df1, df2], sort=sort, join="inner"',143:'merge(df, df, copy=False)',147:'output_cols[0]: [1, 1, 3, 3]',152:'Duplicates in right:',184:"Rectangle.model_computed_fields['area'].description == 'An awesome area'",209:'sys.exit(3)',215:'project_config.env == project_config.env == {}',216:'project_config.env_requires == ["foo", "bar", "baz"]',235:'project.raw_config == {"project": {"name": temp_dir.name}}'}
 pat=pats[i];assert any(pat in l for l in target),(i,pat)
 z={}
 for a in ('Gn','Mn','Gl','Ml'):
  v=r[a];p=next((root.parent/'out'/v['slot']/'sdk').glob('*/trace.jsonl'))
  z[a]=[]
  for ln,l in enumerate(p.open(),1):
   j=json.loads(l)['data'].get('item',{})
   if j.get('type')=='commandExecution' and pat in (j.get('aggregatedOutput') or ''):z[a].append(ln)
 return i,dict(pat=pat,occ=z)
U=dict(check(i)for i in sorted(focus) if notes[i][0]=='A')
print({a:[i for i in U if U[i]['occ'][a]]for a in ('Gn','Mn','Gl','Ml')})
print(U[235]);print(U[216])
(root/'audit_traces.json').write_text(json.dumps(U))
