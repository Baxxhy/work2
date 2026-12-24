"""Post-generation only. No import from the online agent."""
import argparse
import collections
import csv
import hashlib
import json
from math import comb
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ARMS = 'ABCD'
FIELDS = ['detect','gold','cross','alarm','valid','faith']
METRICS = ['api','input','cached','output','tools','native','diagnostic','seconds']


def read(path):
    return json.loads(path.read_text())


def save(path, rows):
    with path.open('w',encoding='utf-8-sig') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def exact(recovered, lost):
    n=recovered+lost
    return min(1,2*sum(comb(n,x) for x in range(min(recovered,lost)+1))/(2**n))


def cost(events):
    req = [e for e in events if e['kind']=='request']
    tools = [e for e in events if e['kind']=='tool']
    values = {k:sum(e.get(k) or 0 for e in req) for k in ('input','cached','output')}
    phase = collections.Counter()
    elapsed=0
    for e in events:
        phase[e['phase']]+=e['elapsed']-elapsed
        elapsed=e['elapsed']
    return dict(api=len(req),**values,tools=len(tools),
        native=sum(e.get('executions',0) for e in tools if e['action']!='diagnose'),
        diagnostic=sum(k[0]!='r' and row['state'] in ('pass','no_assert','fail','error')
                       for e in tools for k,row in e.get('rows',{}).items()),
        seconds=elapsed,errors=sum('error' in e for e in req),
        usd=sum(e['usd'] for e in req) if req and all(e.get('usd') is not None for e in req) else '',
        phases=json.dumps({k:round(v,3) for k,v in phase.items()}))


def counted(rows, keys):
    return [sum(int(x[k]) for x in rows) for k in keys]


def table(header, data):
    return '\n'.join('|'+'|'.join(map(str,row))+'|' for row in [header,['---']*len(header),*data])


def report(root, split, out):
    manifest = [(i.zfill(3),iid,sid) for line in (HERE/'split.tsv').read_text().splitlines()
                for i,iid,sid,part in [line.split('\t')] if split in ('lite',part)]
    metrics, paired, main, comparison, searching, guarding, costs = [],[],[],[],[],[],[]
    for group in 'GM':
        base=root/group
        results = {a:read(base/('score-'+split)/a/'metrics.json') for a in ARMS}
        for a in ARMS:
            assert set(results[a])=={x[0] for x in manifest}
            frozen = read(base/('score-'+split)/a/'frozen.json')
            for (i,iid,sid),res in zip(manifest,frozen,strict=True):
                assert res['instance_id']==iid
                p = base/'audit'/i
                final = read(p/a/'done.json')
                assert res['certificates'].get(sid,{}).get('code','')==final['code']
                score=results[a][i]
                metrics.append(dict(group=group,id=i,instance=iid,sid=sid,arm=a,
                    sha256=hashlib.sha256(final['code'].encode()).hexdigest(),**score,
                    alarm=score['gold'] or score['cross'],**cost(final['events'])))
            current = [r for r in metrics if r['arm']==a and r['group']==group]
            main.append([group,a,len(current),*counted(current,FIELDS)])
            costs.append([group,a,*[round(mean(r[k] for r in current),1) for k in METRICS]])
        for i,iid,sid in manifest:
            p=base/'audit'/i
            a,b,c,d,plan,initial = [read(p/k/'done.json') for k in ('A','B','C','D','boundary','initial')]
            if (p/'refine/done.json').exists():
                from policy import gaps
                plan.update(read(p/'refine/done.json'))
                plan['gaps']=gaps(plan['rows'],plan['grades'])
            scores = {k:results[k][i] for k in ARMS}
            s,t=scores['A'],scores['D']
            native = initial['rows']
            rows = plan['rows']
            failures = [k for k,r in native.items() if r['state'] in ('fail','error')]
            real = [k for k,r in rows.items() if k.startswith('p') and
                    r['state'] in ('fail','pass','no_assert','error') and not r.get('duplicate')]
            offline = [k for k,r in rows.items() if r.get('offline')]
            candidates=[v for v in [d,d.get('recheck',{})] if v.get('proposed')]
            breaks=[v for v in candidates if v.get('breaks')]
            counter=[v for v in breaks if any('unsupported new rejection' in j or 'counterexample' in j
                      or 'bypass' in j or 'lost' in j for j in v['breaks'])]
            def diff(x,y):
                return int(scores[y]['faith'])-int(scores[x]['faith'])
            flat = [item['change'] for check in candidates for item in check.get('delta',{}).values()]
            summary = dict(group=group,id=i,instance=iid,sid=sid,
                **{k:int(v['faith']) for k,v in scores.items()},AB=diff('A','B'),AC=diff('A','C'),
                AD=diff('A','D'),BD=diff('B','D'),changedB=a['code']!=b['code'],
                changedC=a['code']!=c['code'],changedD=a['code']!=d['code'],
                attempts=plan['attempt'],proposed=len(plan['probes']),real=len(real),distinct=bool(real),
                challengeable=sum(rows[k]['state'] in ('pass','fail','no_assert') and
                              plan['grades'].get(k,{}).get('label') in ('SUPPORTED','VIOLATED') for k in real),
                paired=sum(k.startswith('r') for k in rows),offline=len(offline),
                wrong_accept=list(plan['gaps'].values()).count('false_accept'),
                wrong_reject=list(plan['gaps'].values()).count('false_reject'),
                gaps=bool(plan['gaps']),failed=len(failures),failure_tasks=bool(failures),
                unresolved=any(plan['grades'].get(k,{}).get('label') not in ('SUPPORTED','VIOLATED') for k in failures),
                Cproposed=bool(c.get('proposed')),Dproposed=len(candidates),objections=len(breaks),
                counter=len(counter),fix_alarm=(s['gold'] or s['cross']) and not (t['gold'] or t['cross']),
                lost_detection=s['detect'] and not t['detect'],kept_detection=s['detect'] and t['detect'],
                traded=s['faith'] and not t['detect'],before_triggered=s['detect'],
                unsupported=sum(v['state'] in ('unavailable','truncated') for v in native.values()),
                transitions=json.dumps(collections.Counter(flat)),gaps_at=json.dumps(plan['gaps']),
                objections_at=json.dumps([v['breaks'] for v in breaks]))
            paired.append(summary)
        subset=[r for r in paired if r['group']==group]
        for x,y in ('AB','AC','AD','BD'):
            rec=sum(r[x+y]>0 for r in subset)
            loss=sum(r[x+y]<0 for r in subset)
            comparison.append([group,x+'→'+y,sum(r[x] and r[y] for r in subset),
                sum(not r[x] and not r[y] for r in subset),rec,loss,rec-loss,round(exact(rec,loss),5)])
        searching.append([group,*counted(subset,['attempts','proposed','real','distinct','challengeable',
             'paired','offline','wrong_accept','wrong_reject','gaps','changedB']),
             sum(r['AB']>0 for r in subset),sum(r['AB']<0 for r in subset)])
        guarding.append([group,*counted(subset,['failed','failure_tasks','unresolved','Cproposed','changedC',
            'Dproposed','objections','counter','changedD','fix_alarm','kept_detection','before_triggered','traded'])])
    out.mkdir(exist_ok=True)
    save(out/(split+'-scores.csv'),metrics)
    save(out/(split+'-pairs.csv'),paired)
    parts=[('官方计数','组 配置 N 检出 拒正确 拒对照 误报 Valid Faith',main),
           ('逐题配对','组 比较 双成功 双失败 恢复 退步 净增 双侧p',comparison),
           ('边界搜索','组 搜索题 提议 输入实跑 去重后有新输入题 有局部标签输入 重配尝试 重配完成 疑似误收 疑似误拒 有分歧题 B修改题 恢复 退步',searching),
           ('修订验证','组 原失败事件 有失败题 含未决题 C提出 C改动 D候选 D否决 含行为风险 D改动 消除误报 保持检出 原检出 忠实转漏检',guarding),
           ('每题均值','组 配置 请求 输入 缓存 输出 工具 原生整套 逐例诊断 秒',costs)]
    result='\n\n'.join('## '+title+'\n\n'+table(header.split(),values) for title,header,values in parts)
    result+="""

分母均为题数。配对比较按左至右，p 为精确 McNemar 检验，未校正多重比较。边界输入实跑列计去重后的不同真实输入，含检查报错，局部标签列另要求可判断且不含运行错误。重配只计完成的判据重放，不能认定源码违反需求。疑似误收和误拒包括原有输入及新输入上的局部判断，未经独立确认。

原失败事件含测试异常，逐用例独立执行，同一断言可多次失败。含未决题以原失败未获明确支持或违反为准。D 候选含共用 B 的第一修订及按需补救。D 否决统计门控异议，不含没有形成回放的候选。行为风险含拒绝新增、失败丢失、检查绕过等自动标记，不能等同已验证反例。消除误报、保持检出和忠实转漏检均按 A→D 的官方题级指标。正式费用未提供。
"""
    (out/(split+'.md')).write_text(result)
    print(split,main,comparison)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('split',choices=['pilot','dev','rest','lite'])
    parser.add_argument('--root',type=Path,default=HERE/'runs/main')
    args=parser.parse_args()
    report(args.root,args.split,HERE/'results' if args.root.name=='main' else HERE/'results'/args.root.name)
