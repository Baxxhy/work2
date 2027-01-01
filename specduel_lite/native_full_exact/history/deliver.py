from audit import *
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Alignment,Font,PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from imports import imports
from adapt import cases
from zipfile import ZipFile,ZIP_DEFLATED
w=Workbook();w.remove(w.active)
def sheet(name,cols,widths):
 s=w.create_sheet(name);s.append(cols.split());s.freeze_panes='C2'
 assert s.max_column==len(widths),(name,s.max_column,len(widths))
 for j,v in enumerate(widths,1):s.column_dimensions[get_column_letter(j)].width=v
 return s
def put(s,vals):
 assert len(vals)==s.max_column,(s.title,len(vals))
 s.append([ILLEGAL_CHARACTERS_RE.sub('',v)[:31000] if isinstance(v,str) else v for v in vals])
 for cell in s[s.max_row]:
  if cell.data_type=='f':cell.data_type='s'
overview=sheet('统计与口径','项目 结论',[29,106])
detail=sheet('重点57题','题号 仓库 M失败类别 原测结果 证据类型 判断与缺口 可见测试位置 迁移试验 只补导入 原始需求 测试摘录 原生M命令含路径 定位M命令含路径',[10,21,19,16,19,55,52,19,18,62,88,14,14])
allrows=sheet('全部238题','行号 仓库 重点57 原测结果 关联测试位置 判断与核对方向 用例组与官方清单 定位G 定位M 原始函数 原始需求 官方触发条件（仅事后） 只补导入 迁移结果 参考摘录',[9,19,10,16,49,55,25,17,17,35,56,52,16,16,90])
runs=sheet('配对运行','题号 类型 结果 Gold退出码 变异退出码 Gold末行 变异末行 失败摘要 运行选择 Gold日志 变异日志',[9,17,16,14,14,48,48,65,66,27,27])
retrieval=sheet('按需求检索的候选','题号 目标 同名调用文本块数 排除F2P后 候选1 候选2 候选3 排除F2P后最佳',[10,35,14,13,55,55,55,55])
inv=sheet('28个实例','首行 仓库实例 测试文件数 测试块数 题数 F2P可见状态 F2P路径 可见文件blob 官方P2P路径 基准提交',[9,56,13,13,9,20,47,45,61,46])
for g0,z in inst.items():
 g=int(g0);d=meta[z['instance']]
 put(inv,[g,z['instance'],z['files'],z['blocks'],sum(k==g for k in group.values()),'局部修改' if z['changed'] else '原文件',z['f2p'],z['blob'],'\n'.join(d['PASS_TO_PASS']),d['base_commit']])
def row(i,kind,g,m,cmd):
 status=state(g,m)
 a,b=log(g),log(m)
 raw=b[2] if a[0]==0 else a[2]
 msg='\n'.join(l.strip()[:230] for l in raw.splitlines() if re.match('^E |^FAILED |^ERROR ',l))[:850]
 put(runs,[i,kind,status if status!='原测检出' or kind=='原样' else '变更后检出',a[0],b[0],a[1],b[1],msg,cmd,'logs/'+g+'.txt','logs/'+m+'.txt'])
 return status
cats={'pass':'通过','gold':'拒绝标准版','cross':'拒绝其他合法版','miss':'正误均通过','broken':'损坏','error':'评分报错'}
types={'A':'明确行为证据','B':'可迁移候选','C':'局部或构造参考','N':'未定位针对性证据'}
def pos(v):return f'{v[1]}:{v[2]}  {v[3]}' if v else ''
res={};sets={};imp={};ad={}
for i,x in X.items():
 v=results[str(i)];repo=x['instance_id'].split('.')[0];g=group[i];a,b,cmd=mapping[i];z=meta[x['instance_id']]
 res[i]=row(i,'原样',a,b,cmd)
 files=[f for f in cmd.split(' -k ')[0].split() if f.endswith('.py')]
 sets[i]='清单外' if not set(files)&set(z['FAIL_TO_PASS']+z['PASS_TO_PASS']) else ('含F2P' if set(files)&set(z['FAIL_TO_PASS']) else '含P2P')
 if i in cases:ad[i]=row(i,'迁移试验','adaptbase'+str(i),'adapt'+str(i),cases[i]).replace('原测检出','改后检出')
 if g in imports and i not in [16,17,18,94,95]:
  imp[i]=row(i,'仅补导入','importbase'+str(g),'import'+str(i),f2p(g)+'\n'+imports[g]).replace('原测检出','补后检出')
 f,t,s,n=evidence(i);loc=f'{f}:{t}' if f else '—';func=A[i]['mapping'][0][1]
 gr,mr=[cats[v[k]['category']] for k in ('Gl','Ml')]
 put(allrows,[i,repo,'是' if i in focus else '',res[i],loc,n,sets[i],gr,mr,func,x['spec']['text'],x['proof']['trigger_condition'],imp.get(i),ad.get(i),s])
 if i in focus:
  k=seen[str(i)]
  put(detail,[i,repo,mr,res[i],types[notes[i][0]],n,loc,ad.get(i),imp.get(i),x['spec']['text'],s,*[('是' if k[j][0] else '未命中') if k else '—' for j in ['Mn','Ml']]])
 h=top[str(i)];put(retrieval,[i,func,h['same'],h['extra'],*[pos(y) for y in (h['top']+[None]*3)[:3]],pos(next(iter(h['without']),None))])
for name,pool in [('238 题',X),('57 题',focus)]:
 for title,r in [('原有测试',res),('仅补导入',imp),('修改场景',ad)]:
  summary=Counter(r[i] for i in pool if i in r);put(overview,[name+' · '+title,'，'.join(f'{k} {v}' for k,v in summary.items())])
 print(name,Counter(res[i] for i in pool),[i for i in sorted(pool) if res[i]=='原测检出'],Counter(sets[i] for i in pool if res[i]=='原测检出'))
for k,v in [
 ('研究对象','Full 原行号，238 题。重点 57 题为给位置后 G 成功、M 失败，包含 M209 评分报错。M 失败类别指 Codex 生成的测试，与原有测试复跑结果分开。'),
 ('历史测试的范围','实验镜像里已有、按 mask_patch 和 gold_patch 处理后的快照。不回溯 Git，不能声称所有测试都早于功能提交。28 个 F2P 文件的内容哈希均已核对。'),
 ('原样检出','原测试组在 Gold 退出 0 且变异版 pytest 退出 1 并报告失败。只说明有区分力，不保证对所有 Control 忠实，也不代表机制一定与官方见证相同。'),
 ('本组未检出','两侧均成功且有用例通过。只限本次选中的测试组，不等价于仓库无检出能力。跳过的参数、未选中的用例没有覆盖保证。'),
 ('未判定','Gold 自身不通过、测试无法收集、超时等，不能据此推断有效或无效。失败日志见配对运行。'),
 ('取样与偏差','按需求、代码位置和事后已知变异选取相关用例，离线 pytest 关闭默认 addopts。一个实例内可能复用同一组 Gold 结果。未向 Codex 提供隐藏测试；本表不是盲检索性能。'),
 ('证据类型','重点 57 的类别为人工判断。明确行为证据包括通过上层行为暴露目标差异。可迁移候选需要修改输入、入口或断言。未定位仅限本轮。'),
 ('补导入与改场景','补导入只添加缺失名称。迁移试验使用已知变异选取新条件，非盲测。改后检出不计入原样检出。'),
 ('筛选清单','每个实例都有 1 个 FAIL_TO_PASS 和 5 个 PASS_TO_PASS 项。清单外按实际选中的测试文件路径判定。'),
 ('测试数口径','在测试目录扫描 Python 测试模块的 test 函数文本，按实例计数，不等于 pytest 收集数；同一仓库跨实例会重复。'),
 ('检索口径','候选按原需求、文件/函数名与测试块词项共现排序，同名仅为文本命中，可误匹配。候选与人工核对文件独立列示。'),
 ('轨迹口径','命令是否含人工选定文件的完整相对路径。未命中也可能通过目录搜索、相对路径或其他工具读取。'),
 ('附件','日志压缩包按配对运行页列出的文件名索引。日志保留末段，迁移试验的变更在 adapted/。')]:put(overview,[k,v])
for sh in w:
 sh.auto_filter.ref=sh.dimensions;sh.sheet_view.showGridLines=False
 for j,r in enumerate(sh.rows,1):
  sh.row_dimensions[j].height=34 if j==1 else (50 if sh==overview else 96)
  for cell in r:
   cell.font=Font(name='Calibri',size=11,bold=j==1,color='FFFFFF' if j==1 else '153246')
   cell.alignment=Alignment(vertical='center',wrap_text=True)
   cell.fill=PatternFill('solid',fgColor='164358' if j==1 else 'D2F3E8' if cell.value in ['原测检出','改后检出','补后检出'] else 'FFE7CC' if cell.value in ['未完成','未判定'] else 'EEF5FA' if j%2==0 else 'FFFFFF')
w.save(root/'test_audit.xlsx')
print([(sh.title,sh.max_row) for sh in load_workbook(root/'test_audit.xlsx',read_only=True)])
with ZipFile(root/'evidence.zip','w',ZIP_DEFLATED) as z:
 for pat in ['logs/*.txt','adapted/*.patch','*.py','*.json','*.txt']:
  for p in root.glob(pat):z.write(p,p.relative_to(root))
print('imp',Counter(imp.values()),'ad',ad)
