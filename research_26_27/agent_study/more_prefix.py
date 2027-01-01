import csv,concurrent.futures as cf,subprocess
from pathlib import Path
rows=[x for x in csv.DictReader(open('checked_prefixes.csv',encoding='utf-8-sig')) if x['candidate']=='1' and x['arm']=='B1' and x['side']=='M']
assert len(rows)==30;rows=[x for x in rows if x['id'] in ['105','73','121','126','130','258']]
rows.sort(key=lambda r:(r['repo'].split('__')[0] not in ('mlflow','pandas-dev','scikit-learn'),r['id']))
def run(x):
 i=x['id'];p=Path(f'offline_prefix/{i}.log')
 with p.open('w') as f:r=subprocess.run(['/root/Baxxhy/work2/benchmarks/SpecGuardBench/.venv/bin/python','-Bu','audit_prefix.py',i],stdout=f,stderr=subprocess.STDOUT)
 print(i,r.returncode,p.read_text()[-260:],flush=True)
Path('offline_prefix').mkdir(exist_ok=True)
with cf.ThreadPoolExecutor(10) as pool:list(pool.map(run,rows))
