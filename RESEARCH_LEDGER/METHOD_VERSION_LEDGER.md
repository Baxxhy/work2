# 方法与代码版本谱系

## 重要说明

历史方法不是单线版本升级。Triad、BoundaryTest、OpenHands Lite200、反事实证据搜索分别探索不同机制。后续讨论必须说清楚引用的是哪一条方法线，不能笼统称“上一版”。

## 1. 方法家族

| 方法家族 | 核心设计 | 代码入口 | 实验判断 |
|---|---|---|---|
| Native Codex baseline | 原生 Coding Agent 生成测试 | `repro/specguardbench/`、`specduel_lite/native_luna_1230/` | 强基线，必须保留 |
| Triad v1 | 需求、源码、测试三方交互与修订 | `triad/` | G 组从 55 降到 38，不能直接继续作为最终方法 |
| BoundaryTest | 判别边界搜索、反事实执行和失败归因 | `boundary_test/` | 6 题机制信号，20 题无净增；停止扩大该版 |
| OpenHands Lite200 | OpenHands SDK 主 Agent + 独立角色调用 + 四格交叉检查 | `specduel_lite/oh_contrast_lite200/` | 当前运行底座；T0 较强，T0→T2 退步 |
| Counterfactual Evidence Lite12 | 竞争行为/判据、执行证据、需求核验 | `20270101-110621-反事实行为证据实验-Lite12/` | B 有局部恢复，C 未增加收益 |
| Criterion Disagreement Lite12 | N1 竞争判据与场景，N2 独立核验，选择证据后修订 | `20270101-145101-判据分歧实验-Lite12/` | C-new 与 B 净增为 0 |
| Selector Lite5 | 修复候选证据选择门槛 | `20270101-192012-修复反例选择实验-Lite5/` | 未找到同时满足语义有效和初稿误判的新证据；B/C 相同 |
| G036 positive control | 真实 helper 调用观测 + 合成绕过变异 | `20270101-正向控制实验-G036/` | 观测/合成控制成立，盲链路失败 |
| G072 candidate | 试图构造全局配置义务正向控制 | `20270101-正向控制实验-G072/` | 因需求裁决 Unknown 已否决 |

## 2. OpenHands Lite200 的实际架构

代码入口：
- [oh_engine.py](../specduel_lite/oh_contrast_lite200/oh_engine.py)：创建 OpenHands SDK `Agent` 和持久 `Conversation`，注册工具，运行主会话。
- [protocol.py](../specduel_lite/oh_contrast_lite200/protocol.py)：主流程、需求状态、场景、交叉执行、候选快照和两轮修订。
- [review.py](../specduel_lite/oh_contrast_lite200/review.py)：定义 Spec、Locator、Planner、Challenge 的结构化角色调用。
- [roles/](../specduel_lite/oh_contrast_lite200/roles/)：各角色的 system/task 提示。
- [test_openhands.py](../specduel_lite/oh_contrast_lite200/test_openhands.py)：离线测试真实 SDK 工具分发和持续对话，不调用模型。
- [PLAN.md](../specduel_lite/oh_contrast_lite200/PLAN.md)：实验信息边界与执行流程。
- [RESULTS.md](../specduel_lite/oh_contrast_lite200/RESULTS.md)：200 份实验指标和成本。

### 它到底有几个 Agent？

准确描述是：

- **一个真正运行在 OpenHands SDK 中的主 Agent：Test。** 它拥有持久会话、终端、文件编辑器、任务跟踪器和自定义工具，负责仓库探索、输入构造、编写测试和执行。
- **四个独立上下文的结构化 LLM 辅助角色：Spec、Locator、Planner、Challenge。** 它们由 `Roles.ask()` 通过 `channel.ask()` 调用，具有各自提示和输出 schema，但没有各自独立的 OpenHands Agent/Conversation 运行时。
- 因而论文描述应写成“一个 OpenHands 主 Agent + 四个独立角色调用”，不能写成“五个自主 OpenHands Agent”。

### 各角色实际职责

| 角色 | 可见信息 | 实际职责 |
|---|---|---|
| Spec | 初始阶段只看需求原文 | 提取精确引文、前提、必须结果、区分场景和自由度 |
| Locator | 需求理解、候选符号图和仓库记录 | 选择行为所有者、调用链和可能绕过路径 |
| Planner | 需求义务、入口选择、真实测试示例和试跑结果 | 生成可执行区分场景和探针 |
| Test（OpenHands 主 Agent） | 需求、源码仓库、执行工具和反馈 | 自主探索、写 `build_cases/check_case`、执行和修订 |
| Challenge | 需求、契约、接口、候选测试的导入与输入构造；不看实现和原检查器 | 独立提出替代场景/检查，挑战测试泛化能力 |

### 四格交叉执行

当前实现的核心不是“代码变异 Agent 自动修改生产源码”，而是交叉测试输入与检查器：

- A：原测试自己的输入 + 原检查；
- B：原测试输入 + 独立 Challenge 检查；
- C：独立输入 + 原测试检查；
- D：独立输入 + 独立检查。

这些结果用于定位输入与判据分歧，不自动构成需求真值。源码上通过/失败也不能单独裁决语义正确性。

## 3. 后续三角色架构的映射建议（未冻结）

若保留你提出的 Requirement / Code / Test 三个逻辑角色，可先按以下方式映射到 OpenHands：

1. **Requirement Agent：** 保留 Spec 的独立需求阅读；在执行后接收匿名事实进行 Allowed / Forbidden / Unknown 裁决。
2. **Test Agent：** 以现有 OpenHands 主 Agent 为基础，保留仓库探索、终端、编辑和持久上下文。
3. **Code/Challenge Agent：** 合并 Locator、Planner、Challenge 中与行为所有者、竞争解释和区分场景相关的能力。它是否需要读取源码、是否能生成受控替代实现，应作为方法设计变量，不在未验证前固定。

先复用已有工具与会话管理，再决定三个角色是否需要独立 OpenHands Conversation。不能为了形式上凑三个 Agent 而重复创建上下文。

## 4. 当前推荐的工程起点

以 `oh_contrast_lite200` 为基线分支，保留其：
- 网络隔离仓库容器；
- OpenHands SDK 工具分发；
- 持久 Test 会话；
- 官方 `build_cases/check_case` 接口；
- 需求独立读取；
- 候选代码快照和官方评分流程。

不直接沿用其最终修订策略，因为 T0→T2 的 Faithfulness 净下降 3/200，且误拒增加。下一版应先针对修订阶段做小范围、可单独消融的改进。


## 5. 对 OpenHands 代码的关键控制流审计

这几处实现细节会直接影响下一版方法设计：

1. **Spec 只做初始需求建模。** `review.py` 第 42–46 行限制 `role=='spec'` 只能在 `phase=='initial'` 调用；`protocol.py` 第 105–112 行在 `begin()` 中生成 H0。后续没有把执行分歧交回 Spec 角色独立裁决的调用。
2. **需求理解更新没有独立语义裁决门槛。** `protocol.py` 第 227–236 行把 `disagreements` 或 `new_paths` 作为更新 H.refinements 的触发条件。代码注释也提醒路径新颖性和判决冲突本身不代表正确性。
3. **Challenge 不是源码变异 Agent。** `review.py` 第 46–47 行限制 Challenge 只能接收 entry、contract、interface、setup_error；`protocol.py` 第 200–205 行向它传递接口摘要，不传源码实现体和原始 check_case。它生成独立测试/检查来交叉验证，不负责修改源代码构造真实实现变体。
4. **修订采纳由 Test 主角色决定。** `protocol.py` 第 261–270 行对可执行候选记录 `adopt=True`，依据写为“executable revision chosen by Test”。若入口相同，会回放旧输入并记录 regression，但该回放结果没有作为阻止采纳的硬门槛；若入口变化，则不执行这段同入口回放。
5. 因此，当前 OpenHands 实验还没有实现“Requirement Agent 对执行证据独立裁决，再决定是否更新 H 和采纳测试”的完整闭环。

这构成一个明确的、可测试的结构性缺口，但**不能直接认定它是全部 11 个 Faith regression 的原因**。需要逐题源码差异或受控消融确认。
