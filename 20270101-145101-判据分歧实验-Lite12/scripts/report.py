from archive import *
from public import release
import ast
def table(headers,rows):
 return '|'+ '|'.join(headers)+'|\n|'+'---|'*len(headers)+'\n'+''.join('|'+ '|'.join(map(str,row))+'|\n' for row in rows)
def rate(n,d):return f'{n}/{d} ({n/d:.1%})'
def mark(x):return '✓' if x else '—'
def check(s):
 f=next(n for n in ast.parse(s).body if getattr(n,'name','')=='check_case')
 return ast.unparse(f)
def show(r):
 return ', '.join(f'{k}={r.get(k,"NA")}' for k in ('V0','V1','V2'))
def report():
 rows=list(csv.DictReader((dest/'results.csv').open(encoding='utf-8-sig')))
 servers=list(csv.DictReader((dest/'servers.csv').open(encoding='utf-8-sig')))
 idx=get(dest/'index.json')
 events=get(dest/'events.json')
 def total(k):return sum(int(r[k]) for r in rows)
 def count(k):return sum(int(r[k])>0 for r in rows)
 def span(flag):
  ev=[e for e in events if e['phase']==flag]
  return round(max(e['end'] for e in ev)-min(e['start'] for e in ev),1)
 start=get(dest/'protocol.json')['start'];end=max(e['end'] for e in events)
 names={'A':'A 冻结初稿','B':'B 本轮重跑','Cold':'C-old 历史','N':'C-new 本轮'}
 scores=[]
 for k in names:
  rec=sum(r['A_faith']=='0' and r[k+'_faith']=='1' for r in rows)
  reg=sum(r['A_faith']=='1' and r[k+'_faith']=='0' for r in rows)
  timecost='无独立记录' if k=='A' else '%.1f s'%sum(float(r[k+'_seconds']) for r in rows)
  scores.append([names[k],*[rate(total(k+'_'+v),12) for v in ['faith','detect','alarm']],rate(rec,9) if k!='A' else '基准',rate(reg,3) if k!='A' else '基准',f"{total(k+'_net'):,}",f"{total(k+'_extra'):,}",timecost])
 t=table(['方法','Faithfulness ↑','Detection ↑','False Alarm ↓','Recovery ↑','Regression ↓','含初稿净 Token','新增净 Token','累计模型耗时'],scores)
 wins=[r['case'] for r in rows if r['N_faith']>r['B_faith']];losses=[r['case'] for r in rows if r['N_faith']<r['B_faith']]
 stats=f"""正式冻结于北京时间 {dt(start)}，最后一个评分作业于 {dt(end)} 返回。控制端总历时 {end-start:.1f} 秒，在线阶段 {span('online')} 秒，评分阶段 {span('score')} 秒。表中耗时为每组各次模型调用记录的秒数之和，不等于并行墙钟。A 复用历史初稿，额外生成耗时为 0，未找到可分离的历史模型耗时。C-old 用历史 36 次修订调用。原实验的 B 为 4/12、9/12、6/12，本表 B 使用本轮 36 次重跑。所有分母均保留 12 个槽位。误拒为 Gold 或 Control 误拒的并集，恢复与退化按初稿 9 个错误和 3 个正确槽位计算。

C-new 相对同机 B 的忠实率配对胜 {len(wins)}、负 {len(losses)}、平 {12-len(wins)-len(losses)}，净 {len(wins)-len(losses):+d}。胜出槽位为 {', '.join(wins) or '无'}，落后槽位为 {', '.join(losses) or '无'}。新增净 Token 相差 {total('N_extra')/total('B_extra')-1:+.1%}。"""
 header=f"""# 判据分歧实验 · Lite12

12 个槽位全部完成。seaborn、hatch 和 mlflow 各 3 个，astropy、pytest 和 metaflow 各 1 个。按初稿表现分四层各 3 个。**C-new 没有达到相对 B 净增加 2 个忠实测试的门槛。** 这是分层机制先导实验，不能估计总体通过率或统计显著性。

{t}
{stats}

C-new 与 B 忠实率相同，少误拒 2 题、少检出 1 题。相对 A，C-new 多恢复 1 题，误拒减少 3 题，检出数量不变。G024 的恢复没有用到入选的新场景，不能归功于分歧搜索。

## 证据是否改变了测试

- 这轮提出 {total('proposed')} 个场景，形成 {total('executed')} 个去重后实际执行的新场景。{total('split')} 个新场景出现相反票，只有 {total('selected')} 个获得明确判定并进入终稿。上轮复核后有 3 个可纠错的合成行为，本轮新输入中有 {total('new_wrong')} 个暴露了可核验的初稿误判。两轮证据单位不同。
- M039 的新场景 x2 被加入工厂。它确认了原判据已有的能力，未恢复新任务。M042 的三个原输入被盲审判为违规但初稿放行，修订后仍然放行。盲审是有引文的假设，内部坐标与最终渲染之间还缺少独立证据。
- 当前更直接的瓶颈是产生可执行且能由需求裁决的新分歧。其次，修订会把不确定的判据弱化为类型检查，导致漏检继续存在。建议先验证新场景能否暴露初稿未覆盖的误判，并在原输入上检验修订后的关键断言，不据此扩展更多模块。

**留出集限制**　本轮只使用 12 个 Lite 槽位，历史 Full 238 已有 152/191 条预定留出需求的生成记录。剩下 39 条仅能确认没有命中这次历史记录。

[方法](METHOD.md) · [协议、留出审计与复跑](EXPERIMENTS.md) · [逐题与成本](RESULTS.md) · [失败与代码证据](FAILURE_ANALYSIS.md) · [数据](results.csv) · [哈希](frozen.json) · [核验](verify.py)
"""
 (dest/'README.md').write_text(header)
 metrics=table(['观察项目','实测'],[
 ['生成非空竞争检查的任务',f"{count('proposed_checks')}/12，共 {total('proposed_checks')} 个函数体（含弃权、重复和不可用逻辑）"],
 ['代码复核有独立可执行语义的任务','9/12，11 个竞争判据，见逐例复核'],
 ['原始矩阵相对 V0 呈现不同判决',f"{count('observably_distinct')}/12，{total('observably_distinct')} 个可观测差异，包含转换伪差异"],
 ['新场景提案与进入探针',f"{total('proposed')} / {total('attempted')}"],
 ['去重新输入实际运行',f"{total('executed')}，其中 3 个的两个竞争判据均执行失败"],
 ['新输入上的相反票',f"{total('split')} 个，分布在 {count('split')} 题，含语义未决"],
 ['入选新场景',total('selected')],
 ['Allowed / Forbidden',f"{total('allowed')} / {total('forbidden')}，其中新场景 {total('new_allowed')} / {total('new_forbidden')}"],
 ['Unknown / Inapplicable',f"{total('unknown')} / {total('inapplicable')}，未送审行另计"],
 ['终稿哈希变化',f"{total('changed')}/12，含仅形式变化"],
 ['回放误判纠正',f"{total('fixed')}/{total('wrong')}，新增回放误判 {total('replay_regressions')}"],
 ['官方恢复与退化',scores[-1][4]+'、'+scores[-1][5]]])
 per=table(['案例','A','B','C-old','C-new','提议','执行新输入','相反票','入选','改稿'],[[f"[{r['case']}](cases/{r['case']}/CASE.md)",*[idx[r['case']]['verdict'][k] for k in names],r['proposed'],r['executed'],r['split'],r['selected'],mark(int(r['changed']))]for r in rows])
 fleet=table(['主机','峰值槽位','峰值模型调用','生成/评测','失败尝试','成功调用','新增净 Token','活动跨度 s'],[[s['host'],s['peak_slots'],s['peak_model_calls'],s['online']+'/'+s['score'],s['failed'],s['model_calls'],s['net'],s['busy_span_s']] for s in servers])
 (dest/'RESULTS.md').write_text(f"""# 逐例结果与机制统计

{t}
{stats}

## 逐例

{per}
## 机制统计

{metrics}
每个 x 行的两次判决一致才可用于新输入分歧。每个判据组最多贡献两个独立相反票方向。原始矩阵标记保留模型与程序的原判断，包含误读和观测序列化缺陷。复核未回写生成过程或官方分数。

## 三机成本

{fleet}
正式在线每题两个臂各 3 次模型调用，共 72 次。峰值按同一主机上调用区间重叠计算，槽位峰值按控制器作业重叠计算。另有连通性 6 次、23,714 净 Token，技术验证 15 次、160,275 净 Token，均不混入正式对照。正式重试见 [作业记录](events.json)，调用级用量见 [逐次成本](calls.csv)。没有收到用量的失败尝试不能推算。

[逐题 CSV](results.csv) · [服务器 CSV](servers.csv) · [核验脚本](verify.py)
""")
 for r in rows:
  case=r['case'];p=dest/'cases'/case;rs=get(p/'matrix.json');n1=get(p/'N1.json')['reply'];n3=get(p/'N3.json')['reply']
  wanted=[x for x in rs if x['id'][0]=='x' or x['wrong'] or x['selected']]
  details='\n'.join('#### '+x['id']+'\n\n```python\n'+n1.get(x['id'],x.get('initial',''))+'\n```\n\n'+show(x)+'。'+('判定 '+x.get('label','未送审')+'。')+'执行观察 '+json.dumps(x.get('facts',x.get('error','')),ensure_ascii=False)[:650]+'\n\n' for x in wanted) or '本题没有产生新输入，原有输入见完整矩阵。'
  logic='\n'.join('### '+names[k]+'\n\n```python\n'+check((p/(k+'.py')).read_text())+'\n```\n' for k in ['A','B','N'])
  (p/'CASE.md').write_text(f"""# {case}

{table(['方法','官方结果'],[[names[k],idx[case]['verdict'][k]] for k in names])}
## 固定需求原文

{(p/'requirement.txt').read_text()}

## 输入与观察

{details}
## 原判据与修订后的执行代码

{logic}
## 模型自述与核对入口

{n3['reason']}

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 {str(idx[case]['issues'])[:320]}。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
""")
 shutil.copy('FAILURE_ANALYSIS.md',dest)
if __name__=='__main__':
 aggregate();release();report()
