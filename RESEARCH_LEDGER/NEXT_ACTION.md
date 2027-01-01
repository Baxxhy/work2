# 当前唯一下一步

## 当前状态

- [x] 确认研究重点：Agent 方法改进。
- [x] 确认运行底座：OpenHands SDK。
- [x] 找到并审计已有 OpenHands Lite200 实验。
- [x] 从 `stage_scores.csv` 与 `cases.csv` 离线重算 T0→T2 的逐题恢复/退步。
- [ ] 完成 OpenHands 退步案例的逐轮机制归因。
- [ ] 冻结下一版方法假设。
- [ ] 做最小机制消融。
- [ ] 再决定是否扩大样本。

## 本轮已获得的关键结果

OpenHands Lite200 中，T0→T2 有 11 题退步、8 题恢复，Faith 净下降 3/200。9 个退步伴随 Gold/Cross 误拒增加，2 个退步丢失 Detection。恢复中 5 个增加 Detection，3 个减少误拒。

这说明下一步应重点检查**为什么修订提高了部分 Detection，却扩大了合法行为误拒**。目前不能仅凭聚合 CSV 把根因归到 Spec、Challenge 或 Test 角色。

## 第一步：只做离线审计，不调用模型

目标文件：
- `specduel_lite/oh_contrast_lite200/stage_scores.csv`
- `specduel_lite/oh_contrast_lite200/cases.csv`
- `specduel_lite/oh_contrast_lite200/frozen.json`
- `specduel_lite/oh_contrast_lite200/protocol.py`
- `specduel_lite/oh_contrast_lite200/review.py`
- `specduel_lite/oh_contrast_lite200/roles/*`

要完成：
1. 对 11 个退步和 8 个恢复逐题比较 T0/T1/T2 的代码哈希与评分格。
2. 区分首轮修订和第二轮修订分别造成的变化。
3. 统计每题是否调用 Spec/Locator/Planner/Challenge、是否有场景试跑成功、是否有判据分歧、是否更新 H、是否改变入口、是否发生候选回放。
4. 检查 `cases.csv` 是否有足够字段解释变化；当前公开归档没有完整逐轮模型消息和测试源代码，若无法归因，明确标记“证据不足”，不要推测。
5. 形成一张逐题表：T0→T1→T2 的 Faith/Detect/Gold/Cross，修改类型，证据来源，根因置信度。

## 第二步：根据审计结果提出一个可证伪假设

只允许提出一个本轮核心假设。例如（尚未批准）：

“修订阶段的主要风险是为了增加违规检出而泛化/新增断言，未充分验证需求允许的替代行为；在修订准入时加入同输入的合法行为反例回放，可以降低 Gold/Cross 误拒，同时保持检测能力。”

这个假设必须由逐题审计支持。如果 11 个退步并非主要由断言过严导致，应更换假设。

## 第三步：最小离线回放

先从已有保存的候选/代码快照中挑选：
- 至少 2 个“新增误拒”案例；
- 至少 1 个“丢失 Detection”案例；
- 至少 1 个“成功恢复”案例。

固定候选测试，不调用模型，比较：
- 原有选稿规则；
- 仅要求当前源码通过的规则；
- 加入合法替代行为反例的规则；
- 保留原始 Detection 支撑的规则。

如果公开仓库缺少候选代码或完整轨迹，先记录数据缺口，不要重新跑 200 题来补资料。只有离线材料不足以验证核心假设时，才设计新的小规模 OpenHands 实验。

## 明确禁止

- 不重新跑 Lite200。
- 不触碰 191 条留出需求。
- 不继续改 G036 的 `new=True` 选择器后立刻跑大样本。
- 不增加 Agent 角色或推理轮次来替代因果假设。
- 不把同一输入的新观测自动认定为有效反例，必须检查实现版本、执行条件、重复性和需求依据。
- 不把合成变异回放混入官方成绩。

## 下一轮实验准入条件

只有同时满足以下条件，才开始新的模型调用：
1. 有历史逐题证据支持一个明确失败机制；
2. 有一个最小可执行机制改动；
3. 有同底座 OpenHands baseline；
4. 有 Self-Refine 对照；
5. 有单机制消融；
6. 有冻结的样本、预算、成功阈值和停止条件；
7. 不使用留出集调参。

当前任务：完成第一步的逐题离线审计，并确认公开归档是否足以解释修订退步。


## 新增代码审计发现：下一步假设收敛

OpenHands Lite200 代码审计确认：
- Spec 只在 H0 阶段运行；
- 后续 H.refinements 可由分歧或新路径自动触发；
- Test Agent 决定是否采纳可执行候选；
- 旧输入回放只记录 regression，不阻止采纳；
- Challenge 是独立测试/检查生成角色，不是源码变异 Agent。

因此，当前最值得检验的候选假设是：

**H：OpenHands 多轮修订缺少独立的需求语义裁决和强制的回归准入条件，导致修订增加 Detection 的同时扩大 Gold/Cross 误拒。**

这是假设，不是已确认根因。

### 下一步的实际顺序

1. **先找原始运行材料。** 在原 OpenHands Lite200 运行目录及三台服务器工作目录中，检查是否仍有 11 个退步、8 个恢复任务的 T0/T1/T2 源代码快照、OpenHands event log、role request/response、工具执行轨迹。只做读取和校验，不重跑模型。
2. **若材料存在：** 对照每个退步任务的代码差异，定位新增/删除/放宽的断言；把断言变化映射到初始需求义务、Challenge 分歧和 H.refinements。
3. **若材料不存在：** 明确标记原实验不可做逐轮因果归因。不要声称已经找到了根因；新实验必须从一开始保存每轮完整代码、对话、工具调用和评分证据。
4. **先做最小机制验证：** 固定 OpenHands 主 Test Agent 和预算，只增加“执行后由独立 Requirement 角色对候选变化逐条裁决”的门槛；不同时修改输入搜索、角色数量、模型和轮数。
5. **再单独测试回归准入：** 对相同候选，比较无门槛采纳与回放已有合法/违规证据后的准入结果。只有第二项也有独立收益，才组合两项。
6. **开发集小样本验证后再冻结协议。** 191 条留出集仍不触碰。

### 当前停止标准

如果独立 Requirement 裁决没有减少无需求依据的新增约束，或回放准入虽降低误拒却同步丢失 Detection，则否决这条机制，不继续扩大样本。


## 原始 OpenHands 轨迹的具体恢复位置

代码审计已找到日志保存约定：

- `specduel_lite/oh_contrast_lite200/scope.py`：`ROOT` 是该脚本所在目录；
- `launch.py`：`JOURNALS = ROOT/'journals'`、`OUT = ROOT/'out'`；
- `launch.py::collect()`：每题目录回收 `trace.jsonl`、`end.json`、`run.log`；
- `OUT/<key>.json`：保存 `codes`、`stages`、`rounds` 等完整候选快照；
- `report.py::audit_events()`：从 `JOURNALS/<key>/trace.jsonl` 统计角色调用、工具事件、矩阵分歧、H refinement 和采纳决策。

所以，优先检查**当时执行 `launch.py` 的控制端 checkout** 中：
`specduel_lite/oh_contrast_lite200/journals/`、
`specduel_lite/oh_contrast_lite200/out/`、
`specduel_lite/oh_contrast_lite200/evidence-summary.json`。
控制端可能是 local、qmx 或 4x3090 中的一台；不要假设一定在本机。检查前先只读盘点，不要清理、覆盖或重新运行。

若找到文件：
- 先核对 200 个任务键、batch、slot、trace_hash、code hash 与 `cases.csv`/`frozen.json` 一致；
- 只提取 11 个退步和 8 个恢复任务的 T0/T1/T2 代码、轮次决策、Spec/Challenge/Planner/Locator 调用和工具事件；
- 生成逐题差异摘要，原始完整轨迹留在原目录，不直接上传包含源码/路径的全量日志；
- 对比新增、删除、放宽的断言，并映射到初始需求义务和具体执行证据。

若找不到：
- 记录各主机检查过的路径、时间和结果；
- 将“逐轮修订因果根因不可恢复”作为明确限制；
- 不用重新生成 200 题来伪造历史轨迹。
