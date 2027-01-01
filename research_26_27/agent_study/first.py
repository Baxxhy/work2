from pathlib import Path
import json,csv
D=Path('../../specduel_lite/native_full_exact')
a=json.load(open(D/'scratch/diagnostic.json'))
o=[]
for x in csv.DictReader(open('offline_check.csv',encoding='utf-8-sig')):
 y=a[x['id']]['Ml']
 assert x['slot']==y['slot']
 z=y['proof'];errs=[(k,' '.join(r['error'].split())) for k,r in z.items() if k!='mutant' and r['kind']=='assertion']
 print(x['id'],errs[0][1][:96] if errs else '-')
 o.append(dict(**x,mutant_error=z.get('mutant',{}).get('error',''),other_errors='\n'.join(k+' '+m for k,m in errs)))
with open('first_errors.csv','w',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(o[0]));w.writeheader();w.writerows(o)
