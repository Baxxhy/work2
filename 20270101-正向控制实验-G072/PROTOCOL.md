# G072 正向控制实验协议

## 1. 研究问题与可证伪假设

研究问题：在在线执行中存在一条明确违反需求的可观测行为时，系统能否从新输入中发现该行为、经独立核验后选中，并使证据增强修订优于普通 Self-Refine？

- H1（证据发现）：N1 能提出新的、可执行的 G072 输入，并在观测中记录初始化后对象的 directory 值。
- H2（独立裁决）：N2 能仅凭需求、输入和观测，将错误的全局默认目录判为 Forbidden，并引用需求原文。
- H3（选择正确性）：该行满足 new、comparable、wrong，且 V0=Pass，因而被当前选择器选中。
- H4（修订收益）：C 利用被选择的证据增加需求支持的行为断言；在合成变异上拒绝错误行为，在原始实现上通过。
- H5（相对收益）：在相同模型、预算、上下文和编辑权限下，C 相对 B 获得可观察的增益。若 B 也成功，不能宣称证据选择带来额外收益。

## 2. 样本与规范依据

任务：G072，pypa/hatch，BuildTargetConfig.__init__。

固定需求原文中的规范依据：

> global_config: BuildConfig — The global build configuration instance that provides default values and shared settings across all build targets.

原始 A 只检查构造函数不抛异常、返回值为 None。该断言不能验证构造后的对象是否真正使用调用者传入的全局默认配置。

## 3. 预注册正例

输入族：
- 构造 BuildConfig({"directory": <独特哨兵值>})；
- target-specific config 为空字典；
- 调用 BuildTargetConfig.__init__；
- 读取初始化后对象的公开 directory 属性。

预期关系：
- 原实现：directory 等于传入全局配置中的哨兵值；
- 合成变异：directory 不等于哨兵值；
- 冻结 A：两种实现均因构造函数正常返回 None 而通过；
- 新判据：合成变异应被拒绝。

fixtures/positive_control.py 使用固定哨兵值完成确定性预检。在线 N1 提示中不得包含该脚本、哨兵值或预注册输入。N1 必须独立提出新的输入；N2 不接收预期标签。

## 4. 合成运行时变异

仅在 online 阶段的隔离探测容器中，将 BuildTargetConfig.__init__ 的全局配置保存行为替换为一个新的默认 BuildConfig({})。这模拟“构造成功，但对象没有保留调用者提供的全局默认配置”。

限制：
- visible_source 保持原始任务源码；
- 不改仓库原始源码，不改官方评分镜像；
- 变异只用于在线证据发现和修订回放；
- score 阶段不注入变异，官方 Gold、Mutant、Control 评分保持原样；
- 合成变异只作为机制正向控制，不代表 SpecGuardBench 的官方 mutant。

运行脚本需要在 probe.py 执行 A.py 之前安装该变异，并仅对 G072 的 online 请求传递变异标记。不得将变异代码或正例 fixture 放入模型请求。

## 5. 对照设计

| 组别 | 修订时可见信息 | 用途 |
|---|---|---|
| A | 冻结原始测试 | 基线 |
| B | 原始测试与普通执行材料 | 普通 Self-Refine |
| C | 与 B 相同，额外接收被选择的有效反例 | 检验证据选择的增量 |

B/C 使用同一模型、推理强度、调用预算、上下文和编辑权限。选择器、判据核验和提示词均冻结。不得因中间结果调整预算或放宽标签规则。

## 6. 分阶段成功标准

| 阶段 | 成功条件 | 失败归因 |
|---|---|---|
| 正例预检 | 原实现返回哨兵值；合成变异返回非哨兵值；A 对两者均通过 | 控制变异或样本契约无效 |
| 候选生成 | N1 生成新输入，且观测器读取 directory | 候选生成/观测投影失败 |
| 执行与复现 | 两次运行的输入指纹、调用次数、事实和判决一致 | 可比性或执行稳定性失败 |
| 独立核验 | N2 给出带原文引证的 Forbidden | 需求裁决失败或 Unknown |
| 选择 | 该证据被 select() 选中 | 选择条件/判据对覆盖失败 |
| 修订回放 | C 在合成变异上拒绝、原实现上通过 | 修订未使用证据或产生回归 |
| 官方评分 | B/C 在官方 Gold、Mutant、Control 上得到完整指标 | 与合成正例分开报告 |

如果 N1 没有发现预注册输入，主实验必须如实记为发现失败。只有主实验结束后，才允许在独立目录运行 oracle-seeded 上界实验；不得把种子注入后的成功写成盲发现成功。

## 7. 分析指标

必须逐阶段报告：
- candidate validity：有效新输入数 / 新输入提案数；
- observation coverage：记录到 directory 的可比新输入数；
- audit precision：被独立核验为 Allowed/Forbidden 的可比新输入数及 Unknown 数；
- positive-evidence recall：是否找到了预注册正例行为；
- selection precision：入选证据中满足 wrong、new、comparable 的比例；
- revision effect：B/C 对合成变异的拒绝情况、对原实现的通过情况；
- official Faithfulness、Detection、False Alarm；
- B/C 配对差异与净 Token 成本。

单题正向控制不计算总体统计显著性，不外推到其他项目。

## 8. 冻结与复现

- 输入来源固定为 Lite12 的 G072 原始 job、A.py、requirement.txt 和 baseline score。
- 核心选择器使用 Lite5 已修复版本，保持不变。
- 运行前执行 scripts/check_selector.py 与既有 test_select.py。
- 运行协议记录模型、推理强度、脚本哈希和变异范围。
- 完成后分别报告合成控制结果与官方评分。
- 不使用 191 条留出集，不将合成变异结果混入历史 Lite12/Lite5 指标。
