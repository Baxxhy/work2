# 历史实验总账

本表按实验家族整理。它们是并行探索路线，不应被误读为一条严格线性的版本升级链。所有历史目录和提交保持原样。

## 1. 实验总览

| 实验家族 | 代码/结果入口 | 数据与条件 | 主要结果 | 当前结论 |
|---|---|---|---|---|
| SpecGuardBench 原生复现与输入替换 | [evidence](../evidence/失败分析/失败分析.md)；[repro](../repro/specguardbench/) | Lite 100；正确 G、错误 M、遮蔽 H | 历史原生 Faith：G 55/100、M 39/100、H 40/100 | 建立基线；不同运行提示和预算不可随意做因果比较 |
| 三方验证 v1 | [triad](../triad/README.md)；[结果](../triad/lite-v1-results.md) | Lite G/M 各 100 | G 55→38；M 39→39 | 第一版流程未改善；G 明显退步，不能作为有效方法版本 |
| BoundaryTest | [方法](../boundary_test/METHOD.md)；[结果](../boundary_test/RESULTS.md) | 6 题机制验证 + 20 题开发实验 | 20 题同初稿配对：G 5→5，M 2→2；没有一题从未达标变达标 | 保留研究问题，停止扩大该版本 |
| Full 238 场景代理 | [说明](../specduel_lite/scenario_agent238/README.md) | 238 个函数映射一致任务，G/M 各运行；Codex 自定义控制器，未使用 OpenHands SDK | 代码已归档；本总账尚未导入完整结果表 | 不能把它称为 OpenHands 实验；后续如需引用先补齐结果审计 |
| OpenHands Lite200 | [方案](../specduel_lite/oh_contrast_lite200/PLAN.md)；[结果](../specduel_lite/oh_contrast_lite200/RESULTS.md) | Lite 100 个需求，每题分别展示 G/M，共 200 次运行 | T0：G 55/100、M 45/100；终稿：G 53/100、M 44/100 | 当前选定的运行底座；初稿较强，修订阶段未带来净收益 |
| 反事实行为证据 Lite12 | [逐例结果](../20270101-110621-反事实行为证据实验-Lite12/逐例结果-01-01.md) | 12 个开发槽位 | A 3/12，B 4/12，C 3/12；B 检出 9/12，C 6/12 | B 有 1 个恢复，C 无额外收益；候选大量未通过核验/回放 |
| 判据分歧 Lite12 | [结果](../20270101-145101-判据分歧实验-Lite12/README.md)；[失败分析](../20270101-145101-判据分歧实验-Lite12/FAILURE_ANALYSIS.md) | 12 个开发槽位 | A 3/12，B 4/12，C-new 4/12；C-new 相对 B 净增 0 | C-new 少 2 个误拒，但少检出 1 个；没有净 Faithfulness 收益 |
| 修复选择器 Lite5 | [结果](../20270101-192012-修复反例选择实验-Lite5/README.md) | 5 个分层开发槽位 | A 1/5，B 2/5，C 2/5；B/C 五题终稿哈希全部相同 | 没有新场景同时通过核验并暴露初稿错误；不能证明选择器修复提升方法 |
| G036 正向控制 | [结果](../20270101-正向控制实验-G036/README.md)；[失败分析](../20270101-正向控制实验-G036/FAILURE_ANALYSIS.md) | 单题盲实验 + 合成正向控制 | 官方 A/B/C Faith 均 0/1；B/C 仅消除误拒，未检出目标变异 | 观测器和预注册合成控制可行；盲发现到修订链路失败 |
| G072 正向控制候选 | [说明](../20270101-正向控制实验-G072/README.md) | 单题候选，后弃用 | 独立语义核验为 Unknown | 已否决，不得运行或当作成功实验 |

## 2. OpenHands Lite200：当前最重要的既有基线

### 官方指标

| 源码条件 | 阶段 | Faith | Detection | Gold 误拒 | Cross 误拒 |
|---|---|---:|---:|---:|---:|
| G | 原生 SDK | 52/100 | 59 | 5 | 11 |
| G | OpenHands T0 | 55/100 | 66 | 8 | 12 |
| G | OpenHands T2/终稿 | 53/100 | 69 | 10 | 17 |
| M | 原生 SDK | 40/100 | 61 | 22 | 24 |
| M | OpenHands T0 | 45/100 | 55 | 12 | 14 |
| M | OpenHands T2/终稿 | 44/100 | 58 | 18 | 19 |
| G+M | 原生 SDK | 92/200 | 120 | 27 | 35 |
| G+M | OpenHands T0 | 100/200 | 121 | 20 | 26 |
| G+M | OpenHands T2/终稿 | 97/200 | 127 | 28 | 36 |

G/M 的 Gold 和 Cross 误拒可能重叠。Faithfulness 按官方口径，不可从表格简单相减推算。

### T0 到 T2 的逐题变化

基于归档的 `stage_scores.csv` 与 `cases.csv` 离线重算：

| 条件 | T0 达标 | T2 达标 | 退步 | 恢复 | 净变化 |
|---|---:|---:|---:|---:|---:|
| G | 55 | 53 | 5 | 3 | -2 |
| M | 45 | 44 | 6 | 5 | -1 |
| 合计 | 100 | 97 | 11 | 8 | -3 |

11 个退步中：
- 9 个是 T2 新增 Gold/Cross 误拒；
- 2 个是 T2 丢失原有 Detection；
- 8 个恢复中，5 个来自 Detection 变为检出，3 个来自 Gold/Cross 误拒消除。

这揭示了 OpenHands 修订的主要权衡：Detection 从 121 增至 127，但 Gold rejection 从 20 增至 28，Cross rejection 从 26 增至 36，最终 Faith 从 100 降至 97。

退步任务编号：
- G：G004、G008、G009、G068、G080；
- M：M003、M008、M028、M050、M055、M061。

恢复任务编号：
- G：G041、G061、G081；
- M：M032、M037、M043、M059、M071。

这些编号是后续回溯的入口，不代表已知根因。当前归档包含逐阶段哈希和汇总 CSV，但没有完整逐轮模型消息及每份测试源代码，因此不能仅凭 CSV 将每个退步归因到某个 Agent 或某条提示。

### 成本与配对统计

- OpenHands 平均净 Token：54,228；原生 SDK：22,702；约 2.39 倍。
- T0→T2：G 5 退步/3 恢复；M 6 退步/5 恢复。
- SDK→终稿：G 净增 1/100，配对 p=1.000；M 净增 4/100，配对 p=0.557；合计净增 5/200，p=0.511。
- T0→T2 合计净下降 3/200，不能把 SDK→终稿的 +5 全部归因于修订机制，因为初稿已经带来大部分差异。

## 3. 证据等级

- **官方评测结果：** 由 SpecGuardBench 官方评分器产生，可用于对应实验条件的结果报告。
- **冻结后合成回放：** 仅证明特定控制变异/观测器/选择器在预设样例上工作，不能计入官方 Detection 或 Faithfulness。
- **盲实验模型判断：** 需要执行事实、需求引文和独立核验支持；LLM 标签本身不是真值。
- **离线复算：** 可核对历史分数、哈希、选择条件和逐题变化，不等于重跑模型。
- **推测性根因：** 需要原始轨迹或新的对照实验，不能写成已经确认的事实。

## 4. 分支与提交索引

| 分支/提交 | 归档内容 |
|---|---|
| [main / ba1bd0a](https://github.com/Baxxhy/work2/commit/ba1bd0a114c38b9919565d6c69bda91138845aa3) | SpecGuardBench Lite 复现、输入替换、三方验证 v1、历史证据 |
| [BoundaryTest / b73b65d](https://github.com/Baxxhy/work2/commit/b73b65db7589d696cb75eeb06e3dfb57bd168e6b) | BoundaryTest 机制和开发实验 |
| [OpenHands / 6a460b2](https://github.com/Baxxhy/work2/commit/6a460b26126fe98e4ff45881d935a7c9e10a08dd) | OpenHands Lite200 完整实现和结果汇总 |
| [Full238 / bb3e3a6](https://github.com/Baxxhy/work2/commit/bb3e3a606667ebc6348a078163af8773212f9a9a) | Full238 场景代理和历史检索 |
| [Counterfactual Lite12 / 40f6b63](https://github.com/Baxxhy/work2/commit/40f6b63624448929f53d512f8e1604f7cb97a947) | 反事实行为证据 Lite12 |
| [Disagreement Lite12 / 27f0e6d](https://github.com/Baxxhy/work2/commit/27f0e6d179a3dddada138ab4eb463bc2bd92d153) | 判据分歧 Lite12 |
| [Selector Lite5 / ccd389b](https://github.com/Baxxhy/work2/commit/ccd389bcada826408b8b4985e391228092bfcc44) | 选择器修复五题实验 |
| [G036 / 4ca0bdf](https://github.com/Baxxhy/work2/commit/4ca0bdf38e4b26f52f9fd8087c24916357e94e65) | G036 正向控制与盲实验 |
| [G072 / 76d1a46](https://github.com/Baxxhy/work2/commit/76d1a4694c242298068c6d528cfb78c7cb591deb) | G072 候选因 Unknown 被弃用 |

本分支从 G072 归档分支派生，新增的只是研究管理文件，没有修改任何历史实验代码或评分结果。


## 5. OpenHands 修订阶段的进一步离线审计

已从 `stage_scores.csv` 和 `cases.csv` 分别重算 T0→T1、T1→T2，不只比较初稿与终稿。

### 阶段级变化

| 转换 | Faith recovery / regression | Detection 增加 / 减少 | Gold rejection 新增 / 消除 | Cross rejection 新增 / 消除 |
|---|---:|---:|---:|---:|
| T0→T1 | 7 / 9 | 7 / 3 | 3 / 8 | 5 / 12 |
| T1→T2 | 2 / 3 | 2 / 0 | 0 / 3 | 1 / 4 |
| T0→T2 | 8 / 11 | 9 / 3 | 3 / 11 | 5 / 15 |

这里的“新增/消除”分别表示相应布尔错误标记从 False→True 和 True→False。各列可以重叠，不能相加为独立任务数。

### 各阶段 Faith 变化任务

| 转换 | G 退步 | G 恢复 | M 退步 | M 恢复 |
|---|---|---|---|---|
| T0→T1 | G004、G009、G013、G080 | G041、G061、G081 | M003、M008、M028、M050、M061 | M032、M037、M059、M071 |
| T1→T2 | G008、G068 | G013 | M055 | M043 |

T0→T2 的最终唯一退步与恢复清单见本页第 2 节。G013 在第一轮退步、第二轮恢复，因此不属于 T0→T2 最终退步。

### 当前可得出的结论

1. 大部分阶段级波动发生在第一次修订 T0→T1：Faith 9 退步、7 恢复。
2. 第二次修订 T1→T2 的变化较少：Faith 3 退步、2 恢复。
3. 两轮整体增加 Detection，但同时增加 Gold/Cross rejection，最终 Faith 下降。
4. 聚合记录能够确认结果变化，不能确认是哪一条模型建议、哪一个断言改动造成变化。

### 原始证据缺口

GitHub 归档中的 `frozen.json` 保存各稿哈希，`cases.csv` 保存逐题汇总和角色成本，`stage_scores.csv` 保存逐稿官方指标。当前公开树没有逐题 T0/T1/T2 测试源代码快照，也没有完整 OpenHands 对话/工具轨迹。因此，G004 等任务的指标变化已确认，具体语义根因尚未确认。需要检查原实验服务器的运行目录；若原始快照已不存在，不能通过猜测补齐。


### OpenHands 机制执行覆盖

`RESULTS.md` 还记录了角色与工具实际触发情况（每行分母 100）：

| 证据 | G | M | 合计 |
|---|---:|---:|---:|
| 五角色均有记录 | 99 | 100 | 199/200 |
| 定位工具调用 | 100 | 100 | 200/200 |
| 场景试跑成功 | 83 | 90 | 173/200 |
| Challenge 工具调用 | 99 | 100 | 199/200 |
| 四格交叉执行可用 | 75 | 76 | 151/200 |
| 检查分歧 | 20 | 37 | 57/200 |
| 需求理解 refinement | 28 | 49 | 77/200 |
| 至少采纳一次修订 | 85 | 81 | 166/200 |
| 更换入口 | 1 | 2 | 3/200 |

这些是共用一条 OpenHands 主轨迹的执行统计，不是各角色的独立消融结果。它们不能说明去掉某个角色会怎样，也不能把“发生分歧/更新 H”直接等同于有效需求证据。

### 原始轨迹的预期存放位置

代码明确规定：
- `scope.py`：`ROOT = Path(__file__).resolve().parent`；
- `launch.py`：`OUT = ROOT/'out'`，`JOURNALS = ROOT/'journals'`；
- `launch.py::collect()` 从 worker 回收 `trace.jsonl`、`end.json`、`run.log`；
- `OUT/*.json` 保存每题的阶段代码快照和轮次记录；
- `report.py` 从 `JOURNALS/<key>/trace.jsonl` 重算角色、工具、修订与成本统计。

因此，原始轨迹不是理论上无法保存；它们应当存在于**当时运行 launch.py 的控制端 checkout** 的 `specduel_lite/oh_contrast_lite200/journals/` 和 `out/`。当前 GitHub 公开树没有这些运行产物。下一步应先检查原控制端工作目录及三台机器上可能保留的 checkout/备份，不要重新运行模型。
