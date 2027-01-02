"""Decision reads only per-case public execution statuses."""
from pathlib import Path
import json,csv
def good(g):
 return bool(g['rows']) and not (g['error'] or g['capped']) and all(not r['bind'] and r['v'] in ('P','R') and r['calls'] for r in g['rows'])
def choose(m):
 a,c,x=m['aa'],m['bb'],m['ab']
 allpass=good(c) and all(i['v']=='P' for i in c['rows'])
 ok=all(map(good,[a,c,x])) and len(a['rows'])==len(x['rows'])
 drop=ok and any(i['v']=='P' and j['v']=='R' for i,j in zip(a['rows'],x['rows']))
 return dict(keep='C' if ok and not drop else 'A',control='C' if allpass else 'A',ok=ok,drop=drop)
if __name__=='__main__':
 keys=[r['key'] for r in csv.DictReader(open('results/edits.csv')) if r['arm']=='C' and r['edits']!='-']
 d={k:choose(json.loads(Path(f'results/visible/{k}.json').read_bytes())['matrix']) for k in keys}
 Path('results/decisions.json').write_text(json.dumps(d,sort_keys=True))
