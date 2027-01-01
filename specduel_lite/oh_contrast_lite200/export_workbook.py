"""Build a read-only results workbook from complete, verified records only.

No model or execution environment is used here. The spreadsheet does not
contain source code, task descriptions, account IDs, or model transcripts.
"""
from collections import Counter
import csv
import json
from pathlib import Path

import openpyxl
import xlsxwriter

BASE = Path(__file__).resolve().parent
OUTPUT = BASE / 'SpecDuel-Lite100.xlsx'


def get_rows(filename):
    with (BASE / filename).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def read(name):
    return json.loads((BASE / name).read_bytes())


def integer(x):
    return 1 if x == 'True' else 0 if x == 'False' else int(x)


def inputs():
    check = read('integrity.json')
    archive = read('frozen.json')
    data = get_rows('cases.csv')
    roles = get_rows('mechanisms.csv')
    stages = get_rows('stage_scores.csv')
    decisions = get_rows('decisions.csv')
    assert len(archive) == check['slots'] == len(data) == len(roles) == 200
    assert {r['key'] for r in data} == {r['key'] for r in roles} == set(archive)
    assert Counter(r['side'] for r in data) == {'G': 100, 'M': 100}
    assert {r['key'][1:] for r in data if r['side']=='G'} == {r['key'][1:] for r in data if r['side']=='M'}
    assert len(stages) == sum(len(b) for b in archive.values())
    assert {(r['key'],r['stage']) for r in stages} == {(k,a) for k,b in archive.items() for a in b}
    by_key = {r['key']:r for r in data}
    by_role = {r['key']:r for r in roles}
    fields = ('faith','detect','gold','cross','broken','missing')
    unique = {}
    for r in stages:
        k, s = r['key'], r['stage']
        assert r['sha'] == archive[k][s]
        scores = tuple(integer(r[c]) for c in fields)
        assert scores == tuple(integer(by_key[k][s+'_'+f]) for f in fields)
        assert unique.setdefault((k,r['sha']),scores) == scores
    assert len(unique)==check['unique']
    assert len(decisions)==sum(int(r['rounds']) for r in data)
    for r in decisions:
        d=by_key[r['key']]
        n=int(r['round'])
        assert integer(r['kept'])==integer(d['T%d_faith'%n])
        assert integer(r['candidate'])==integer(d['U%d_faith'%n])
        assert integer(r['old'])==integer(d['T%d_faith'%(n-1)])
    for d in data:
        p=by_role[d['key']]
        assert all(d[k]==p[k] for k in ('SDK_faith','T0_faith','final_faith'))
        assert d['net']==p['own_net'] and integer(d['ever'])==integer(p['reachable_upper'])
    return data,by_role,stages,decisions


def export():
    data,roles,stages,decisions=inputs()
    tmp=OUTPUT.with_suffix('.partial.xlsx')
    book=xlsxwriter.Workbook(tmp,{'strings_to_formulas':False,'strings_to_urls':False})
    book.set_properties({'title':'SpecDuel · OpenHands · Lite 100','comments':'Frozen, single-trajectory results'})
    deep='#14304A'
    aqua='#007669'
    blue='#315F96'
    gray='#486178'
    pale='#F0F6FA'
    def style(**opts):
        return book.add_format(dict(font_name='Microsoft YaHei',font_size=10,font_color=deep,valign='vcenter') | opts)
    title=style(font_size=16,bold=True,bg_color=deep,font_color='#FFFFFF',indent=1)
    small=style(bg_color=pale,font_color=gray,indent=1)
    bar=style(bg_color=aqua,font_color='#FFFFFF',bold=True,indent=1)
    header=style(bg_color=deep,font_color='#FFFFFF',bold=True,align='center',text_wrap=True)
    pos=style(bg_color='#CAF1E5',font_color='#005A49',bold=True)
    neg=style(bg_color='#FBE1D9',font_color='#9E4029',bold=True)
    link=style(font_color=blue,underline=1,align='center',bg_color=pale)
    f={}
    for bg in ('#FFFFFF',pale,'#DFF2EE'):
        for what,fmt in [('text','General'),('int','#,##0'),('rate','0.0%'),('signed','+0;-0;0'),('times','0.00"x"')]:
            f[bg,what]=style(bg_color=bg,num_format=fmt,align='left' if what=='text' else 'center',bold=bg=='#DFF2EE',indent=int(what=='text'))
    def values(ws,n,row,types,highlight=False):
        assert len(row)==len(types)
        bg='#DFF2EE' if highlight else (pale if n%2 else '#FFFFFF')
        for col,(val,what) in enumerate(zip(row,types)):
            ws.write(n,col,val,f[bg,what])
    def sign(ws,r1,c,r2):
        for comparison,sty in [('>',pos),('<',neg)]:
            ws.conditional_format(r1,c,r2,c,dict(type='cell',criteria=comparison,value=0,format=sty))
    def sheet(name,color,widths):
        ws=book.add_worksheet(name)
        ws.hide_gridlines(2)
        ws.set_tab_color(color)
        ws.set_default_row(22)
        ws.set_zoom(85)
        for idx,w in enumerate(widths):ws.set_column(idx,idx,w)
        ws.set_landscape()
        ws.set_paper(9)
        ws.fit_to_pages(1,0)
        ws.set_margins(.25,.25,.42,.42)
        ws.set_footer('&LSpecDuel     /     Lite 100&R&P   /   &N')
        return ws
    def grid(name,color,caption,note,cols,widths,types,records,signed=()):
        assert len(cols)==len(widths)==len(types)
        ws=sheet(name,color,widths)
        # Keep the captions readable at the left of wide, filterable sheets.
        last=min(7,len(cols)-1)
        ws.merge_range(0,0,0,last,caption,title)
        ws.set_row(0,36)
        ws.merge_range(1,0,1,last,note,small)
        ws.set_row(1,28)
        ws.write_row(2,0,cols,header)
        ws.set_row(2,34)
        for i,row in enumerate(records,3):values(ws,i,row,types)
        ws.freeze_panes(3,2)
        ws.autofilter(2,0,len(records)+2,len(cols)-1)
        ws.repeat_rows(0,2)
        for c in signed:sign(ws,3,c,len(records)+2)
        return ws
    ws=sheet('总览',aqua,[13,17,10,11,11,11,12,12,11,11,14,14])
    ws.merge_range('A1:L1','SpecDuel   /   OpenHands 单轨迹全量实验',title)
    ws.set_row(0,40)
    ws.merge_range('A2:L2','Lite 100 条需求 × 两种可见源码。外部对照复用同题原生 Codex SDK。两边均为 GPT-6-Luna medium。',small)
    ws.set_row(1,28)
    for start,end,name in [(0,2,'逐份对照'),(3,5,'阶段评分'),(6,8,'修订决策'),(9,11,'角色与用量')]:
        ws.merge_range(2,start,2,end,'',link)
        ws.write_url(2,start,"internal:'"+name+"'!A1",link,name+'   ↗')
    ws.merge_range('A5:L5','01    终稿主指标     /     计数以全部样本为分母，误拒项可能重叠',bar)
    ws.write_row(5,0,['源码','方法','份数','Faith','得分率','Detect','Gold 误拒','Cross 误拒','损坏','缺交','均净 Token','用量倍数'],header)
    ws.set_row(5,32)
    groups=[('正确 G',[r for r in data if r['side']=='G']),
            ('错误 M',[r for r in data if r['side']=='M']),('总体',data)]
    ix=6
    for side,block in groups:
        n=len(block)
        for label,prefix,usage in [('Codex SDK','SDK','SDK_net'),('SpecDuel','final','net')]:
            cnt=lambda key:sum(integer(r[key]) for r in block)
            a,b,c,d,e,g=[cnt(prefix+'_'+key) for key in ('faith','detect','gold','cross','broken','missing')]
            values(ws,ix,[side,label,n,a,a/n,b,c,d,e,g,cnt(usage)/n,cnt(usage)/cnt('SDK_net')],
                   ['text','text','int','int','rate']+['int']*6+['times'],side=='总体' and prefix=='final')
            ix+=1
    ws.merge_range('A14:L14','02    逐轮得分     /     未继续修订的槽位沿用上轮保留稿。末三列均与原生 SDK 比较',bar)
    ws.write_row(14,0,['源码','初稿 T0','T1','T2','T3','终稿','曾有得分稿','未保留','修订净增','救回','退步','净增'],header)
    ws.set_row(14,33)
    for ix,(side,block) in enumerate(groups,15):
        points=[sum(int(r[p+'_faith']) for r in block) for p in ('T0','T1','T2','T3','final')]
        upper=sum(int(r['ever']) for r in block)
        win=sum(int(r['final_faith'])>int(r['SDK_faith']) for r in block)
        loss=sum(int(r['final_faith'])<int(r['SDK_faith']) for r in block)
        values(ws,ix,[side,*points,upper,upper-points[-1],points[-1]-points[0],win,loss,win-loss],
            ['text']+['int']*7+['signed','int','int','signed'],side=='总体')
    sign(ws,15,8,17);sign(ws,15,11,17)
    ws.merge_range('A20:L20','03    解释边界',bar)
    for i,line in enumerate((
        'Faith 要求测试有效、检出目标错误、放过 Gold 和所有指定对照。仅有 Detect 无法说明测试忠实于需求。',
        'T0 已含前置 Spec、定位与场景规划。单轨迹只能测量沿途变化，无法分离各组件独立的因果收益。',
        '曾有得分稿包含所有封存快照，只有在评分后才知道。终稿在评分前已锁定，未按评分替换或重采样。',
        '净 Token 为输入扣除缓存再加输出。均值包含五个角色。源码环境按生成时见到的版本分组。',
        '本工作簿只收录 Lite 批次。详细证据见同目录 RESULTS.md、ANALYSIS.md、CASES.md 和 recovery_audit.json。'),20):
        ws.merge_range(i,0,i,11,line,small)
        ws.set_row(i,26)
    ws.fit_to_pages(1,1)
    ws.freeze_panes(3,0)
    score_types={'miss':'纯漏检','reject':'检出但误拒','both':'漏检且误拒','faith':'得分','broken':'损坏','missing':'缺交','other':'其他'}
    rows=[]
    for r in data:
        a=roles[r['key']]
        metric=[int(r[p+'_faith']) for p in ('SDK','T0','T1','T2','T3','final')]
        rows.append([r['key'],r['side'],*metric,int(a['vs_SDK']),int(a['gain']),integer(a['reachable_upper']),
                     score_types[a['final_cause']],*[int(r['final_'+s]) for s in ('detect','gold','cross')],
                     int(r['SDK_net']),int(r['net']),int(r['rounds']),int(r['adoptions']),r['host'],
                     r['draft_entry'],r['final_entry']])
    grid('逐份对照',blue,'每个槽位的最终结果','正数表示本次得分，参照失分。负数表示相反情况。上界仅供诊断。',
         ['编号','源码','SDK','T0','T1','T2','T3','终稿','相对 SDK','相对 T0','上界','终稿结果','Detect','Gold 误拒','Cross 误拒','SDK 净量','本次净量','修订次数','采纳次数','生成主机','初稿入口','终稿入口'],
         [11,11,10,10,10,10,10,10,13,13,10,19,11,12,12,14,14,12,12,14,58,58],
         ['text']*2+['int']*6+['signed']*2+['int','text']+['int']*7+['text']*3,rows,(8,9))
    def order(s):
        names=['T0','U1','T1','U2','T2','U3','T3','final']
        return names.index(s) if s in names else 8+int(s[1:])
    rows=[]
    for r in sorted(stages,key=lambda r:(r['key'],order(r['stage']))):
        rows.append([r['key'],r['side'],r['stage'],*[integer(r[x]) for x in ('faith','detect','gold','cross','broken','missing')],
                     r['gold_kind'],r['target_kind'],r['controls'],r['sha']])
    grid('阶段评分',blue,'每份测试的正式阶段与完整快照','U 是候选，T 是保留稿，F 是完整快照编号。相同哈希复用同一评分。',
         ['编号','源码','阶段','Faith','Detect','Gold 误拒','Cross 误拒','损坏','缺交','Gold 结果','目标结果','对照结果','测试 SHA-256'],
         [11,11,12,11,11,13,13,10,10,21,21,49,76],['text']*3+['int']*6+['text']*4,rows)
    rows=[]
    for r in decisions:
        rows.append([r['key'],int(r['round']),r['reason_group'],
                     *[int(r[c]) for c in ('old','candidate','kept','net','missed','protected')],
                     r['risk'],r['benefit'],r['unknown']])
    grid('修订决策',aqua,'候选能否救回，最终是否采纳','每次提议与当时保留稿比较，错过与挡住退步按提议计数。',
         ['编号','轮次','决策依据','原稿','候选','保留稿','净增','错过','挡住退步','风险','收益','未决'],
         [11,10,36,10,10,10,10,10,14,54,54,52],['text','int','text']+['int']*3+['signed','int','int']+['text']*3,rows,(6,))
    rows=[]
    for r in data:
        a=roles[r['key']]
        rows.append([r['key'],r['side'],a['route'],a['repair'],
                     *[int(bool(int(a.get(c) or 0))) for c in ('all_roles','located_before','probe_ok','changed','grounded','source_replay')],
                     *[int(a.get(c) or 0) for c in ('versions','H_read_challenge','steps','cost_test','cost_spec','cost_locator','cost_planner','cost_challenge','own_net','own_total')]])
    grid('角色与用量',aqua,'五角色执行证据与 Token 消耗','五角色至修复回放按是否发生记 0 或 1。更新数和后续读取数按事件计。',
         ['编号','源码','首轮分支','修复结果','五角色','定位先于初稿','探针正常','行为差异','有依据判断','修复回放','更新数','后续读取','主步数','Test 净量','Spec 净量','Locator 净量','Planner 净量','Challenge 净量','合计净量','含缓存总量'],
         [11,11,14,17,12,14,12,12,14,13,12,12,11,14,14,14,14,16,15,16],['text']*4+['int']*16,rows)
    book.close()
    opened=openpyxl.load_workbook(tmp,read_only=True,data_only=True)
    assert [s.max_row for s in opened.worksheets]==[25,len(data)+3,len(stages)+3,len(decisions)+3,len(data)+3]
    assert opened.worksheets[0]['D12'].value==sum(int(r['final_faith']) for r in data)
    assert opened.worksheets[0]['D11'].value==sum(int(r['SDK_faith']) for r in data)
    for sheet,records in zip(opened.worksheets[1:],(data,stages,decisions,data)):
        assert Counter(v[0] for v in sheet.iter_rows(min_row=4,values_only=True))==Counter(r['key'] for r in records)
    opened.close()
    tmp.replace(OUTPUT)
    print(OUTPUT.name,'checked',len(data),len(stages),len(decisions))


if __name__=='__main__':
    export()
