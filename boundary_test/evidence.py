"""After scoring, export a compact index of actual arm executions without code or coverage maps."""
import argparse
import csv
import json
from pathlib import Path


def extract(root,split):
    rows=[]
    for g in 'GM':
        base=root/g/('score-'+split)
        records={}
        for p in sorted((base/'unique'/'proof_results').glob('*/*.json')):
            result=json.loads(p.read_text())
            key=(result['baseline'],result['instance_id']+'/'+result['spec_id'])
            text=result['proof_output'].rpartition('__FACTORY_ORACLE_DRIVER_RESULT__')[2].strip()
            try:
                info=json.loads(text.splitlines()[0])
            except (ValueError,IndexError):
                info={}
            records.setdefault(key,[]).append(dict(state=result['target_state'],
                control=result.get('control_spec_id'),kind=result['kind'],
                first_failure=info.get('first_failure_index'),cases=info.get('cases_seen'),
                truncated=info.get('cases_truncated_by_budget'),
                coverage=isinstance(result.get('coverage'),dict),
                error=str(info.get('error') or result.get('error') or '')[:350],
                seconds=round(result['execution_time_seconds'],3)))
        for arm in 'ABCD':
            sources=json.loads((base/arm/'proof_sources.json').read_text())
            for key,a in sources.items():
                for r in records[a,key]:
                    rows.append(dict(group=g,arm=arm,source=a,key=key,**r))
    path=root/(split+'-arms.csv')
    with path.open('w',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(path,len(rows))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('split')
    args=parser.parse_args()
    extract(args.root,args.split)
