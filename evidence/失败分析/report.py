"""Render an offline inspection view. Uses escaped text, never runs any generated test."""
from audit import *
from urllib.parse import quote
def notes():
    notes={}
    for line in (here/'逐题诊断.txt').read_text().splitlines():
        if not line or line.startswith('#'):continue
        key,tag,note=line.split(' ',2)
        gs,num=re.fullmatch('([GM]+)([0-9]+)',key).groups()
        for g in gs:
            assert (g,int(num)) not in notes
            notes[g,int(num)]=(tag,note)
    return notes

def diagnostic(row):
    if row['swap']=='rescued_assertion':return '实测换输入可补检'
    if row['swap']=='still_missed':return '换输入仍放过两版'
    if row['swap']=='gold_rejected':return '换输入拒绝正确版'
    if row['swap']=='unscored':return '预算截断'
    if row['swap']=='incompatible':return '输入不兼容，机制靠静态核查'
    if row['sound']:return '官方达标'
    return '定位到首败输入，机制需另核'

def call(x):
    return bool(re.search(r"""(?:['"]check_case['"]\]|\.check_case|(?<!def )\bcheck_case)\s*\(""",x.replace('\\','')))

def clean(s):
    s=re.sub(r'(?i)(?:sk-[a-z0-9_-]{14,}|bearer\s+[a-z0-9_.-]{14,}|eyJ[\w-]{24,}\.[\w.-]+)','[redacted]',s)
    return re.sub(r'/tmp/sg-native-[\w-]+','/tmp/sg-native-…',s)
def esc(s):return html.escape(clean(str(s)))
def link(h,s):return '<a href="'+quote(str(h),safe='/.-_')+'">'+esc(s)+'</a>'
def detail(title,body):return '<details><summary>'+esc(title)+'</summary>'+body+'</details>'
def pre(text):return '<pre>'+esc(text)+'</pre>'
def pct(x):return '—' if x==None else f'{x:.1f}%'
def rate(x):return pct(x*100) if x!=None else '—'
def trace(br):
    out=[];calls=[]
    for x in events(br):
        eid=x['id']
        if x['type']=='agent_message':
            out.append('<p><b>'+eid+'</b> '+esc(x['text'])+'</p>')
        elif x['type']=='command_execution':
            cmd=x['command'];raw=x.get('aggregated_output',''); low=cmd.lower()
            if call(cmd):calls.append(eid)
            flags=[]
            if 'def check_case' in cmd:flags.append('含断言定义')
            if call(cmd):flags.append('显式调用文本')
            if 'coverage' in low:flags.append('含覆盖率命令或文本')
            if 'eval_output.json' in cmd:flags.append('涉及提交文件')
            if x.get('exit_code'):flags.append('非零退出')
            # Include code-generating commands. Command outputs are excerpts only.
            show=cmd if flags or len(cmd)<1200 else cmd[:1150]+' …'
            tail=raw[-700:] if x.get('exit_code') or len(raw)<700 else raw[:190]+'\n…\n'+raw[-230:]
            out.append(detail(f"{eid} · rc={x.get('exit_code')} · "+(' / '.join(flags) or cmd[14:108].split('\n')[0]),pre(show)+pre(tail)))
    return ''.join(out),calls
def proof_table(pr):
    s='<table><tr><th>回放</th><th>判定</th><th>已见输入</th><th>首败下标</th><th>错误摘要</th></tr>'
    for arm in sorted(pr,key=lambda a: (a.startswith('control'),a)):
        z=pr[arm]
        s+='<tr><td>'+link(z['path'],arm)+'</td><td>'+esc(z['kind'])+'</td><td>'+str(z['seen'])+'</td><td>'+('—' if z['idx']==None else str(z['idx']))+'</td><td>'+esc((z['error'] or '')[:270])+'</td></tr>'
    return s+'</table>'
def swap_section(q):
    sw=q['swap']
    if not sw:return ''
    info=[]
    for arm in ['gold','mutant']:
        if arm not in sw:continue
        ob=sw[arm];res=ob.get('result',{})
        if arm=='gold':
            for side,a in (ob.get('binding') or {}).items():
                if side!='compatible':info.append(side+'  '+' / '.join(map(str,a)))
        info.append(arm+'  '+str(res.get('kind'))+'  已见 '+str(res.get('cases_seen'))+'  '+str(res.get('error') or '')[:200])
    path=rel(base/'输入替换'/sw['ref']/(sw['key']+'.json'))
    return detail('替换输入 · '+diagnostic(q['r']),pre('\n'.join(info))+link(path,'原始替换结果'))
def group_view(g,i,q,t,nt):
    row=q['r'];a=read(here/row['source']);c=a['certificates'][t[1]]['code']
    timeline,calls=trace(a)
    title=groups[g]+' · '+row['status']
    tag,note=nt.get((g,i),('',''))
    q['r'].update(explicit_calls=' '.join(calls),label=tag,note=note)
    p='<div class="card"><h3>'+esc(title)+'</h3>'
    if tag:p+='<p class="note"><strong>'+esc(tag)+'</strong>　'+esc(note)+'</p>'
    p+='<p>参考版已见 '+str(row['ref_cases'])+' 例　边覆盖 '+pct(row['edge'])+'　错误版变异行 '+rate(row['patch_hit'])+'　命令 '+str(row['commands'])+'　显式调用文本 '+esc(', '.join(calls) or '未见')+('　有连接告警' if row['llm_warning'] else '')+'</p>'
    p+=proof_table(q['pr'])+swap_section(q)
    p+=detail('生成的完整测试',pre(c))
    p+=detail('代理轨迹 · 公开消息、命令和输出节选',link(row['source'],'完整生成记录')+timeline)
    controls=sorted(row['controls'].split())
    if controls:p+=detail('触发的其他规格对照', ''.join(pre(k+'\n'+tasks[(t[0],k)]['mutant_patch']) for k in controls if (t[0],k) in tasks))
    return p+'</div>'
def render(R,S):
    nt=notes()
    assert set(nt)=={k for k,q in R.items() if k[0]!='H' and not q['r']['sound']}
    parts=[];trans=[];allruns=[]
    for i,t in enumerate(subsets,1):
        task=tasks[t];g,m,h=[R[k,i]['r'] for k in groups]
        keys=[]
        if not g['sound']:keys.append('G')
        if not m['sound']:keys.append('M')
        if g['sound'] and not m['sound']:keys.append('loss')
        if not g['sound'] and m['sound']:keys.append('gain')
        if m['gold_fire']:keys.append('alarm')
        if m['llm_warning']:keys.append('warn')
        if g['miss'] and m['miss']:keys.append('shared')
        if any(x['edge']==100 and x['miss'] for x in [g,m]):keys.append('full')
        title=f"{i:03}　{g['repo']} · {short(t)}"
        opts='　'.join(x['status'] for x in [g,m,h])
        kw=title+' '+opts+' '+' '.join(nt.get((k,i),('',''))[0] for k in groups)
        parts.append(f'<details class="row" id="r{i}" data-flags=" {" ".join(keys)} " data-key="{esc(kw)}"><summary><b>{esc(title)}</b><span>{esc(opts)}</span></summary>')
        parts.append('<p>'+esc(t[0])+'　'+esc(g['category'])+'</p>'+pre(task['spec']['text'])+detail('目标变异与官方见证 · 仅用于事后核对',pre(task['mutant_patch'])+pre(task['proof']['witness_factory'])+pre(task['proof']['witness_observer'])))
        for k in groups:
            q=R[k,i]
            parts.append(group_view(k,i,q,t,nt))
            for arm,p in q['pr'].items():
                allruns.append(dict(id=i,group=k,instance=t[0],sid=t[1],arm=arm,**p))
        parts.append('</details>')
        trans.append(dict(id=i,instance=t[0],spec_id=t[1],gold=g['status'],mutant=m['status'],masked=h['status'],delta=int(m['sound'])-int(g['sound']),G_reason=g['note'],M_reason=m['note']))
    page=(here/'模板.html').read_text().replace('<!--LIST-->',''.join(parts))
    (here/'轨迹索引.html').write_text(page)
    writecsv('逐题指标.csv',[q['r'] for q in R.values()])
    writecsv('配对变化.csv',trans)
    writecsv('回放明细.csv',allruns)
    out={}
    for k in groups:
        rs=[q['r'] for (g,i),q in R.items() if g==k]
        out[k]=dict(summary=S[k]['counts'],results=co.Counter(x['status'] for x in rs),diagnosis=co.Counter(x['label'] for x in rs if x['miss']),input=co.Counter(x['swap'] for x in rs if x['miss']),direct_calls=co.Counter(x['status'] for x in rs if not x['explicit_calls']),warnings=co.Counter(x['status'] for x in rs if x['llm_warning']),scope=S[k]['metric_A']['counts'],edge=S[k]['metric_A']['edge_depth'],full_edge=co.Counter(x['status'] for x in rs if x['edge']==100),patch_hits_missed=co.Counter(str(x['patch_hit']) for x in rs if x['miss']),control=S[k]['negative_controls']['counts'],steps=S[k]['agent_steps']['steps'],cost=S[k]['cost'])
    for gs in ['GM','GMH']:
        ids=[i for i in range(1,101) if all(R[k,i]['r']['edge']!=None for k in gs)]
        out[gs]=dict(n=len(ids),edge={k:st.mean(R[k,i]['r']['edge'] for i in ids) for k in gs})
    out['pairs']=co.Counter(x['gold']+' → '+x['mutant'] for x in trans)
    (here/'统计核对.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
    print('report',len(nt),len(trans),len(allruns))
