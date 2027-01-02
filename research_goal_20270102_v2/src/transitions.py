import csv,collections,json
m=collections.defaultdict(dict)
for x in csv.DictReader(open('results/results.csv')):m[x['key']][x['arm']]=x
for a in ['B','C']:
 for z in ['faith','detect','fa']:
  print(a,z,collections.Counter((s['A'][z],s[a][z]) for s in m.values()))
 print('preserved',sum(s[a]['faith']==s['A']['faith']=='True' for s in m.values()))
 print('hints',collections.Counter((bool(json.load(open('results/inputs/'+k+'.json'))['analysis']['requirement_terms_in_source_but_not_slice']),s[a]['gain']) for k,s in m.items()))
for k,v in m.items():
 if v['B']['faith']!=v['C']['faith']:print(k,v['A']['repo'],v['B']['faith'],v['C']['faith'])
