# RITE v1 的实现与验证边界

主进程继续使用 OpenHands SDK 的 Agent、Conversation、Terminal、FileEditor、TaskTracker 和原 Locator/Planner。NativeBridge 通过原生 Codex CLI app-server 传输工具请求，独立角色使用同一 CLI 的隔离线程。对每个任务只创建一个 OpenHands Conversation。执行代码只在无网的临时测试容器中运行。历史入口 launch.py 仍可用，RITE 使用 rite_run.py。

```mermaid
flowchart TD
 R[固定需求] --> I[Spec 一次抽取并哈希冻结]
 I --> T[OpenHands 定位、计划与测试初稿]
 T --> X[Challenge 合法变体及违规触发各一例]
 X --> E[两次独立进程执行相同构造器]
 E --> J[Requirement 匿名核验]
 I --> J
 J --> W[Allowed / Forbidden / Unknown]
 W --> U[OpenHands 候选修订]
 U --> S[新增断言审查及新旧测试回放]
 W --> S
 S --> B[B 采用可执行候选]
 S --> C{C 满足全部条件}
 C -->|是| K[采纳候选]
 C -->|否| P[保留上一版]
 K --> F[冻结代码]
 P --> F
 B --> F
 F --> O[原官方评分器]
```

## 约束与挑战

Spec 的输出通过连续原文匹配后规范化为字符串，保留 obligation_id、original_requirement_quote、precondition、required_behavior、forbidden_behavior、unspecified_behavior、observable_evidence。空信息记 Unknown。保留 id、quote 等旧字段兼容 Planner。每次发放副本，复核和结束时检查哈希，禁止用新发现改写需求。

Challenge 首次审核时提出两个方向的真实输入。它只看需求、合同、入口和构造接口。构造失败单列，方向只代表搜索意图，不能由意图推出标签。可执行构造器搭配无断言目标调用，独立进程复现两次。保存实参与调用后状态、返回、异常和调用次数。Requirement 只接收固定合同与随机编号观测，不看程序源码、方向、假设、V0 和评分。引用必须匹配条款，理由非空，同事实冲突、未能复现和无依据裁决回到 Unknown。观测基于有限长度 repr 和 Python 调用跟踪，不能证明未记录的副作用，也不能保证语义核验无误。

## 修订决策

初稿有效后至多两次正式修订。旧输入构造器在新进程中与候选 check_case 组合，由验证脚本按相同目标、调用、执行前后状态、输出和异常比较。无法匹配的已裁决行为记 E，阻止 C 采纳。Unknown 不参与硬门控。通过 AST 多重集找出新增 assert、raise 及常用断言调用，由隔离的条款审查线程根据模块上下文核对原文、ID 和理由，测试作者自报的引用不算通过。动态生成的断言、未改变断言语句但改变其依赖等情形可能逃过静态检查。

只有全部已核验行为符合方向，候选执行与绑定正常，新增检查均有依据，并且至少纠正一次已知误判或命中一条此前未正确检查的义务，C 才采纳。B 执行同一审计流程并记录门控结论，采用可执行修订。独立模型裁决是带来源的可错证据，官方结果来自另行隔离评测。

## 观测修复与离线过滤

首轮只记录调用与返回，裁决响应是不限行数的列表。修复版使用按匿名 ID 分配的必填字段，每项只允许一份裁决。每个构造器还提供独立的 observe 函数，在目标调用后使用真实消费者补充观测。记录原始结果和 effect，要求两次执行一致。每次回放将候选检查与中性观察分别放在新进程运行，避免提前消费迭代器。

修复版抽查发现次级探针的异常可能被误当作行为证据。进入正式冻结前只增加了保守的异常过滤，见 evidence_gate.probe_fault，覆盖次级观测中的类型、属性、导入、名称和文件缺失错误。即使某些异常合法也不提升为硬证据。该单独变化在所有已保存裁决上离线重放，未重写冒烟结果。

## 指标与消融

A 复用同一槽位的历史 T2。B 与 C 是独立抽样，B 同时是取消门控的消融。D 是在 C 的候选集合上取消独立裁决的保守离线消融。全部标签退回 Unknown 后不可能有经过核验的收益，故输出确定地等于 C 的 T0，直接使用其官方评分。D 没有独立运行新的 Agent，也不估算成本。它无法衡量另一种裁决器或重新生成的效果。

Faith、Detect、Gold、Cross 按槽位计数。coverage 为已裁决且最终回放正确并命中检查行的不同义务数除以冻结义务数，是观察下界。合法误拒和违规漏检分母分别是最终可匹配的该类见证，不可比另列。accepted 为采纳次数除以正式修订数。recovery 和 regression 为官方 T0 到 T2 在未通过和已通过槽位中的恢复率与退步率。净 Token 为输入减缓存加输出，elapsed 是各轨迹耗时之和，tools 为 OpenHands ObservationEvent 数。历史 A 无 RITE 见证，缺失值不补零。各组独立生成证据，不能把见证误差直接当作共享测试集上的因果效应。
