from stats import *
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Alignment,Font,PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
w=Workbook();w.remove(w.active)
def sheet(name,cols,widths):
 s=w.create_sheet(name);s.append(cols.split());s.freeze_panes='C2'
 for j,v in enumerate(widths,1):s.column_dimensions[get_column_letter(j)].width=v
 return s
def put(s,vals):
 s.append([ILLEGAL_CHARACTERS_RE.sub('',v) if isinstance(v,str) else v for v in vals])
 for cell in s[s.max_row]:
  if cell.data_type=='f':cell.data_type='s'
names=dict(gold='拒绝标准正确实现',pass_='通过',cross='仅被对照实现淘汰',miss='正误均通过',error='评分报错',broken='测试损坏')
names['pass']='通过'
notes={235:'需求指项目所在目录，M 的预期值使用父目录名，恰与变异一致。',179:'两侧都仅用位置参数，未测试 f= 关键字。',248:'G 未包含反斜杠加竖线。M 包含该输入，但允许两种输出。',265:'M 测到 1.0，又要求 NaN 触发指定异常，Gold 在 NaN 上被拒。',121:'S71 对照把含 None 的上下限交换，两侧检查限值时都拒绝它，需复核对照有效性。',147:'M 按右行分块验证，接受改变左行次序的变异。',125:'M 对 tight 引擎的期望元组与变异重排一致。',215:'M 自行补入 requires 空列表，与变异一致。',245:'M 和变异都只替换第一个连字符。',137:'M 对非 object 数组预期 None，与变异一致。',6:'M 从绑定参数读取变异名 klass。',213:'M 使用变异参数名 plugins。',241:'M 使用 environment 关键字，需求签名写 env。',253:'M 从绑定参数读取变异参数名 target_cols。'}
s=sheet('配对结果','Full行号 函数 原生G 原生M 定位G 定位M 原生Both 定位Both 定位后的配对结果 人工复核摘要 需求原文 文件 实例 规格',[12,35,22,22,22,22,12,12,20,55,75,50,65,10])
t=sheet('给位置的执行证据','Full行号 输入 结果 标准版 变异版 控制版本结果 标准版首错 变异版首错 对照首错 官方触发条件 变异补丁 模型生成测试 实验槽位 文件路径出现在命令 函数定义出现在输出',[12,10,24,20,20,44,45,45,50,60,65,80,18,20,20])
u=sheet('口径','项目 说明',[27,105])
for k,v in [('样本','Full 的 238 条严格单函数匹配样本。编号为 full_set.jsonl 行号。每道题四次独立生成。'),('G 和 M','生成时可见的实现分别是正确和变异版本。生成后同一份测试分别评测标准版、变异版和对照版。'),('配对结果','Both 要求 G 和 M 生成的测试均取得 Faith。M209_location 评分报错，计为失败。'),('归因优先级','先识别评分报错及损坏，再按标准版被拒、标准和变异均通过、仅被对照淘汰、通过分类。类别互斥。'),('执行证据','首错取自评测器原始输出。对照按需求编号列出。触发条件取自官方 proof，不能说明模型是否实际触发。'),('操作记录','只匹配命令里的路径及命令输出中的同名 def。无法证明读懂了函数，也可能出现同名函数。'),('人工复核','人工摘要仅覆盖选定案例。其余为执行结果分类。长文本可在编辑栏展开。')]:put(u,[k,v])
for i,r in R.items():
 f,g=A[i]['mapping'][0];x=X[i]
 pair={(True,True):'均通过',(True,False):'仅 G 通过',(False,True):'仅 M 通过',(False,False):'均失败'}[r['Gl']['faith'],r['Ml']['faith']]
 put(s,[i,g,*[names[c(i,a)] for a in ['Gn','Mn','Gl','Ml']],int(ok(i,'n')),int(ok(i,'l')),pair,notes.get(i,''),x['spec']['text'],f,x['instance_id'],x['spec']['spec_id']])
 for a in ['Gl','Ml']:
  b=r[a];p=b['proof'];cs=[k for k in p if k.startswith('control')]
  put(t,[i,a[0],names[c(i,a)],b.get('gold_kind'),b.get('mutant_kind'),'\n'.join(k+' '+p[k]['kind'] for k in cs),*[p.get(k,{}).get('error') for k in ('gold','mutant')],'\n'.join(k+' '+p[k]['error'] for k in cs if p[k]['error']),x['proof']['trigger_condition'],x['mutant_patch'],b['code'],b['slot'],b['path'],b['definition']])
for sh in w:
 sh.auto_filter.ref=sh.dimensions;sh.sheet_view.showGridLines=False
 for n,row in enumerate(sh.rows,1):
  sh.row_dimensions[n].height=32 if n==1 else (92 if sh==t else 54)
  for cell in row:
   cell.font=Font(name='Calibri',size=11,bold=n==1,color='FFFFFF' if n==1 else '183249')
   cell.alignment=Alignment(vertical='center',wrap_text=True)
   cell.fill=PatternFill('solid',fgColor='15435B' if n==1 else 'DAF4E8' if cell.value=='通过' else 'FCE4D9' if cell.value=='拒绝标准正确实现' else 'EEF5FA' if n%2==0 else 'FFFFFF')
w.save('diagnosis_238.xlsx')
print([(ss.title,ss.max_row) for ss in load_workbook('diagnosis_238.xlsx',read_only=True)])
