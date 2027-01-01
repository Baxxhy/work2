from stats import *
import sys
allx={(x['instance_id'],x['spec']['spec_id']):x for x in map(json.loads,open('../../dataset/SpecGuardBench/data/full_set.jsonl'))}
for v in sys.argv[1:]:
 i=int(v);x=X[i];print(i,x['spec']['text'][:430],x['proof']['trigger_condition'][:185])
 print('\n'.join(l[:125] for l in x['mutant_patch'].splitlines() if l.startswith(('+','-')) and not l.startswith(('+++','---')))[:320])
 for a in ['Gl','Ml']:
  r=R[i][a];print(a,r['slot'],r['category'],[(k,v['seen'],v['failed'],v['error'][:95])for k,v in r['proof'].items() if k in ('gold','mutant') or v['kind']!='passed'][:4])
  if a=='Ml' and r['category']=='cross':
   for k,v in r['proof'].items():
    if 'control' in k and v['kind']!='passed':print(k,allx[x['instance_id'],k.split('_')[-1]]['spec']['text'][:155])
