"""Only the scoring side reads external baseline metrics. Never feed them to an agent."""
import csv, json, math, statistics, time, os
from collections import Counter,defaultdict
from scope import ROOT, read, csvrows, save, sha, selected
from launch import FINAL, SHARED, OUT, JOURNALS, NATIVE, EXPECTED, snapshot_arms
from fleet import HOSTS

FIELDS=['faith','detect','gold','cross','broken','missing']
STAGES=['SDK','T0','T1','T2','final']

def pairs_p(signed):
    dist={0:1}
    for diff in signed:
        if not diff:continue
        new=Counter()
        for k,v in dist.items():
            new[k+diff]+=v
            new[k-diff]+=v
        dist=new
    return sum(v for k,v in dist.items() if abs(k)>=abs(sum(signed)))/sum(dist.values())

def table(header,rows):
    return ['|'+'|'.join(header)+'|','|'+'|'.join(['---']*len(header))+'|']+['|'+'|'.join(map(str,r))+'|' for r in rows]+['']

def write_csv(name,rows):
    if not rows:return
    tmp=ROOT/(name+'.part')
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with tmp.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=keys)
        writer.writeheader();writer.writerows(rows)
    tmp.replace(ROOT/name)

def history():
    assert sha(NATIVE.read_bytes())==EXPECTED
    prior={x['case']:x for x in csvrows(NATIVE)}
    assert len(prior)==200
    for p in selected():
        for side in 'GM':
            k=side+p['pair'];r=prior[k]
            assert p['slots'][side]==r['slot'] and r['spec_id']==p['spec'] and r['instance']==p['instance']
            rec=read(NATIVE.parent/r['A_grade'])
            assert rec['sha']['sdk']==r['A_sha'] and all(int(r['A_'+f])==int(rec['metrics']['sdk'][f]) for f in FIELDS)
    return prior

def audit_events(k,r):
    p=JOURNALS/k/'trace.jsonl'
    metrics=Counter();cost=Counter();tool_names=[]; role_names=set();history=[]
    timepoint={}
    for row in map(json.loads,p.open()):
        kind=row['kind']
        if kind=='usage':
            n=row['input']+row['output']-row['cached']
            cost[row['role']]+=n
            metrics['inferences']+=1
        if kind=='role_result':
            role_names.add(row['role'])
        if kind=='oh_event' and row['event']=='ObservationEvent':
            tool_names.append(row['tool'])
        if kind=='located':
            metrics['probe_ok']+=int(row['result']['probe_result'].startswith('rc=0'))
            history.extend(o['symbol'] for o in row['result']['ownership']['entries'])
        if kind=='frozen':timepoint[row['name']]=sum(cost.values())
        if kind=='decision':timepoint['T'+str(row['round'])]=sum(cost.values())
        if kind=='review':
            metrics['certified_gaps']+=len(row['decision']['gaps'])
            if row['repair'] in ('R/R','R/P'):metrics[row['repair']]+=1
        if kind=='matrix':
            if row['summary']['complete']:
                metrics['stable']+=1
                metrics['difference']+=int(bool(row['summary']['disagreements']))
        if kind=='role_error' or kind=='tool_error':metrics['tool_errors']+=1
    metrics['all_roles']=int({'spec','locator','planner','challenge'}<=role_names and bool(r['steps']))
    metrics['test_actions']=len(tool_names)
    metrics['tool_location']=tool_names.count('locate_and_probe')
    metrics['tool_audit']=tool_names.count('challenge_test')
    metrics['shell']=tool_names.count('terminal')
    metrics['editor']=tool_names.count('file_editor')
    metrics['tracker']=tool_names.count('task_tracker')
    metrics['adoptions']=sum(x['decision']['adopt'] for x in r['rounds'])
    metrics['refinements']=r['H']
    draft=r['summaries'].get(r['stages']['T0'],{})
    final=r['summaries'].get(r['stages']['final'],{})
    metrics['entry_change']=int(draft.get('entry')!=final.get('entry'))
    assert sum(cost.values())==r['usage']['net']
    return {**metrics,**{k+'_net':v for k,v in cost.items()},**{'to_'+k+'_net':v for k,v in timepoint.items()},
            'draft_entry':draft.get('entry',''),'final_entry':final.get('entry',''),'locator_choices':' / '.join(history)}

def save_md(lines):
    tmp=ROOT/'RESULTS.partial'
    tmp.write_text('\n'.join(lines)+'\n')
    tmp.replace(ROOT/'RESULTS.md')

def update():
    s=read(SHARED)
    frozen=read(FINAL) if FINAL.exists() else None
    lines=['# SpecDuel · OpenHands 单轨迹全量实验','',
           'Lite 100 条需求，每条分别提供正确源码和错误源码。每份仅有一条主轨迹，最多 80 步和 2 轮修订。GPT-6-Luna medium，OpenHands SDK 与 Tools 1.73.1。','']
    runs={p.stem:read(p) for p in OUT.glob('*.json')}
    scored={p.parent.name:read(p) for p in (ROOT/'scores').glob('*/lock.json')} if frozen else {}
    rows=[]
    for h in HOSTS:
        assigned=[k for k,v in s['assignment'].items() if v==h]
        group=[runs[k] for k in assigned if k in runs]
        rows.append([h,s['capacity'][h],len(assigned),len(group),sum(bool(v['error']) for v in group),sum(k in scored for k in assigned)])
    lines+=table(['机器','并发上限','分配','已交卷','执行异常','全部稿件已评分'],rows)
    if not frozen:
        lines+=['生成期间不读取官方分数。200 份终稿全部封存后统一评分。']
        save_md(lines);return
    assert len(runs)==200 and len(frozen)==200
    cache=ROOT/'evidence-summary.json'
    if not cache.is_file():
        save(cache,{k:audit_events(k,r) for k,r in runs.items()},True)
    summary=read(cache)
    prior=history()
    key_rows=[]; drafts=[]
    for k in sorted(scored):
        rec=runs[k];sdk=prior[k];lock=scored[k]
        assert lock['sha']==frozen[k] and rec['slot']==sdk['slot']
        scores=lock['metrics']
        row=dict(key=k,side=k[0],host=rec['host'],slot=rec['slot'],elapsed=rec['elapsed'],steps=rec['steps'],
            calls=sum(rec['roles'].values()),rounds=len(rec['rounds']),stages=len(rec['history']),error=rec['error'],
            ever=int(any(x['faith'] for x in scores.values())),SDK_net=int(sdk['A_net']),**rec['usage'],**summary[k])
        for f in FIELDS:row['SDK_'+f]=int(sdk['A_'+f])
        for a,m in scores.items():
            for f in FIELDS:row[a+'_'+f]=int(m[f])
            drafts.append(dict(key=k,slot=rec['slot'],side=k[0],stage=a,sha=frozen[k][a],**{f:m[f] for f in FIELDS},
                               gold_kind=m['gold_kind'],target_kind=m['mutant_kind'],controls=str(m['controls'])))
        key_rows.append(row)
    write_csv('cases.csv',key_rows)
    write_csv('stage_scores.csv',drafts)
    lines+=['[逐份记录](cases.csv) · [阶段、哈希和官方结果](stage_scores.csv) · [终稿锁](frozen.json) · [实验方案](PLAN.md)','']
    if len(scored)<200:lines += [f'暂有 {len(scored)}/200 份完成全部稿件评分。当前只比较同一批已评分槽位，未评分不计零分。','']
    if not scored:save_md(lines);return
    overall=[]; changes=[]; effects=[]; cost=[];aids=[]; candidates=[]
    for side,title in [('G','正确'),('M','错误'),('','合计')]:
        rows=[r for r in key_rows if r['key'].startswith(side)]
        n=len(rows)
        if not n:continue
        def total(field):return sum(r.get(field,0) for r in rows)
        def avg(field):return f'{total(field)/n:,.0f}'
        for arm in STAGES:
            vals=[total(arm+'_'+f) for f in FIELDS]
            overall.append([title,arm.replace('final','终稿'),str(vals[0])+'/'+str(n),f'{100*vals[0]/n:.1f}%',*vals[1:]])
        for a,b in [('SDK','final'),('T0','final'),('T0','T1'),('T1','T2')]:
            old=a+'_faith';new=b+'_faith'
            gain=sum(r[old]<r[new] for r in rows);loss=sum(r[old]>r[new] for r in rows)
            signed=Counter()
            for r in rows:signed[r['key'][1:]]+=r[new]-r[old]
            changes.append([title,a+' → '+b,gain,loss,f'{gain-loss:+d}',f'{100*(gain-loss)/n:+.1f}',f'{pairs_p(signed.values()):.3f}'])
        for i in [1,2]:
            active=[r for r in rows if r['rounds']>=i]
            effects.append([title,i,len(active),sum(runs[r['key']]['rounds'][i-1]['decision']['adopt'] for r in active),
                            sum(r.get(f'U{i}_faith',0) for r in active),sum(r.get(f'U{i}_faith',0)>r[f'T{i}_faith'] for r in active)])
        cost.append([title,avg('SDK_net'),avg('net'),f"{total('net')/max(1,total('SDK_net')):.2f}×",avg('total'),avg('cached'),avg('steps'),avg('inferences'),avg('elapsed')])
        aids.append([title,*[sum(bool(r.get(f,0)) for r in rows) for f in ('all_roles','tool_location','probe_ok','tool_audit','stable','difference','refinements','adoptions','entry_change')]])
        candidates.append([title,total('ever'),total('ever')-total('final_faith'),sum(r['stages']for r in rows),sum(bool(r['error'])for r in rows)])
    lines+=['## 正式指标','', 'Faith 以外各格为份数。Gold 与 Cross 误拒可重叠。SDK 为冻结的原生 Codex SDK 外部基线。','']
    lines+=table(['源码','阶段','Faith','比例','Detect','Gold 误拒','Cross 误拒','损坏','缺交'],overall)
    lines+=['## 实际分数变化','', '按需求配对，双侧置换同时交换同一需求的两侧。结果为开发集描述性统计。','']
    lines+=table(['源码','比较','救回','退步','净增','百分点','配对 p'],changes)
    lines+=table(['源码','轮次','有修订稿','采纳','候选得分数','未采纳得分稿且保留稿失分'],effects)
    lines+=table(['源码','有任一正确稿','终稿错失','唯一稿总数','轨迹异常'],candidates)
    lines+=['## 机制运行情况与成本','', '下表只统计出现相应执行证据的槽位数。多角色共用一条轨迹，不能据此估算去掉某个角色的独立收益。','']
    lines+=table(['源码','五角色','定位工具','场景试跑成功','挑战工具','四格可执行','检查分歧','更新理解','采纳过修订','更换入口'],aids)
    lines+=table(['源码','SDK 平均净 Token','本次平均净 Token','倍数','平均总 Token','其中缓存','平均主步数','平均用量事件','平均用时秒'],cost)
    lines+=['净 Token 为输入扣除缓存再加输出，推理 Token 已包含在输出中。计算包含主会话和角色调用，以后端返回的用量为准。','',
        'T0 为首次提交挑战的可执行稿或最后可执行回退稿。U 为实际候选。T1 至 T2 记录裁决后的保留稿，未发生修订时沿用前稿。F 编号为所有完整快照。相同代码哈希在同一槽位只评分一次。历史最优上界不参与选稿。','']
    if (ROOT/'integrity.json').exists():lines+=['[官方执行凭证一致性核验](integrity.json)']
    save_md(lines)
if __name__=='__main__':update()
