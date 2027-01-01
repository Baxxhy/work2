from pathlib import Path as P
import json,csv,collections
D=P('../../specduel_lite')
z=[]
for x in csv.DictReader(open('runs.csv',encoding='utf-8-sig')):
 if x['id'] not in '168 219 235 265 147 216 68 112'.split() or x['side']!='M':continue
 d=D/('native_full_exact' if x['arm'] in ['B0','B1'] else 'native_history_238')/'out'/x['slot']
 item={k:x[k] for k in ['id','arm','status','slot']}
 p=d/'sdk/lock.json'
 item['code']=json.load(open(p))['code'] if p.exists() else ''
 for f in (d/'eval/official').glob('M/outputs/unique/proof_results/*/*.json'):
  x=json.load(open(f)); key=f.stem.rsplit('_',1)[1] if f.stem.endswith(('_mutant','_gold')) else 'control'+f.stem.rsplit('_',1)[1]
  try:t=json.JSONDecoder().raw_decode(x['proof_output'].split('__FACTORY_ORACLE_DRIVER_RESULT__')[-1])
  except Exception:continue
  item[key]=t[0]
 z.append(item)
P('cases.json').write_text(json.dumps(sorted(z,key=lambda a:(int(a['id']),a['arm'])),ensure_ascii=False,indent=2))
for m in z:
 if m['id']=='147':print(m['id'],m['arm'],[(k,v['error'][:155])for k,v in m.items() if type(v)==dict and v.get('error')][:2])
