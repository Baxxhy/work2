# ICSE 与 FSE 2026｜需求驱动测试生成的 50 项相关工作

收录 ICSE 研究轨 19 项、FSE 研究轨 15 项，以及工业实践、工具、期刊报告、早期研究与学生竞赛等分轨 16 项。标题链接指向逐项核对过的会议页面。机制主要依据官方摘要，设计建议和适用边界为面向本课题的分析。期刊报告的年份指报告所在会议，初次发表时间可能更早。

## 如何使用这份矩阵

- **甲 · 需求理解与测试生成**。把原文拆成有出处的义务，标记未规定的自由度。依据代码和轨迹构造可达的场景，检验生成和修复过程中断言是否偏离原文。
- **乙 · 失败归因与测试质量验证**。分别检查实际执行是否违反明确要求、测试是否错判合法行为。两者可以同时成立，证据不足时保留未知。对通过的测试，还需反向验证它能否发现目标违规。
- **先读 1、8、13、20、21、22、25、27、41、45**。它们分别覆盖需求歧义、错误实现的诱导、执行反馈、交叉验证、断言生成、场景泛化、负例覆盖、状态观测、工业误报处理与反例搜索。

检索覆盖会议官方议程与单篇页面，围绕 requirements、ambiguity、specification、test generation、oracle、assertion、coverage、counterexample、failure diagnosis、fault localization、test repair、regression、calibration、abstention 等主题多轮检索。优先保留能迁移到“自然语言需求、可能有错的实现、生成的测试”三者关系的技术。这里给出定向选集，未做全量系统综述或统一效果排序。

## ICSE 2026 研究轨 Research Track

### 需求歧义、约束提取与程序语义

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 1 | [Automating Requirements Formalization: Using LLMs and Low-Complexity Distinguishing Traces for Semantic Validation](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/287/Automating-Requirements-Formalization-Using-LLMs-and-Low-Complexity-Distinguishing-T) | ARTEMIS 先将需求转成结构化语言和时序逻辑，用能排除多种候选解释的简单轨迹，请用户判定是否允许。 | 甲 · 为两种解释寻找会得出不同预期的最短输入，优先消除影响最多断言的歧义。 | 原方法有用户裁决。无人确认时，程序输出本身无法消除需求歧义。 |
| 2 | [When Prompts Go Wrong: Evaluating Code Model Robustness to Ambiguous, Contradictory, and Incomplete Task Descriptions](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/144/When-Prompts-Go-Wrong-Evaluating-Code-Model-Robustness-to-Ambiguous-Contradictory-) | 对 HumanEval、MBPP 的题面定向加入歧义、矛盾或缺失，观察代码正确性及错误类型。 | 甲 · 将三类扰动分组，再加上语义不变的改写，分别测断言是否该变却没变、是否不该变却变了。 | 研究对象是代码生成。改变了语义的文本不能沿用原标签。 |
| 3 | [Unlocking the Silent Needs: Business-Logic-Driven Iterative Requirements Auto-completion](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/68/Unlocking-the-Silent-Needs-Business-Logic-Driven-Iterative-Requirements-Auto-complet) | ReqCompleter 结合用例、实体关系图和增删改查矩阵，从空白单元发现可能漏掉的功能。 | 甲 · 改成“需求条款 × 前置状态 × 操作”表，空位进入待探查清单。 | 缺口只是提问的依据。未经原文确认的补全不能升级成强制断言。 |
| 4 | [Aligning Requirement for Large Language Model's Code Generation](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/55/Aligning-Requirement-for-Large-Language-Model-s-Code-Generation) | Specine 提取模型实际理解的规格，识别与输入规格不符的内容并对齐。 | 甲 · 从测试反向读出它要求的条件，与原句逐项核对，在每轮修复后复查。 | 原任务是代码生成。同一模型做正反向翻译仍可能保留同一误读。 |
| 5 | [RBCTest: Leveraging LLMs to Mine and Verify Oracles of API Response Bodies for RESTful API Testing](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/247/RBCTest-Leveraging-LLMs-to-Mine-and-Verify-Oracles-of-API-Response-Bodies-for-RESTfu) | RBCTest 从 API 文档挖掘响应约束，先观察上下文、再确认约束，最后生成测试。 | 甲 · 每条断言绑定原句、适用条件和可观测字段。先验证约束存在，再写检查器。 | 发现文档与响应不一致时，仍需区分文档、实现和检查器的问题。 |
| 6 | [ADARULE: LLM-Driven Natural Language to LTL Conversion via Pattern-Adaptive Rule Induction](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/293/ADARULE-LLM-Driven-Natural-Language-to-LTL-Conversion-via-Pattern-Adaptive-Rule-Indu) | ADARULE 对照预测与标准时序逻辑公式，从失败翻译中归纳新的语言模式规则。 | 甲 · 在独立开发集积累“仅当”“直到”“若未发生”等易错表达的翻译规则。 | 依赖可信公式或人工标签，不能让隐藏评测结果参与归纳。 |
| 7 | [HoarePrompt: Structural Reasoning About Program Correctness in Natural Language](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/164/HoarePrompt-Structural-Reasoning-About-Program-Correctness-in-Natural-Language) | HoarePrompt 借鉴最强后置条件与归纳推理，逐点描述可达状态，再判断其是否符合自然语言需求。 | 甲乙 · 把失败轨迹缩成前置状态、关键事件和后置状态，找出哪一条义务先被破坏。 | 模型描述的状态仍可能出错，应回放运行轨迹或做独立约束检查。 |

### 上下文选择、执行路径与测试场景

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 8 | [Measuring the Influence of Incorrect Code on Test Generation](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/15/Measuring-the-Influence-of-Incorrect-Code-on-Test-Generation) | 比较给模型正确实现、错误实现与自然语言描述时，所生成测试的准确性、覆盖率和检错能力。 | 甲乙 · 固定需求和预算，切换可见实现，测误报与漏报的配对变化。 | 显示实现会影响测试生成，单例上仍须另找证据判定哪一方错。 |
| 9 | [Retrieval-Augmented Test Generation: How Far Are We?](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/121/Retrieval-Augmented-Test-Generation-How-Far-Are-We-) | 在机器学习库 API 上比较文档、历史 issue 和社区问答检索。覆盖收益与测试正确性收益并不一致。 | 甲 · 历史问题用于补边界输入，正式文档用于约束预期，分开消融两类检索。 | 历史修复可能泄漏答案或对应旧版本，需设时间截点。 |
| 10 | [LSPRAG: LSP-Guided RAG for Language-Agnostic Real-Time Unit Test Generation](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/147/LSPRAG-LSP-Guided-RAG-for-Language-Agnostic-Real-Time-Unit-Test-Generation) | LSPRAG 调用语言服务器，获取符号的定义和引用，压缩跨文件测试上下文。 | 甲 · 将可调用接口、参数和依赖传给场景生成器，减少不存在的调用。 | 能定位符号只能支撑接口用法，不能据此推断业务预期。 |
| 11 | [SAINT: Service-level Integration Test Generation with Program Analysis and LLM-based Agents](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/143/SAINT-Service-level-Integration-Test-Generation-with-Program-Analysis-and-LLM-based-) | SAINT 静态提取服务端点并建立操作依赖图，按调用顺序生成可执行的集成场景。 | 甲 · 对有状态任务先构造对象、调用顺序和触发动作，再验证后置条件。 | 从现有代码抽取的流程可能遗漏尚未实现的需求。 |
| 12 | [LLM Test Generation via Iterative Hybrid Program Analysis](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/36/LLM-Test-Generation-via-Iterative-Hybrid-Program-Analysis) | Panta 迭代结合静态控制流和动态覆盖，定位未触达路径并生成补充测试。 | 甲 · 每轮区分“需求条件尚未触发”和“已经触发但没有检查”。 | 路径覆盖可诊断输入不足，无法衡量断言是否真的能拒绝违规行为。 |
| 13 | [TestWeaver: Execution-aware, Feedback-driven Regression Testing Generation with Large Language Models](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/277/TestWeaver-Execution-aware-Feedback-driven-Regression-Testing-Generation-with-Large) | TestWeaver 使用目标行后向切片、控制流相近的测试和带变量状态的执行注释指导生成。 | 甲乙 · 只给场景生成器失败前状态与相关切片，复用接近目标的样例。 | 将实际返回值直接提供给预言生成器，可能把缺陷固化成预期。 |
| 14 | [E-Test: E'er-Improving Test Suites](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/84/E-Test-E-er-Improving-Test-Suites) | E-Test 从生产场景中发现当前套件尚未测试的执行情况，再生成补充测试。 | 甲 · 记录历史与新增场景的差集，在预算内优先补状态组合。 | 生产中出现过的行为未必合规。没有生产轨迹时只能借鉴差集机制。 |

### 回归意图、故障复现与反例缩减

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 15 | [Testora: Using Natural Language Intent to Detect Behavioral Regressions](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/10/Testora-Using-Natural-Language-Intent-to-Detect-Behavioral-Regressions) | Testora 对比 PR 前后的执行差异，参照标题、说明与提交消息区分预期变化和意外回归。 | 乙 · 版本演化任务先定位行为变化，再检查获授权的变更文本是否覆盖它。 | 依赖前后版本与变更意图。单版本任务不能假定旧版本正确。 |
| 16 | [Characterizing Regression Bug‑Inducing Changes and Improving LLM‑Based Regression Bug Detection](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/140/Characterizing-Regression-Bug-Inducing-Changes-and-Improving-LLM-Based-Regression-Bug) | 区分变更本身的逻辑错误与破坏其他代码依赖假设的兼容性错误，并据此辅助回归检测。 | 乙 · 把依赖版本、调用约定与夹具不匹配从目标逻辑错误中分离。 | 分类源自 Java 回归变更，不能直接当作生成测试的真值。 |
| 17 | [Issue2Test: Generating Reproducing Test Cases from Issue Reports](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/87/Issue2Test-Generating-Reproducing-Test-Cases-from-Issue-Reports) | Issue2Test 检索项目上下文，结合编译和运行反馈，迭代到测试按 issue 中描述的原因失败。 | 乙 · 要求失败位置、触发条件和异常类型与目标条款对应，过滤无关崩溃。 | 发现同一症状仍可能有多种根因，尤其当 issue 本身不完整时。 |
| 18 | [AssertFlip: Reproducing Bugs via Inversion of LLM-Generated Passing Tests](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/85/AssertFlip-Reproducing-Bugs-via-Inversion-of-LLM-Generated-Passing-Tests) | AssertFlip 先构造在已知缺陷行为上通过的测试，再翻转检查以复现缺陷。 | 乙 · 将反向断言作为诊断探针，验证测试是否对目标差异敏感。 | 取反通常有多个可能结果。直接翻转无法推出需求允许的完整结果集合。 |
| 19 | [Input Reduction Enhanced LLM-based Program Repair](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/232/Input-Reduction-Enhanced-LLM-based-Program-Repair) | ReduceFix 让模型生成输入缩减器，保留触发故障的条件，用更短的输入指导程序修复。 | 乙 · 缩减时同时保留输入合法性、目标条款已触发和同类失败，得到可回放反例。 | 只要求缩减后仍报错，可能把原始故障换成无关异常。 |

## FSE 2026 研究轨 Research Papers

### 交叉验证、对照输入与断言质量

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 20 | [CASCADE: Detecting Inconsistencies between Code and Documentation with Automatic Test Generation](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/131/CASCADE-Detecting-Inconsistencies-between-Code-and-Documentation-with-Automatic-Test) | CASCADE 由同一文档生成测试和替代实现。原实现失败且替代实现通过同一测试时，才报告不一致。 | 乙 · 最直接的对照组。复现这条判定规则后，再分别核验测试是否误拒合法输出、实际行为是否违反需求。 | 替代实现和测试可能共享误读。报告不一致并未完成责任归因。 |
| 21 | [WebTestPilot: Agentic End-to-End Web Testing against Natural Language Specification by Inferring Oracles with Symbolized GUI Elements](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/207/WebTestPilot-Agentic-End-to-End-Web-Testing-against-Natural-Language-Specification-b) | WebTestPilot 将关键 GUI 元素符号化，把断言限制在明确定义的符号及状态关系上，降低预言幻觉。 | 甲乙 · 建立允许观测的返回值、公开状态和交互事件清单，只让检查器引用可见证据。 | GUI 中的符号约束无法替代业务语义。没有合适观测点时应标明无法检验。 |
| 22 | [Generalizing Test Cases for Comprehensive Test Scenario Coverage](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/209/Generalizing-Test-Cases-for-Comprehensive-Test-Scenario-Coverage) | TestGeneralizer 从焦点方法和初始测试还原场景，生成模板、实例，再借助项目知识转为可执行测试。 | 甲 · 同一条款保留多个触发状态和输入族，在实例化后验证原来的测试意图是否仍在。 | 已有测试可能已将错误的预期写死。只扩充输入仍可能复制该错误。 |
| 23 | [TestTailor: Generating High-Coverage Tests via Path-Proximal Tests with LLMs](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/36/TestTailor-Generating-High-Coverage-Tests-via-Path-Proximal-Tests-with-LLMs) | TestTailor 从接近目标路径的测试出发，定位分歧点并提取符号约束，指导测试到达目标。 | 甲 · 为尚未触发的需求找最接近的现有输入，只改变导致偏离的参数。 | 路径可达性与规范正确性应分别验证。尚未实现的功能可能根本没有对应路径。 |
| 24 | [LLM-Assisted Input-Requirement-Aware Differential Testing of Array Programming Frameworks](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/107/LLM-Assisted-Input-Requirement-Aware-Differential-Testing-of-Array-Programming-Framew) | ArrayDiff 从 API 的类型和语义要求出发，在满足输入约束的前提下搜索复杂调用序列并进行差分。 | 甲乙 · 先独立验证输入是否合法，再讨论两个行为的差异是否有意义。 | 跨库接口可能允许不同输出，差分结果仍需对照文档裁决。 |
| 25 | [Failing with Purpose: Dangling Coverage-Guided Negative Test Generation from a Mechanized P4 Type System](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/196/Failing-with-Purpose-Dangling-Coverage-Guided-Negative-Test-Generation-from-a-Mechan) | 把 P4 类型规则形式化，识别一旦违背就会引发类型错误的前提，以违反这些前提的情况衡量负例覆盖。 | 甲 · 构造对照输入时尽量只改变一个有明确失败语义的条件，并记录该条件是否被检查。 | 自然语言前置条件之外的行为往往未定义。只有明确要求拒绝时才能写负例断言。 |
| 26 | [MR-Coupler: Automated Metamorphic Test Generation via Functional Coupling Analysis](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/200/MR-Coupler-Automated-Metamorphic-Test-Generation-via-Functional-Coupling-Analysis) | MR-Coupler 从具有功能耦合的方法对出发生成蜕变关系，用测试放大和变异分析筛选候选关系。 | 甲乙 · 缺少唯一精确输出时，改验需求支持的结果关系，并对关系单独做反例搜索。 | 代码耦合也可能反映共同缺陷，不能直接当作规范保证。 |
| 27 | [Revealing Regressions: A Comparative Study of State-Capture Strategies in Validating Program Behavior](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/189/Revealing-Regressions-A-Comparative-Study-of-State-Capture-Strategies-in-Validating-) | 系统比较状态观测范围、提取方式和深度，研究中间返回值、访问器及更深状态对回归检出的影响。 | 甲乙 · 把“已触发但未观察后果”和“已观察但断言过弱”分开。先补需求可见的中间结果或副作用。 | 更深的快照也可能误拒合法实现，必须用可接受的替代行为测误报。 |

### 执行反馈、失败诊断与验证预算

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 28 | [iCoRe: An Iterative Correlation-Aware Retriever for Bug Reproduction Test Generation](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/169/iCoRe-An-Iterative-Correlation-Aware-Retriever-for-Bug-Reproduction-Test-Generation) | iCoRe 分开检索源码和测试，结合文本相关性与调用关系，并用执行反馈迭代修正上下文。 | 甲乙 · 复用项目夹具和 API 用法。只有与当前条款直接相关的历史断言才进入候选证据。 | 检索结果越相似，越可能共享历史假设。故障复现率不能替代预言准确性。 |
| 29 | [Denoising Fault Localization with Test Line Proximity](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/22/Denoising-Fault-Localization-with-Test-Line-Proximity) | 统计故障定位中按执行位置距离失败的时间远近加权，减轻同一测试内其他成功断言的干扰。 | 乙 · 将执行记录按断言切分，优先检查与失败关系最紧密的状态变化。 | 靠近失败只提供排序信号，不能证明目标代码负有责任。 |
| 30 | [GREClue: Failure Indexing with Graph-based Failure Representation and Entropy-based Deep Clustering](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/35/GREClue-Failure-Indexing-with-Graph-based-Failure-Representation-and-Entropy-based-D) | GREClue 将运行时信息和语义信息表示成故障图，再用熵驱动的深度聚类归并失败。 | 乙 · 同一夹具或同一条误读造成多次报错时，先按根因线索聚合，再挑代表样本诊断。 | 同簇仍可能包含多个根因。重复失败也不代表多份独立支持。 |
| 31 | [Evaluating LLM-based Regression Test Generation](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/54/Evaluating-LLM-based-Regression-Test-Generation) | Cleverest 按提交消息、代码变更和输入格式生成回归测试，用最小改写研究提交意图的信息量。 | 甲 · 在相同预算下，分别移除或补全边界条件，检查生成测试是否只在相应语义处变化。 | 原实验面向有结构输入的程序和提交任务，不能直接外推到普通函数。 |
| 32 | [Automated Knowledge-Aware Test Reuse](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/81/Automated-Knowledge-Aware-Test-Reuse) | KATRER 把代码、文档、前后置条件、调用 API 等整合成测试特征，检查跨库复用时的语义兼容性。 | 甲 · 借用历史测试前先核对适用条件和预期，分别判定能否复用夹具与断言。 | 原文关注跨库迁移。单一仓库也要防范同名 API 的版本差异。 |
| 33 | [Boosting LLMs for Mutation Generation](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/97/Boosting-LLMs-for-Mutation-Generation) | SMART 检索真实缺陷，结合局部代码和监督微调生成更贴近实际问题的程序变异。 | 乙 · 用外部项目的历史错例设计挑战行为，单独报告可运行率、去重率和条款违背率。 | 能编译的变异未必违反目标需求。训练与评测缺陷必须隔离。 |
| 34 | [Clotho: Measuring Task-Specific Pre-Generation Test Adequacy for LLM Inputs](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/206/Clotho-Measuring-Task-Specific-Pre-Generation-Test-Adequacy-for-LLM-Inputs) | Clotho 用开放权重模型的隐藏状态和少量人工标签，在生成前估计任务输入可能失败的风险。 | 乙 · 将额外验证预算优先分给风险较高的输入，比较固定预算与按风险分配的收益。 | 输入难度不等于归因正确率。闭源接口通常无法照搬隐藏状态特征。 |

## ICSE 2026 其他分轨

### Software Engineering in Practice（SEIP）｜软件工程实践

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 35 | [LLM-Based Automated Diagnosis Of Integration Test Failures At Google](https://conf.researchr.org/details/icse-2026/icse-2026-software-engineering-in-practice/13/LLM-Based-Automated-Diagnosis-Of-Integration-Test-Failures-At-Google) | Google 的 Auto-Diagnose 从大量异构集成日志提取关键行、生成诊断摘要，在代码评审中展示。 | 乙 · 让每个候选根因引用可复查的日志和断言位置，再做最小回放。 | 日志摘要可能遗漏证据，评价应同时检查原始失败是否重现。 |
| 36 | [On the Flakiness of LLM-generated Tests for Industrial and Open-Source Database Management Systems](https://conf.researchr.org/details/icse-2026/icse-2026-software-engineering-in-practice/59/On-the-Flakiness-of-LLM-generated-Tests-for-Industrial-and-Open-Source-Database-Manag) | 对四个数据库系统重复运行生成测试，发现无顺序保证的集合常被误当作有序，已有测试的脆弱假设还会传给新测试。 | 甲乙 · 对顺序无要求时排列合法输出，检验是否误报。必要时隔离环境后多次重跑。 | 偶发失败可能源于环境或真实非确定行为。单次通过不能推翻原始失败。 |
| 37 | [AutoOracle: High-Quality C++ Test Oracle Generation via Data Quality-Driven and Filtering-Enabled LLMs](https://conf.researchr.org/details/icse-2026/icse-2026-software-engineering-in-practice/17/AutoOracle-High-Quality-C-Test-Oracle-Generation-via-Data-Quality-Driven-and-Filte) | AutoOracle 在 C++ 上筛选训练数据、微调模型，并过滤可疑的生成断言。 | 乙 · 增加断言筛查对照组，统计错误断言被移除的比例以及真缺陷测试被误删的比例。 | 通过编译与运行只能说明部分工程质量，不能证明断言由需求支持。 |
| 38 | [Hamster: A Large-Scale Study and Characterization of Developer-Written Tests](https://conf.researchr.org/details/icse-2026/icse-2026-software-engineering-in-practice/8/Hamster-A-Large-Scale-Study-and-Characterization-of-Developer-Written-Tests) | 从大规模人工编写的 Java 测试分析测试作用范围、夹具、断言、输入类型和模拟依赖。 | 甲 · 按依赖模拟、有无状态和断言结构分层报告生成难度。 | 人类测试的常用写法只反映实践分布，不能自动获得规范地位。 |

### New Ideas and Emerging Results（NIER）｜新思路与早期结果

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 39 | [When to Answer and When to Defer: A Decision Framework for Reliable Code Predictions](https://conf.researchr.org/details/icse-2026/icse-2026-nier/47/When-to-Answer-and-When-to-Defer-A-Decision-Framework-for-Reliable-Code-Predictions) | 把置信度校准、主动拒答和工具处理不确定样例放入同一决策流程。 | 乙 · 按证据不足程度选择重跑、补探针或暂缓判断，报告自动裁决比例与其中的错误率。 | 属于早期研究。阈值应在独立标注集选择，不能把模型自评分当作概率。 |

### ACM Student Research Competition（SRC）｜学生研究竞赛

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 40 | [Bug Relevant Test Generation for Better Fault Localization](https://conf.researchr.org/details/icse-2026/icse-2026-SRC/6/Bug-Relevant-Test-Generation-for-Better-Fault-Localization) | FLTestGen 从已有失败测试出发，围绕可疑方法生成更多与缺陷有关的样本，辅助定位。 | 乙 · 在失败输入附近生成成对探针，检查究竟是接口误用、单个断言还是程序行为改变。 | 学生竞赛初步结果，原任务针对代码定位，尚无测试责任标签。 |

## FSE 2026 其他分轨

### Industry Papers｜工业论文

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 41 | [Just-in-Time Catching Test Generation at Meta](https://conf.researchr.org/details/fse-2026/fse-2026-industry-papers/1/Just-in-Time-Catching-Test-Generation-at-Meta) | Meta 围绕变更生成用于主动抓错的失败测试，用规则和模型两类评估器减少误报与人工审核。 | 乙 · 保留有证据的红灯测试，按每确认一个真缺陷需审核的候选数衡量成本。 | 变更场景有人工反馈，和通用需求测试的环境不同。候选数量不等于已确认缺陷数。 |
| 42 | [Dynamic Cogeneration of Bug Reproduction Test in Agentic Program Repair](https://conf.researchr.org/details/fse-2026/fse-2026-industry-papers/35/Dynamic-Cogeneration-of-Bug-Reproduction-Test-in-Agentic-Program-Repair) | 在 Google 的自动修复实践中联合生成修复与复现测试，利用测试改动信息筛选补丁，并分析联合生成失败的轨迹。 | 乙 · 比较联合生成与彼此隔离的生成过程，检查二者是否一致地偏离需求。 | 补丁和测试相互配合并不能证明两者都正确。 |
| 43 | [Understanding and Mitigating Hallucinations in Industrial LLM-based Unit Test Generation](https://conf.researchr.org/details/fse-2026/fse-2026-industry-papers/58/Understanding-and-Mitigating-Hallucinations-in-Industrial-LLM-based-Unit-Test-Generat) | DEHALL 通过异构图补足上下文，再以静态分析针对导入、字段与方法调用错误修复测试。 | 乙 · 先修依赖与接口错误，约束修复器不能顺手改掉业务预期。 | 解决编译问题后仍需复查测试是否覆盖原义务。 |
| 44 | [Fun2spec: Code Contract Synthesis At Scale](https://conf.researchr.org/details/fse-2026/fse-2026-industry-papers/60/Fun2spec-Code-Contract-Synthesis-At-Scale) | Fun2spec 为 C++ 合成带量词的一阶逻辑合约，通过自动验证和针对错误的反馈改进候选。 | 甲乙 · 对可形式化的条款设置显式检查，报告合约强度和实际可证范围。 | 从代码合成的合约与被测实现有共同来源，不宜作为独立裁判。 |

### Tool Demonstrations｜工具演示

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 45 | [SpecPylot: Python Specification Generation with Large Language Models](https://conf.researchr.org/details/fse-2026/fse-2026-demonstrations/29/SpecPylot-Python-Specification-Generation-with-Large-Language-Models) | SpecPylot 为 Python 合成 icontract 合约，通过 CrossHair 寻找反例，出现反例时只修改合约。 | 乙 · 借用有界反例搜索，分别检查放松合约和改变实际行为各会造成什么后果。 | 若实现也可能有错，则默认只修合约会压掉真缺陷。未找到反例也不是证明。 |
| 46 | [TestAgent: A Multi-Agent LLM Framework for Repository-Level Unit Test Generation](https://conf.researchr.org/details/fse-2026/fse-2026-demonstrations/30/TestAgent-A-Multi-Agent-LLM-Framework-for-Repository-Level-Unit-Test-Generation) | TestAgent 以仓库代码知识图谱辅助规划、生成和评审三个智能体，根据执行反馈迭代改进测试。 | 甲乙 · 作为多智能体流程对照，固定模型与预算后单独测试证据隔离和归因规则的增益。 | 按角色拆分并不保证证据独立，也不能保证需求没有被代码带偏。 |

### Journal-First Paper｜期刊论文报告

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 47 | [Requirements Coverage-Guided Minimization for Natural Language Test Cases](https://conf.researchr.org/details/fse-2026/fse-2026-journal-first/33/Requirements-Coverage-Guided-Minimization-for-Natural-Language-Test-Cases) | RTM 在已有需求追踪关系下，以文本相似度和遗传算法筛选预算内覆盖需求的多样化测试子集。 | 甲 · 将条款追踪作为第一层，再用能否区分合法与违规行为筛选保留的用例。 | 研究对象是已有追踪关系的自然语言测试。文本覆盖不等于执行时实际检验了要求。 |
| 48 | [HumanEvalComm: Benchmarking the Communication Competence of Code Generation for LLMs and LLM Agent](https://conf.researchr.org/details/fse-2026/fse-2026-journal-first/21/HumanEvalComm-Benchmarking-the-Communication-Competence-of-Code-Generation-for-LLMs-) | 通过不一致、有歧义和不完整的编程题面，评估模型能否发现问题并提出澄清问题。 | 甲 · 将追问质量改成可测目标，统计一次具体询问能消除多少互斥断言。 | 需要真实可用的澄清来源。离线时应保留未知，不让模型自己替用户作答。 |

### Ideas, Visions and Reflections｜研究构想与反思

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 49 | [Towards Automated Test Adaptation in Fork Ecosystems via Large Language Models](https://conf.researchr.org/details/fse-2026/fse-2026-ideas-visions-and-reflections/43/Towards-Automated-Test-Adaptation-in-Fork-Ecosystems-via-Large-Language-Models) | 通过编译器反馈在分叉项目之间适配测试，修复 API 与依赖演进造成的不兼容。 | 甲乙 · 把版本适配与预期变化分为两步，前一步只改夹具和接口。 | 属于探索性分轨，编译适配成功后仍需检验原意是否保留。 |

### Student Research Competition｜学生研究竞赛

| 编号 | 论文与会议原页 | 论文做了什么 | 可迁移的具体做法 | 适用边界 |
| --- | --- | --- | --- | --- |
| 50 | [A Qualitative and Quantitative Exploration of LLM-Based Test Generation Repair Loops](https://conf.researchr.org/details/fse-2026/fse-2026-student-research-competition/8/A-Qualitative-and-Quantitative-Exploration-of-LLM-Based-Test-Generation-Repair-Loops) | 检查 Java 测试从损坏到修复的配对样本，归纳修复反模式，包括虚构类以换取测试通过。 | 乙 · 比对修复前后引用的真实目标、断言和失败条件，防止绕开被测对象。 | 学生竞赛的样本范围有限，反模式可用于审计和消融。 |

## 两项设计最需要验证的差异

**甲需要跨过“有测试映射到需求”这一步。** 第 1 项已经会找区分不同规格的轨迹，第 22 项已有场景模板泛化，第 47 项能按需求追踪关系压缩套件。可检验的增量是固定同一条款和同一测试，检查条件是否真正触发、测试是否观测到规定后果、断言能否区分合规与违规。对每次修复前后的测试重放同一批独立样例，分开统计漏检增加和误报增加。

**乙要超越“替代实现通过就怀疑源码”。** [CASCADE 原文第 3–4 页](https://arxiv.org/pdf/2604.19400#page=3) 已用文档生成测试和替代实现交叉核验。若需求只要求返回去重后的元素且允许任意顺序，测试却要求固定顺序，那么替代实现恰好通过也不能证明当前实现有错。更强的诊断需要两个可复查的证据。第一个证据展示测试拒绝了哪一种明确允许的输出，第二个证据展示实际运行漏掉了哪个必需元素等真实违例。若二者同时存在，应保留双错标签，确保修复断言后仍能检出该违例。未找到证据的维度保留未知。

**防止评测泄漏。** 在 [SpecGuardBench 第 4.3 节](https://arxiv.org/pdf/2610.16870#page=8)与[附录 D.2](https://arxiv.org/pdf/2610.16870#page=17) 的设置下，生成阶段应只用公开材料自行提出诊断探针，隐藏实现和见证输入留给独立评测。场景只携带 `args` 与 `kwargs`，预期结果和判定逻辑留在检查器。比较时固定模型与执行预算，分别报告合规实现误报、违规实现检出、两者同时满足的任务比例，以及归因的自动裁决比例与错误率。第 8、20、27、41 项分别提供了实现诱导、交叉验证、观测选择和人工审核成本方面的对照依据。
