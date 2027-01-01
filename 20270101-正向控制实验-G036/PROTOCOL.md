# G036 正向控制实验协议

## 1. 研究问题

当需求明确要求调用某个内部辅助方法，而当前测试只验证最终输出时，修复后的证据选择机制能否发现并利用“输出相同、内部义务未履行”的反例？

假设：
- H1：N1 能生成新的 ThemeConfig 输入，并提出关于 _html_table 调用的竞争判据。
- H2：探测器能记录真实 helper 调用次数，避免仅凭 HTML 反推调用路径。
- H3：N2 根据固定需求将 helper_calls=0 判为 Forbidden，并引用需求原文。
- H4：选择器选中该新证据，C 将 helper 调用义务落实到最终测试。
- H5：C 相对 B 是否有额外收益由实验决定。Lite12 中 B 已通过，因此若 B/C 同样通过，只能说明两者均解决该任务，不能宣称选择器带来增量提升。

## 2. 样本与规范依据

任务 G036，mwaskom/seaborn，ThemeConfig._repr_html_。

固定需求原文：

> The method uses the internal _html_table helper to generate the table rows and applies consistent styling across the display.

原始 A 检查：
- 返回值为字符串；
- HTML 包含指定高度和边框样式；
- 包含 table 标签；
- 对象中的每个键值都出现在对应 HTML 行中。

这些断言可以验证输出，却无法验证内部 _html_table helper 是否实际执行。

Lite12 官方评分中，A 未检出目标变异且误拒一个对照实现；B 检出目标变异并通过所有对照；C-new 未检出目标变异。B 已经成功，因此本轮重点是验证证据选择链路，不能预设 C 优于 B。

## 3. 预注册正例

新输入族：
- 创建 ThemeConfig；
- 将 axes.facecolor 设置为新的有效颜色值 #123456；
- 调用 _repr_html_；
- 检查最终 HTML 仍包含对象中的行和原有样式。

运行时变异：
- 将 _repr_html_ 替换为直接遍历 self.items() 并拼接同样 HTML 的实现；
- 不调用 _html_table；
- 保留 A 所检查的所有输出字符串和样式。

预期：
- 原始实现：输出符合 A，且调用 _html_table；
- 合成变异：输出同样符合 A，但 helper 调用次数为 0；
- A：两者均 Pass；
- 需求判据：helper_calls=0 应为 Forbidden；
- 选择器：只有在新输入、可比、核验标签有效且 V0 判断错误时才应选中。

fixtures/positive_control.py 使用固定输入验证上述关系。N1 请求中不得出现该 fixture、固定输入或合成变异代码。N1 必须自行提出新的输入和判据。

## 4. 观测器扩展

helper 调用属于执行过程事实，无法从最终 HTML 可靠推断。因此在 online 探测容器中：
1. 在执行 check_case 前包装当前对象的 _html_table；
2. 记录实际调用次数；
3. 执行原测试或生成测试；
4. 恢复原 helper；
5. 将 helper_calls 追加到观察对象 o 中。

该字段由探测器记录，不由模型推断。method.py 的设计提示只增加一条说明：若 o 中存在 helper_calls，应将其作为客观执行事实使用。select()、wrong 计算、N2 核验流程和修订权限均保持原规则。

## 5. 合成变异隔离

- 只在 online 阶段的隔离探测容器中替换 ThemeConfig._repr_html_。
- visible_source 保持原始任务源码。
- 不修改仓库原始源码。
- score 阶段不传递 runtime_mutant 标记，官方 Gold、Mutant、Control 镜像保持原样。
- 合成变异只验证证据机制，不代表 SpecGuardBench 官方 mutant。

## 6. 对照设计

| 组别 | 修订可见信息 | 用途 |
|---|---|---|
| A | 冻结原始测试 | 基线 |
| B | 原始测试和普通执行材料 | 普通 Self-Refine |
| C | 与 B 相同，额外接收被选中的有效反例 | 证据增强修订 |

B/C 使用同一模型、推理强度、调用预算、上下文和编辑权限。唯一差异是 C 是否获得被选择的反例。不得在实验中途调整预算或放宽判据。

## 7. 分阶段成功标准

| 阶段 | 成功条件 | 失败归因 |
|---|---|---|
| 正例预检 | 原实现与合成变异均通过 A；原实现 helper_calls>0，变异 helper_calls=0 | 变异或观测器无效 |
| 候选生成 | N1 生成新的 ThemeConfig 输入，并构造调用判据 | 候选生成失败 |
| 执行与复现 | 两次观测的输入指纹、调用次数和事实一致 | 执行或可比性失败 |
| 独立核验 | N2 引用固定需求并判为 Forbidden | 核验 Unknown/误判 |
| 选择 | 证据满足 new、comparable、wrong 并被选中 | 选择阶段失败 |
| 修订回放 | C 在合成变异上拒绝、原始实现上通过 | 修订未使用证据或回归 |
| 官方评分 | B/C 在官方 Gold、Mutant、Control 上得到完整指标 | 单独报告，不与合成变异混算 |

若 N1 没有提出新输入，或 N2 返回 Unknown，主实验必须如实报告失败阶段。只有主实验结束后，才可在独立目录进行 oracle-seeded 上界实验。

## 8. 指标

逐阶段报告：
- 新输入有效率；
- helper_calls 观测覆盖率；
- N2 Allowed/Forbidden/Unknown 分布；
- 正例证据发现率；
- 选择精度；
- C 对合成变异的拒绝率及对原始实现的通过率；
- 官方 Faithfulness、Detection、False Alarm；
- B/C 配对差异及净 Token 成本。

单题结果不计算统计显著性，不外推到其他项目。

## 9. 本次执行注记

以上为原协议。第 4 节的对象包装改为在 target 调用期间用 Python profile 的 call 事件匹配真实 helper 代码对象，退出时恢复原 profiler。这样既避免给实例写入绑定方法，也避免把判据自身调用计入。仅记录当前线程执行该代码的次数，无法据此证明调用结果确实被用于组装表格。合成替换在进程内用 finally 恢复。第 5 节的隔离范围也包含确定性预检和冻结后的合成回放，二者均不参与推理。正式评分走独立 worker 分支，不加载观测器和变异实现。

预检对默认输入和固定颜色输入执行同一个冻结 A，分别在原实现、合成变异及重复变异上运行。比较返回值 UTF-8 全文，校验实际调用数覆盖 observe 同名字段。固定颜色只用于预检与事后合成回放。盲实验的 N1 知道 helper_calls 字段的意义，不知道正例输入或变异源码。N2 只看需求、签名和匿名观测。输入指纹使用完整有序键值和类型，展示摘要单列与默认状态的差异。输出摘要保留完整返回值的哈希，计数放在 N2 截断前。新输入按有指纹、可执行、去重且复现一致统计。

脚本和任务哈希见 protocol.json。在原 Lite5 中 N1/N2 是公共搜索和审计阶段，B3、C3 使用相同修订预算。无入选证据时只做一次修订并复用；这种配对不能作为两个独立采样。冻结后才执行合成对照与正式评分。
