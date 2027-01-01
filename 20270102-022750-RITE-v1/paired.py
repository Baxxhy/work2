"""Post-score pairing and rejection opportunity audit. Public metrics only."""
import csv,sys
from pathlib import Path
from collections import Counter

def analyze(path):
    outcomes={(r['key'],r['arm']):r for r in csv.DictReader((path/'results.csv').open())}
    decisions=list(csv.DictReader((path/'revisions.csv').open()))
    tasks=sorted({k for k,a in outcomes})
    rows=[]
    for task in tasks:
        row=dict(slot=task)
        for arm in 'ABCD':
            r=outcomes[task,arm]
            row[arm]=''.join(r[x] for x in ('faith','detect','gold','cross'))
        for name,prev,next_ in [('improvement','False','True'),('regression','True','False')]:
            row['blocked_'+name]=sum(r['key']==task and r['arm']=='C' and r['accepted']=='False'
                    and r['before']==prev and r['candidate']==next_ for r in decisions)
        rows.append(row)
    with (path/'paired.csv').open('w') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('C/B Faith pairs',Counter(r['C'][0]+r['B'][0] for r in rows))
    print('Blocked improvements and regressions',[(r['slot'],r['blocked_improvement'],r['blocked_regression'])
          for r in rows if r['blocked_improvement'] or r['blocked_regression']])

if __name__=='__main__':analyze(Path(sys.argv[1]))
