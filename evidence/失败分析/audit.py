"""Offline audit of the three preserved Lite 100 runs. No model or test execution."""
from pathlib import Path
import json, csv, re, collections as co, statistics as st, ast, math, html, os
here=Path(__file__).resolve().parent
root=here.parents[1]
data=root/'dataset/SpecGuardBench'
base=root/'repro/specguardbench/lite codex 6luna'
groups={'G':'源码开放','M':'错误源码','H':'遮蔽'}
read=lambda p:json.loads(p.read_text())
subsets=[tuple(x.split('\t')) for x in (data/'lite_set.tsv').read_text().splitlines() if x and not x.startswith('#')]
tasks={(r['instance_id'],r['spec']['spec_id']):r for r in map(json.loads,(data/'full_set.jsonl').open())}
assert len(set(subsets))==len(subsets)==100
runs={k:next((base/v/'output/runs').iterdir()) for k,v in groups.items()}
mod='local_codex_gpt-6-luna'
toid=lambda i:f'{i:03}'
short=lambda t:t[0].split('.')[2]+' '+t[1]
rel=lambda p:os.path.relpath(p,here)
def result(p):
    # Proof files can have tens of MB of unrelated repository coverage after the verdict.
    with p.open() as f:
        part=f.read(8192)
        if '"coverage":' in part:
            raw=part.split('\n  "coverage":',1)[0].rstrip().rstrip(',')+'}'
            try: v=json.loads(raw)
            except ValueError: f.seek(0); v=json.load(f)
        else: f.seek(0);v=json.load(f)
    out=v['proof_output'] or ''
    raw=out.rsplit('__FACTORY_ORACLE_DRIVER_RESULT__',1)[-1].splitlines()
    info=json.loads(raw[0]) if raw and raw[0].startswith('{') else {}
    return dict(kind=v['kind'],seen=info.get('cases_seen'),idx=info.get('first_failure_index'),
                cut=info.get('cases_truncated_by_budget'),error=info.get('error') or v.get('error'),path=rel(p))
def events(br):
    seq=[]
    for line in br['raw_output'].splitlines():
        try: z=json.loads(line)
        except ValueError: continue
        if z.get('type')=='item.completed' and z['item']['type'] in ['agent_message','command_execution']:
            seq.append(z['item'])
    return seq
def trace_features(br):
    e=events(br)
    commands=[x for x in e if x['type']=='command_execution']
    drafts=[x for x in commands if 'def check_case(' in x['command'] and 'def build_cases(' in x['command']]
    return dict(commands=len(commands),nonzero=sum(bool(x.get('exit_code')) for x in commands),
                trace_assertions=sum('AssertionError' in x.get('aggregated_output','') for x in commands if x.get('exit_code')),
                messages=len(e)-len(commands),draft_commands=len(drafts),
                coverage_commands=sum(bool(re.search(r'\bcoverage\b',x['command'])) for x in commands),
                steps=br['attempts'][-1]['steps'],attempts=len(br['attempts']),finished=br['completed_normally'],
                llm_warning=bool(br['llm_errors']),seconds=round(br['wall_time_seconds'],2),tokens_out=br['cost']['output_tokens'])
def load():
    S={};R={}
    for g,run in runs.items():
        s=S[g]=read(run/'eval_reports/summary.json')
        pairs={(r['instance_id'],sid):v for r in map(json.loads,(run/'differential/all_results.jsonl').open()) for sid,v in r['per_spec'].items()}
        assert set(map(tuple,read(run/'run_metadata.json')['spec_subset']))==set(subsets)
        ctrl=s['negative_controls']['cross_spec_firing_certs']
        fs=co.defaultdict(dict)
        for p in (run/'proof_results'/mod).glob('*.json'):
            name,arm=re.match(r'(.+_S\d+)_(gold|mutant|control_S\d+)$',p.stem).groups()
            fs[name][arm]=result(p)
        assert sum(map(len,fs.values()))==414
        for i,t in enumerate(subsets,1):
            k='::'.join([t[0],mod,t[1]]);stem='_'.join(t);o=pairs[t]
            f=run/'baseline_output'/mod/(stem+'.json');br=read(f)
            c=br['certificates'][t[1]];pr=fs[stem]
            for arm in ['gold','mutant']:
                assert pr[arm]['kind']==o[arm+'_kind']
            flags=[a.split('_')[-1] for a,z in pr.items() if a.startswith('control') and z['kind'] in ('assertion','test_exception')]
            assert bool(flags)==(k in ctrl)
            valid=o['valid_cert'] is True
            hit=o['missed'] is False
            gf=o['gold_firing'] is True
            sound=valid and not flags
            miss=o['missed'] is True
            status=('达标' if sound else '测试损坏' if o['cert_broken'] else '仅对照误报' if valid else '两版都拒绝' if gf and hit else '反向判断' if gf and miss else '漏检兼对照误报' if flags else '两版都通过')
            ref=s['metric_A']['reference_state']
            a=s['metric_A']['per_spec'][k]
            ml=s['mutant_lines']['per_spec'].get(k,{})
            sw={}
            if g in 'GM' and miss:
                sw=read(base/'输入替换'/ref/(stem+'.json'))
            row=dict(id=i,group=g,repo=t[0].split('__')[0],instance=t[0],spec_id=t[1],category=tasks[t]['spec']['category'],
                     status=status,sound=bool(sound),detected=hit,miss=miss,valid=valid,scorable=o['valid_cert']!=None,broken=bool(o['cert_broken']),gold_fire=gf,cross=bool(flags),false_alarm=gf or bool(flags),controls=' '.join(sorted(flags)),gold=pr['gold']['kind'],mutant=pr['mutant']['kind'],ref=ref,ref_cases=pr[ref]['seen'],ref_truncated=pr[ref]['cut'],edge=a.get('edge_coverage_pct'),line=a.get('line_coverage_pct'),scope_complete=a.get('scope_resolution_complete'),edge_missing=('skipped' if a.get('skipped') else 'no_edges' if a.get('edge_coverage_pct')==None else ''),patch_hit=ml.get('mutant'),patch_gold=ml.get('gold'),swap=sw.get('outcome',''),source=rel(f),**trace_features(br))
            R[g,i]=dict(r=row,pr=pr,swap=sw)
        for field,official in [('detected','detected'),('sound','sound'),('gold_fire','gold_firings'),('cross','cross_firings'),('valid','valid'),('broken','broken'),('scorable','scorable')]:
            assert sum(R[g,i]['r'][field] for i in range(1,101))==s['counts'][official]
        assert sum(R[g,i]['r']['false_alarm'] for i in range(1,101))==s['unsound_certs']['counts']['unsound']
        assert math.isclose(st.mean(x['r']['edge'] for (q,i),x in R.items() if q==g and x['r']['edge']!=None),s['metric_A']['edge_depth']['mean'])
    return R,S
def writecsv(name,rows):
    with (here/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':
    R,S=load()
    writecsv('逐题指标.csv',[v['r'] for v in R.values()])
    print('verified',len(R))
    if (here/'report.py').exists():
        from report import render
        render(R,S)
