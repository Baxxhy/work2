"""Post-freeze only. Official outcomes never flow into the generation process."""
import csv,json
from collections import Counter
from scope import ROOT, read,save,sha,canon,csvrows

FIELDS=('faith','detect','gold','cross','broken','missing')
def write(path,rows):
    with path.open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def summary(group,rows):
    n=len(rows)
    def total(k):return sum(r.get(k,0) for r in rows)
    def rate(k,m):return f'{total(k)}/{total(m)}' if total(m) else 'NA'
    return dict(group=group,n=n,**{k:total(k) for k in FIELDS},
        allowed_reject=rate('false_reject','allowed_scored'),forbidden_miss=rate('miss','forbidden_scored'),
        coverage=rate('covered','obligations'),accepted=rate('adopted','rounds'),
        recovery=rate('recover','failed_draft'),regression=rate('regress','good_draft'),
        **{k:total(k) for k in ['net','elapsed','steps','tools','allowed','forbidden','unknown','unmatched','construction_errors','infra']})

def report(path):
    frozen=read(path/'frozen.json')
    prior={r['key']:r for r in csvrows(ROOT/'cases.csv')}
    rows=[];details=[];changes=[];issues=[]
    for key,hashes in sorted(frozen.items()):
        lock=read(path/'scores'/key/'lock.json')
        assert hashes==lock['sha']
        metrics=lock['metrics']
        a=prior[key]
        for arm in 'ABCD':
            row=dict(key=key,arm=arm)
            rows.append(row)
            if arm=='A':
                initial=int(a['T0_faith'])
                row.update({k:int(a['T2_'+k]) for k in FIELDS})
                row.update(net=int(a['net']),elapsed=float(a['elapsed']),steps=int(a['steps']),
                           tools=int(a['test_actions']),rounds=int(a['rounds']),adopted=int(a['adoptions']))
            else:
                base='C' if arm=='D' else arm
                p=path/'journals'/(base+key)
                r=read(p/'end.json')
                assert a['slot']==r['slot'] and r['trace_hash']==sha((p/'trace.jsonl').read_bytes())
                initial=int(metrics[base+'T0']['faith'])
                stage=base+('T0' if arm=='D' else 'T2')
                row.update({k:int(metrics[stage][k]) for k in FIELDS})
                row.update(source=hashes[stage],host=r['host'])
                if arm!='D':
                    events=list(map(json.loads,(p/'trace.jsonl').read_text().splitlines()))
                    counts=Counter(e['kind'] for e in events)
                    invariant=[e for e in events if e['kind']=='invariant']
                    if invariant:
                        assert len(invariant)==1 and sha(canon(invariant[0]['contract']))==r['contract']
                    row.update(net=r['usage']['net'],elapsed=r['elapsed'],steps=r['steps'],
                        tools=sum(e['kind']=='oh_event' and e['event']=='ObservationEvent' for e in events),
                        rounds=len(r['rounds']),adopted=sum(t['decision']['adopt'] for t in r['rounds']),
                        obligations=len(invariant[0]['contract']['obligations']) if invariant else 0,
                        construction_errors=counts['construction_failure'],infra=int(bool(r['error'])),
                        challenge=counts['construction'],judgments=sum(e['kind']=='role_result' and e['role']=='requirement' for e in events),
                        tool_errors=counts['tool_error'],contract=r.get('contract',''),trace=r['trace_hash'])
                    covered=set()
                    for label in ['allowed','forbidden','unknown']:
                        witnesses=r.get('bank',{}).get(label+'_witnesses',[])
                        row[label]=len(witnesses)
                        for w in witnesses:
                            replay=r['replay'].get(w['id'],{})
                            v=replay.get('v','E')
                            details.append(dict(key=key,arm=arm,id=w['id'],label=label,
                                  direction=w['provenance']['direction'],obligation=w['obligation_id'],
                                  quote=w['adjudication']['quote'],reason=w['adjudication']['reason'],
                                  source=w['source_hash'],outcome=v if label!='unknown' else 'NA'))
                            if label=='unknown':continue
                            if v=='E':
                                row['unmatched']=row.get('unmatched',0)+1
                                continue
                            name=label+'_scored'
                            row[name]=row.get(name,0)+1
                            if (v=='P')==(label=='allowed'):
                                if replay['checks']:covered.add(w['obligation_id'])
                            else:
                                name='false_reject' if label=='allowed' else 'miss'
                                row[name]=row.get(name,0)+1
                    row['covered']=len(covered)
                    for t in r['rounds']:
                        n=t['round']
                        g=t['decision']['gate']
                        if arm=='C':assert t['decision']['adopt']==g['adopt']
                        assert t['H']==r['contract']
                        changes.append(dict(key=key,arm=arm,round=n,accepted=t['decision']['adopt'],
                              before=metrics[arm+'T'+str(n-1)]['faith'],candidate=metrics[arm+'U'+str(n)]['faith'],
                              retained=metrics[arm+'T'+str(n)]['faith'],fixed=len(g['fixed']),
                              regressed=len(g['regressed']),gate_reasons=' | '.join(g['reasons'])))
                    issues.extend(dict(key=key,arm=arm,kind=e['kind'],reason=str(e.get('error',''))[:260])
                                  for e in events if e['kind'] in ('construction_failure','exception','role_error','tool_error','rejected'))
            row.update(good_draft=initial,failed_draft=1-initial,recover=int(not initial and row['faith']),
                       regress=int(initial and not row['faith']))
    report_rows=[summary(k,[r for r in rows if r['arm']==k]) for k in 'ABCD']
    for r in report_rows:
        if r['group'] in ('A','D'):
            for k in ('allowed','forbidden','unknown','unmatched','construction_errors','infra'):r[k]='NA'
        if r['group']=='D':
            for k in ('net','elapsed','steps','tools','recovery','regression'):r[k]='NA'
    for name,table in [('results',rows),('summary',report_rows),('witnesses',details),
                       ('revisions',changes),('issues',issues)]:
        write(path/(name+'.csv'),table)
    print(report_rows,flush=True)
