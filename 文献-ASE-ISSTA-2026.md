# ASE 与 ISSTA 2026 需求驱动测试文献笔记

**范围**　共 59 项。前四节是 [ASE 2026 Research Papers](https://conf.researchr.org/track/ase-2026/ase-2026-research-track) 18 篇和 [ISSTA 2026 Research papers](https://conf.researchr.org/track/issta-2026/issta-2026-research-papers) 30 篇。ISSTA 内含 5 篇 Experience Paper、1 篇 Replicability Study，表中分别标为经验和复现。第五节另列 11 项。清单面向选题，包含直接近邻与可迁移的相邻工作，尚未穷尽两会全部论文。

**核验方式**　按会议议程核对届次和轨道，方法主要来自会议摘要，部分链接指向论文原文、作者稿、出版 DOI 或作者发布的实验资料。没有逐篇复现实验。末列是针对固定需求、实现和测试均可能有错的研究建议，不能当作论文已经验证的效果。日期按会议届次归类。

## 两个问题怎样落到实验里

1. **需求理解有遗漏，反复修订又可能偏离原文。** 先让只看需求的角色记录每个场景的前提、触发动作、必须满足的关系和仍未规定的细节。另一路查仓库，寻找对象状态、边界与可观测结果。发现冲突时保留两个解释，构造让二者给出不同判断的最小输入。执行只回答发生了什么。若原文无法排除某解释，记录待澄清项。对照组依次使用原生直接生成、轻量契约生成和同预算的迭代验证。承认原先提取有误需要原文或独立澄清证据。
2. **测试失败，不知道应保留还是修订。** 先检验夹具、目标调用、实际前提和复跑稳定性。隐藏参考身份、候选标签、生成理由和现有测试的通过状态，让独立角色依据条款与匿名行为判定合规、违规或证据不足。程序再合并目标断言的接受或拒绝结果。违规且拒绝时保留测试并报告实现线索，合规却拒绝时查测试，违规却接受时分别查输入、观测和判断。即使方向吻合，也要核对失败是否来自该条款。修订后回放先前失败见证、已检出见证及独立留出的合法和违规实现。对照组应包含只做程序化逻辑校验和只修到可见版本通过两种做法。

**最能改变判断的两个结果**　若锁定需求解释降低误报却损失相近数量的真实检出，应比较何时允许修正解释。若逐例归因只让诊断文字更一致，未带来留出样本上的新增忠实检出或更少误改，则只能主张诊断改进。变异得分、覆盖率和内部修复次数均作辅助指标。

## 1　如何保住原意并发现漏读

优先读 SeGa、IntentionTest、错误源码误导研究和 DCAware。前两篇界定已有的场景分解工作，后两篇分别揭示源码暴露和执行反馈可能带来的偏差。

| 序号 | 会议与轨道 | 论文及来源 | 论文做了什么 | 可以借用什么、限制在哪里 |
|---:|---|---|---|---|
| 1 | ISSTA · 经验 | [Uncovering Business Logic Bugs via Semantics-Driven Unit Test Generation](https://arxiv.org/abs/2604.23509) | SeGa 把产品需求按业务意图组织成功能条目，结合目标方法提取前提、动作、期望和约束。 | 这是最直接的场景生成基线。需继续核验实际前提和测试预言，不能仅复用其分解方式。 |
| 2 | ISSTA · 研究 | [Generating Project-Specific Test Cases with Requirement Validation Intention](https://doi.org/10.1145/3832181) | IntentionTest 用场景和行为期望表达验证意图，结合已有测试及项目 API 等事实生成测试。 | 把“验证什么”和“如何调用”分别留档。若意图提炼错误，后续仍可能照错意图执行。 |
| 3 | ASE · 研究 | [ReqEvolve: User-Oriented Software Self-Evolution through Automatic Requirement Interpretation](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/86/ReqEvolve-User-Oriented-Software-Self-Evolution-through-Automatic-Requirement-Interp) | 用澄清、分解、测试生成和运行集成，把用户请求转为软件功能。 | 把每条需求拆到可执行场景，保留原话和澄清来源。代码生成成功率无法衡量生成测试能否区分错误。 |
| 4 | ASE · 研究 | [Neuro-symbolic Requirements Elicitation: Utilizing Formal Verification Counterexamples as Contextual Prompts](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/49/Neuro-symbolic-Requirements-Elicitation-Utilizing-Formal-Verification-Counterexample) | C-GRiD 先建候选模型和性质，再把符号验证器的反例改写成面向利益相关者的澄清问题。 | 争议条款应附最小区分输入。在无人解答的基准上保留未知，不让模型扮演用户作最终裁决。 |
| 5 | ASE · 研究 | [SpecFSM: Extracting and Repairing Finite State Machines from Protocol Specification Documents](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/1/SpecFSM-Extracting-and-Repairing-Finite-State-Machines-from-Protocol-Specification-D) | 把分散在文档中的状态转换补全、追溯证据并形式检查。 | 给有状态 API 建立先后关系。只有文档支持时才把缺失状态补为硬约束。 |
| 6 | ISSTA · 研究 | [WASCII: Bridging WebAssembly Specifications and Implementations through LLM-Enhanced Validation](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/61/WASCII-Bridging-WebAssembly-Specifications-and-Implementations-through-LLM-Enhanced-) | 把自然语言规则组织成检查树，对齐具体实现，用独立环境执行验证映射并跨实现比较。 | 抽取每个叶子的触发条件和判断依据。通用仓库未必有多个等价实现，分歧仍须回查原文。 |
| 7 | ISSTA · 研究 | [CARE: Cascading Impact-Aware Compliance Test Suite Evolution under Regulatory Changes](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/204/CARE-Cascading-Impact-Aware-Compliance-Test-Suite-Evolution-under-Regulatory-Changes) | 建立规则、需求、场景、用例四层关系，追踪监管规则变更的传播。 | 这里固定需求原文，只追踪某次解释修订影响哪些断言，未受影响的测试原样保留。 |
| 8 | ISSTA · 研究 | [Evaluating and Mitigating the Misguidance Effect of Buggy Code in LLM-Generated Unit Tests](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/113/Evaluating-and-Mitigating-the-Misguidance-Effect-of-Buggy-Code-in-LLM-Generated-Unit-) | 测量错误代码导致断言追随错误行为、有效测试减少的双重效应，尝试用生成的规约文档替换提示中的被测代码。 | 直接对照只给需求、开放源码、分阶段开放。由实现生成的文档仍可能保留错误，不宜充当裁决依据。 |
| 9 | ASE · 研究 | [Escaping the Self-Repair Trap: Improving Test Oracle Generation via Dual-Context Awareness](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/91/Escaping-the-Self-Repair-Trap-Improving-Test-Oracle-Generation-via-Dual-Context-Awar) | 在给定测试前缀的回归预言补全中研究反复自修导致断言弱化，DCAware 一次结合结构化静态信息和精选动态状态。 | 增加同预算的单轮上下文基线，比较每轮的误报与漏检。原任务把当前版本视作期望行为，这在本题中不能预设。 |
| 10 | ASE · 研究 | [When Knowledge Changes: Metamorphic Testing of RAG Systems with Mutations](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/247/When-Knowledge-Changes-Metamorphic-Testing-of-RAG-Systems-with-Mutations) | 在索引和检索上下文两个阶段扰动语料，利用蜕变关系审查输出是否随知识变更合理变化。 | 可分别改变无关代码细节和明确触发条件，检查哪些判断应稳定、哪些应改变。RAG 结论需在仓库测试上重新检验。 |
| 11 | ISSTA · 研究 | [TraceDev: A Traceability-Driven Multi-Agent Framework for Requirement-to-Code Development](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/80/TraceDev-A-Traceability-Driven-Multi-Agent-Framework-for-Requirement-to-Code-Develop) | TraceDev 用异构追踪图关联需求、设计和代码，使验证角色能把问题反馈到前序角色。 | 补上具体输入、程序观测和实际断言三类证据节点。追踪完整性无法替代对错判断。 |
| 12 | ASE · 研究 | [Clarity Is Not Assumed: Understanding LLM-Based Code Generation under Ambiguous Requirements](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/73/Clarity-Is-Not-Assumed-Understanding-LLM-Based-Code-Generation-under-Ambiguous-Requi) | Orchid 基准分词汇、句法、语义和模糊性四类，分析相同需求的实现分歧。 | 按歧义类型分层检验，但不能把每次入口选错都解释为需求含糊。 |
| 13 | ASE · 研究 | [Aligning User Requirement with Large Language Model in Code Generation](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/191/Aligning-User-Requirement-with-Large-Language-Model-in-Code-Generation) | REA-Coder 先识别模型难以理解的内容，再生成、验证和迭代对齐。 | 每次重释都保存原句、理由和受影响测试。其评价对象为代码，过度改写需求在本任务中是风险。 |
| 14 | ASE · 研究 | [From Vibe to Spec: An Empirical Study to Demystify Specifications in Code Generation](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/219/From-Vibe-to-Spec-An-Empirical-Study-to-Demystify-Specifications-in-Code-Generation) | 从表达形式和分解粒度两个维度比较自然语言、伪代码与多层次上下文下的生成效果。 | 固定原文与预算，单独改变条款颗粒度。研究对象为五个项目的代码生成，泛化需验证。 |
| 15 | ISSTA · 研究 | [Compiling Large Multi-Modal Requirement Documents into Runnable Software Systems: From an Agentic Test-Driven Perspective](https://github.com/code-philia/arc-bench) | ARC 公开基准把多模态需求包与可执行的端到端检查配对，评估应用实现行为。 | 可借鉴独立保留验收检查的方法。此处依据作者公开基准说明，未核实论文中每一步生成算法。 |
| 16 | ASE · 研究 | [Documentation vs. Code Patterns: What Drives LLM-Based Exception Oracle Generation?](https://arxiv.org/abs/2608.00884) | 干预异常文档、结构和词汇线索，发现高准确率可能依赖捷径而非异常触发语义。 | 固定哪些输入应抛异常，仅改变命名、无关格式等，检查断言是否漂移。其结果集中在异常预言。 |

## 2　如何把需求落实到输入、调用和断言

优先读 Sakura、ConUT、NL2Test 和 STARS。四者分别支撑步骤定位、对象准备、依赖回放和断言观测。

| 序号 | 会议与轨道 | 论文及来源 | 论文做了什么 | 可以借用什么、限制在哪里 |
|---:|---|---|---|---|
| 17 | ISSTA · 研究 | [Sakura: An Approach for Generating Complex Tests from Natural Language Test Descriptions](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/21/Sakura-An-Approach-for-Generating-Complex-Tests-from-Natural-Language-Test-Descripti) | 把自然语言场景分块，利用静态分析定位步骤，再组合、执行并修订跨类测试。 | 保留入口和调用顺序的定位依据。输入是测试场景描述，需求仍需补全该测哪些场景。 |
| 18 | ISSTA · 研究 | [ConUT: Condition-Aware Test Generation for Complex Java Code](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/169/ConUT-Condition-Aware-Test-Generation-for-Complex-Java-Code) | 反向追踪分支谓词依赖的字段与调用，提炼对象状态构造模板。 | 先核对触发条件在实际入口处是否成立。覆盖一个分支不能保证该场景的断言正确。 |
| 19 | ASE · 研究 | [RustGTC: Constraint-Guided Test Generation for Rust APIs via Comment Analysis and Code Context](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/235/RustGTC-Constraint-Guided-Test-Generation-for-Rust-APIs-via-Comment-Analysis-and-Cod) | 从 Rust API 注释抽取参数限制，围绕边界设计测试并修复编译问题。 | 为上下界、相等、缺省和参数组合生成邻近用例。注释仅为证据来源之一，冲突时应追溯需求。 |
| 20 | ASE · 研究 | [PropGen: Automated Property Generation for Property-Based Testing of Mobile Apps](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/240/PropGen-Automated-Property-Generation-for-Property-Based-Testing-of-Mobile-Apps) | 从界面推断候选功能，通过执行收集证据，再推导、精化可检验性质。 | 先验证功能能否触发，后判断结果是否合法。由执行结果归纳的性质可能固化已有缺陷。 |
| 21 | ISSTA · 经验 | [Industrial Practice of LLM-based Test Case Carving and Assertion Generation](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/8/Industrial-Practice-of-LLM-based-Test-Case-Carving-and-Assertion-Generation-Experien) | NL2Test 把场景描述与真实流量结合，抽取可重放的最小请求序列，恢复动态依赖并验证断言路径。 | 保留依赖链和具体观测路径，排除不稳定字段。没有历史流量时需自己构造观测样例。 |
| 22 | ISSTA · 经验 | [Context Matters: Improving the Practical Reliability of LLM-Based Unit Test Generation](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/151/Context-Matters-Improving-the-Practical-Reliability-of-LLM-Based-Unit-Test-Generatio) | CATGen 显式检索项目依赖、构建确定性测试骨架，并以程序分析后处理。 | 先消除导入、符号和夹具错误。编译成功及结构覆盖要与语义检错分开计分。 |
| 23 | ISSTA · 研究 | [Towards More Realistic Assertion Generation under Mixed-Assertion Scenario](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/123/Towards-More-Realistic-Assertion-Generation-under-Mixed-Assertion-Scenario) | DA-AG 针对多断言、未知插入点，先预测位置骨架再生成具体断言。 | 用断言位置关联触发时的状态，多个断言可共同验证同一要求。与开发者断言完全匹配仍不等于符合需求。 |
| 24 | ISSTA · 研究 | [Enhancing LLM-based Bug Reproduction via Code Entity Retrieval and Test Case Repair](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/156/Enhancing-LLM-based-Bug-Reproduction-via-Code-Entity-Retrieval-and-Test-Case-Repair) | LTER 从缺陷报告定位代码实体，编译失败后结合诊断补检索依赖、修复并排序复现测试。 | 借用面向缺失实体的修复分支。需求没有已知故障的前提，不能把失败当作天然成功。 |
| 25 | ASE · 研究 | [Feature-Focused Test Generation](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/183/Feature-Focused-Test-Generation) | 从输入规约提取可配置特征并特化规约，令生成样本只围绕选定特征变化。 | 固定无关条件，仅改变一项输入特征。自由文本可能缺少可直接提取的输入文法。 |
| 26 | ISSTA · 研究 | [On the Role of Large Language Models in Robustness-Guided Requirement Falsification](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/48/On-the-Role-of-Large-Language-Models-in-Robustness-Guided-Requirement-Falsification) | 模型结合需求、接口和历史鲁棒度提出输入，执行前先做合法性筛查。 | 将搜索与裁决分开，优先探索未分清对错的边界。通用需求未必存在数值鲁棒度。 |
| 27 | ISSTA · 经验 | [From Natural Language to Executable Properties for Property-based Testing of Mobile Apps](https://arxiv.org/abs/2603.21263) | iPBT 先把界面元素与功能语义对齐，再将自然语言性质转成框架可执行的检查。 | 分别检查“是否观察正确对象”和“判据是否忠于原文”。已有性质比一般需求更接近可执行形式。 |
| 28 | ISSTA · 研究 | [RESTOR: Automated Test Oracle Generation for RESTful APIs via Reinforcement Learning](https://doi.org/10.1145/3832185) | RESTOR 从单次请求与响应生成可执行断言，奖励稳定且有语义的字段选择和稳健判断。 | 可启发识别时间戳等噪声，单次观测不足以确定哪些值应被允许。 |
| 29 | ISSTA · 研究 | [STARS: Static Analysis-guided Assertion Synthesis Using Large Language Models](https://www.software-lab.org/publications/issta2026_STARS.pdf) | STARS 先静态搜集断言可用的对象及调用组件，再让模型组合、具体化与排序。 | 针对对象身份、递归结构或警告等，优先提取能观测要求的表达式。断言组件可达无法证明预期关系正确。 |

## 3　测试失败后如何定位分歧并控制修订

优先读 FAiLGen、AnaDroid、Poirot 和 Refine2Diff。它们对应四个不同操作，即校准判据、分流失败、控制替换、生成能显露分歧的行为。

| 序号 | 会议与轨道 | 论文及来源 | 论文做了什么 | 可以借用什么、限制在哪里 |
|---:|---|---|---|---|
| 30 | ASE · 研究 | [FAiLGen: Calibrating LLM for Failing Test Generation with Monte Carlo Tree Search](https://researchportal.hkust.edu.hk/en/publications/failgen-calibrating-llm-for-failing-test-generation-with-monte-ca/) | 利用被测程序与替代实现一致输出所提供的校准信号，通过蒙特卡洛树搜索校准模型判断，生成失败测试。 | 可作强对照。若多个实现都顺着同一误读，一致性仍不足以确认期望值，应单独测试共享错误。 |
| 31 | ISSTA · 研究 | [Automated Classification, Root Cause Analysis, and Repair Recommendations for Failed Mobile Testing by Specialized LLM](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/6/Automated-Classification-Root-Cause-Analysis-and-Repair-Recommendations-for-Failed-) | AnaDroid 对失败移动测试的多类工件预处理，以专门训练的模型做失败分类、根因分析和修复建议。 | 应显式区分产品、测试脚本和环境。历史诊断类别可提示调查方向，无法独立证明哪一方符合某条需求。 |
| 32 | ISSTA · 研究 | [Poirot: Automatic Root Cause Analysis of Safety Violations in ADS Simulation Testing via Hypothetical Reasoning](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/88/Poirot-Automatic-Root-Cause-Analysis-of-Safety-Violations-in-ADS-Simulation-Testing-) | 在可复现场景中逐一替换理想化模块，再以假设分析或因果分析缩小根因范围。 | 先固定输入替换实现，再固定行为替换判据。只有替代版的语义与观测可核实时才有归因力。 |
| 33 | ASE · 研究 | [Refine2Diff: Detecting Protocol Specification–Implementation Inconsistencies via Specification-Driven Code Refinement](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/107/Refine2Diff-Detecting-Protocol-Specification-Implementation-Inconsistencies-via-Spec) | 按规约生成候选修订实现，寻找能够使原版与修订版呈现可观察差异的前提。 | 用两种实现寻找争议行为，再由需求独立判定。候选修订并非现成真值。 |
| 34 | ASE · 研究 | [From Guessing to Seeing: Enhancing LLM-Based Program Repair via Trace-Guided Multi-strategy Debate](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/162/From-Guessing-to-Seeing-Enhancing-LLM-Based-Program-Repair-via-Trace-Guided-Multi-st) | 探针记录关键变量快照，多种策略交叉审查补丁，利用执行事实约束解释。 | 测试修订时也保留触发点和观测点，比较同一输入的前后记录。原文研究代码修复，不能直接断言测试归因有效。 |
| 35 | ISSTA · 研究 | [MuMuTestUp: Mutation-based Multi-Agent Test Case Update](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/126/MuMuTestUp-Mutation-based-Multi-Agent-Test-Case-Update) | 分别从存活变异体、未覆盖的具体行或分支及缺失符号检索中生成定向修订建议。 | 拆开断言、输入路径和依赖问题，逐项复跑。原任务是跟随代码演进更新测试，此处需额外审查实现是否违约。 |
| 36 | ISSTA · 经验 | [On the Evaluation of Large Language Models in Unit Test Evolution](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/191/On-the-Evaluation-of-Large-Language-Models-in-Unit-Test-Evolution-Experience-Paper-) | 基于真实方法与测试协同演化数据，比较多模型、提示和示例选择策略，并执行编译、运行与覆盖评估。 | 按修订类型分层，保持基线的提示和工具预算可比。演化数据不能给出固定需求下的真实责任标签。 |
| 37 | ASE · 研究 | [HyTri: Hybrid Triage of CI Failures via LLM Guided Semantic Reasoning and Change Attribution](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/171/HyTri-Hybrid-Triage-of-CI-Failures-via-LLM-Guided-Semantic-Reasoning-and-Change-Attr) | HyTri 融合失败语义、候选根因和变化线索，调整置信权重后对多故障 CI 的失败进行聚类。 | 按共同原因去重，避免一个夹具故障被计为多项语义错误。聚类无法单独判责。 |
| 38 | ISSTA · 研究 | [A Dataset of Reproducible Flaky-Test Failures](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/125/A-Dataset-of-Reproducible-Flaky-Test-Failures) | 提供可复现的不稳定失败、环境与执行脚本，支持调试和修复评估。 | 同版本、同输入重复回放不一致时单列，不直接改断言。复跑稳定也不能证明语义正确。 |
| 39 | ASE · 研究 | [Synthesizing File-Level Data for Unit Test Generation with Chain-of-Thoughts via Self-Debugging](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/181/Synthesizing-File-Level-Data-for-Unit-Test-Generation-with-Chain-of-Thoughts-via-Self) | 用错误、失败、覆盖和变异等多阶段调试生成训练样本，再用于测试生成微调。 | 可借用不同反馈触发不同修订的对照。需要额外保留独立需求判据，防止通过率偏好。 |

## 4　测试通过后如何证明有区分力

优先读受控断言实验、Test vs Mutant、覆盖与变异复现研究及 PROBE。已有研究已涉及生成反例、以变异反馈补测试及验证保行为变换，本课题还要解决缺少可信参考时的独立判定。

| 序号 | 会议与轨道 | 论文及来源 | 论文做了什么 | 可以借用什么、限制在哪里 |
|---:|---|---|---|---|
| 40 | ISSTA · 研究 | [How Does Killing Surviving Mutants Help Detect Real Bugs with Assertion Generation? A Controlled Experiment](https://doi.org/10.1145/3832232) | 在限制预算、只增加断言的受控实验中，追踪处理某个存活变异体是否能检出未见真实缺陷。 | 固定测试前缀，分别测补断言和补输入的增益。其设定对没有触发条件的测试能提供的帮助有限。 |
| 41 | ISSTA · 研究 | [Test vs Mutant: Adversarial LLM Agents for Robust Unit Test Generation](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/31/Test-vs-Mutant-Adversarial-LLM-Agents-for-Robust-Unit-Test-Generation) | 测试生成与变异生成两个智能体持续互相挑战，按覆盖和变异结果改进测试。 | 可直接作为对抗基线。另加必须接受的合规变体及未参与修订的留出违例，检验过拟合。 |
| 42 | ISSTA · 复现 | [Do Coverage and Mutation Scores of LLM-Generated Test Suites Correlate With Their Effectiveness?](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/2/Do-Coverage-and-Mutation-Scores-of-LLM-Generated-Test-Suites-Correlate-With-Their-Eff) | 复现研究按使用场景考察覆盖、变异与真实检错的相关性，发现代码本身可能含错时代理指标不再可靠。 | 把合规参考与违规参考分开报告，独立检错作为主结果，不能从变异分数单独推断测试质量。 |
| 43 | ISSTA · 研究 | [Metamorphic Coverage](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/13/Metamorphic-Coverage) | 度量成对蜕变输入执行代码的差集，用于判断两次执行是否实际探索了不同逻辑。 | 定位两输入是否使目标条件改变，辅佐解释双通过。存在差异的路径仍可能同样合规。 |
| 44 | ISSTA · 研究 | [PropCov: Effective Coverage Reporting for Property-Based Testing](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/37/PropCov-Effective-Coverage-Reporting-for-Property-Based-Testing) | 结合静态分析与性质测试估算可达到的覆盖上限并提示改进点。 | 分开报告理论可达、实际可达和已判定的情形。最大可达覆盖仍是近似。 |
| 45 | ASE · 研究 | [Probe to Generate: Program Variant-Guided Test Augmentation for Repository-Level Repair Benchmarks](https://arxiv.org/abs/2604.01518) | PROBE 用参考补丁的存活语义变体揭示缺口。补充测试须通过参考补丁、拒绝至少一个存活变体并耐受保行为变换。 | 把存活候选当作遗漏线索。SpecGuard 生成期不可读取官方补丁，需用独立生成的候选并留出另组评估。 |
| 46 | ISSTA · 研究 | [LLMutantKiller: Using Large Language Models to Generate Tests That Kill Mutants](https://doi.org/10.1145/3832098) | 用大模型为现有测试未检出的变异体补充定向测试，在 JavaScript 和 TypeScript 项目上评估。 | 把有行为变化的候选与无差异者分开报告。行为可区分仍需判定变化是否违反需求。 |
| 47 | ISSTA · 研究 | [Re-evaluating Detection of Equivalent Mutants Using LLMs: We Should Properly Measure How Far We Are](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/159/Re-evaluating-Detection-of-Equivalent-Mutants-Using-LLMs-We-Should-Properly-Measure-) | 跨项目、语言、算子重评等价变异判定，发现按原方法泄漏会夸大结果。 | 按项目和原始方法分组，把同一来源变体放在同一划分。未发现区别不能自动标记等价。 |
| 48 | ISSTA · 研究 | [Signal Denoising based Kill Matrix Refinement for Mutation-based Fault Localization](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/63/Signal-Denoising-based-Kill-Matrix-Refinement-for-Mutation-based-Fault-Localization) | DKMR 通过混合矩阵和频域滤波处理变异体与测试关联中的假信号，服务故障定位。 | 每个失败保留具体触发断言，先排除无关异常。滤波对小规模稀疏矩阵的收益需单独验证。 |

## 5　其他轨道与共址研讨会

这些条目提供实验和工具线索。Journal First 表示期刊论文在会上报告，学生竞赛、NIER、工具与数据集及共址研讨会各自单列。

| 序号 | 会议与轨道 | 论文及来源 | 论文做了什么 | 可以借用什么、限制在哪里 |
|---:|---|---|---|---|
| 49 | ASE 共址 · RASE | [Whose Specification Did You Test? The Hidden Interpretation Bias in LLM-Generated Test Suites](https://conf.researchr.org/details/ase-2026/rase-2026-papers/3/Whose-Specification-Did-You-Test-The-Hidden-Interpretation-Bias-in-LLM-Generated-Tes) | 对独立开发的人写与模型生成的 REST 实现运行同一套测试，比较不同生成策略在欠规约行为上的解释偏向。 | 固定测试、互换实现，另外标出需求没有规定但测试写死的细节。这项工作不能证明任一具体分歧必然源于测试。 |
| 50 | SPLASH/ISSTA 共址 · SpecOps | [Grounding AI Agents in Contracts: An Empirical Evaluation of Spec-Driven Test Generation](https://conf.researchr.org/details/splash-issta-2026/specops-2026-papers/1/Grounding-AI-Agents-in-Contracts-An-Empirical-Evaluation-of-Spec-Driven-Test-Generat) | 先记录前置条件、后置条件、未定义行为，再生成测试，在 Google 生产缺陷上与直接生成比较。 | 把轻量契约提示作为强基线，验证复杂迭代是否有额外收益。代码契约和独立需求的来源不同。 |
| 51 | ASE · 学生竞赛 | [Correct According to Whom? Auditing What LLM-Generated Tests Actually Check](https://conf.researchr.org/details/ase-2026/ase-2026-student-research-competition/6/Correct-According-to-Whom-Auditing-What-LLM-Generated-Tests-Actually-Check) | 以专家整理的 ScenarioBench 场景审查有无规约、代码正确或有误等配置下生成的测试。 | 设置人工盲审场景样本，区分错误、过约束和遗漏。学生竞赛研究规模有限。 |
| 52 | ASE · Tools and Datasets | [TraceGate: A Framework for Policy-Controlled Failure Evidence in LLM-Assisted Program Repair](https://conf.researchr.org/details/ase-2026/ase-2026-tools-and-data-sets/4/TraceGate-A-Framework-for-Policy-Controlled-Failure-Evidence-in-LLM-Assisted-Program) | 通过可配置策略控制程序修复时披露哪些崩溃快照、何时增加预算，并记录决策。 | 控制模型能否看到参考身份、测试结果与执行值，做信息泄漏消融。原工具集中在代码崩溃。 |
| 53 | ASE · Tools and Datasets | [Agent-HAnS: Maintaining Feature and Code Traceability in Agentic Development](https://conf.researchr.org/details/ase-2026/ase-2026-tools-and-data-sets/60/Agent-HAnS-Maintaining-Feature-and-Code-Traceability-in-Agentic-Development) | 持续更新功能模型和代码注释，用可视化和人工核查追踪功能映射。 | 在条款拆合后复核代码与断言的关联。映射本身需要验证，不能只检查有无链接。 |
| 54 | ASE · NIER | [Is Three the Magic Number? An Empirical Evaluation of LLM-Based Repair Loops](https://conf.researchr.org/details/ase-2026/ase-2026-nier/10/Is-Three-the-Magic-Number-An-Empirical-Evaluation-of-LLM-Based-Repair-Loops) | 跨任务比较修复轮次和收益，提示轮次与反馈设计会影响结果。 | 同时报告每轮增益、改坏数及推理成本。其观察不足以给本研究规定固定轮数。 |
| 55 | ASE · Journal First | [Efficient Black-Box Fault Localization for System-Level Test Code Using Large Language Models](https://conf.researchr.org/details/ase-2026/ase-2026-journal-first/13/Efficient-Black-Box-Fault-Localization-for-System-Level-Test-Code-Using-Large-Languag) | 由一次失败日志静态估计系统测试脚本的执行路径，再排序可疑函数、块和行。 | 与产品侧定位并行给出脚本侧可疑位置。它解决测试中的哪里可能错，尚需判定该失败是否由测试引起。 |
| 56 | ASE · Journal First | [Diagnosing Violations of State-based Specifications in iCFTL](https://conf.researchr.org/details/ase-2026/ase-2026-journal-first/23/Diagnosing-Violations-of-State-based-Specifications-in-iCFTL) | 从状态规格违例向后做数据流分析，确定贡献相关变量值的语句。 | 将失败链接到被观察的变量和它的来源。适用前提是已具备可解释的状态约束。 |
| 57 | ASE · Journal First | [Mutation-Guided Unit Test Generation with a Large Language Model](https://conf.researchr.org/details/ase-2026/ase-2026-journal-first/4/Mutation-Guided-Unit-Test-Generation-with-a-Large-Language-Model) | MUTGEN 直接把变异反馈放进提示并迭代生成，分析未触发和存活变异体。 | 设置最简单的变异反馈基线。需要额外控制对合法行为的误报。 |
| 58 | ASE · Journal First | [JSTestCraft: Addressing Context Deficits in JavaScript Unit Test Generation via Agentic Multi-Level Contextual Analysis](https://conf.researchr.org/details/ase-2026/ase-2026-journal-first/17/JSTestCraft-Addressing-Context-Deficits-in-JavaScript-Unit-Test-Generation-via-Agent) | 多层次重建依赖库、调用结构和语义上下文，迭代生成和执行 JavaScript 测试。 | 把代码上下文限定在接口绑定、对象构造和观测位置，避免任意推定预期值。跨语言效果需复验。 |
| 59 | ASE · Tools and Datasets | [TORI: A Tool for Oracle Quality Assessment](https://conf.researchr.org/details/ase-2026/ase-2026-tools-and-data-sets/61/TORI-A-Tool-for-Oracle-Quality-Assessment) | 静态分析测试断言所涉及的状态字段，输出预言质量报告。 | 定位“已触发但未观察”的字段候选。读取字段并不代表验证了正确关系。 |

## 容易混淆的近邻

- [IntentionTest 的作者仓库](https://github.com/code-philia/IntentionTest)提供项目级验证意图的生成资料。与 SeGa 一起作为候选基线时，需记录哪些方法额外使用既有测试、产品文档或方法定位信息。
- 第四节的 [PROBE 作者稿](https://arxiv.org/abs/2604.01518)针对仓库修复基准，使用参考补丁。若以不可见的标准补丁构造候选，就改变了本课题的输入条件。生成时只能使用允许获得的材料。
- [FAiLGen 作者项目页](https://failgen.github.io/)和本表的机构论文页题名表述略有差异，按一项计。特别要区别“多个实现意见相同”和“需求明文规定唯一结果”。
