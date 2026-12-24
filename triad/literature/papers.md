# 与两项方法直接相关的工作

按对研究问题的启发度和本次可核验证据分别评分。5 表示直接竞争或可核对原始工件，4 表示有具体技术或实验可迁移，3 表示只有框架线索或未交叉核实。基准的启发度记 NA。评分用于本项目内排序，不评价论文或会议质量。大部分据会议摘要和预印本摘要整理，未复现这些工作。

| 工作 | 状态 | 启发 / 证据 | 已有工作 | 可借鉴之处和需要验证的差异 |
|---|---|---|---|---|
| 1. [Measuring the Influence of Incorrect Code on Test Generation](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/15/Measuring-the-Influence-of-Incorrect-Code-on-Test-Generation) | ICSE 2026 · 会议页 | 4 / 4 | 直接操纵代码正确性，观察测试生成变化。 | 控制代码条件和自然语言，分别量化错误检出与合法行为误拒。需要把相关性与具体断言的错误区分。 |
| 2. [CASCADE: Detecting Inconsistencies between Code and Documentation with Automatic Test Generation](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/131/CASCADE-Detecting-Inconsistencies-between-Code-and-Documentation-with-Automatic-Test) | FSE 2026 · 会议页 | 5 / 4 | CASCADE 用文档生成替代代码，对文档测试做交叉检查。 | 最接近的三方路线。本文固定输入，在同一观测接口替换结果，允许两边同时有问题。应比较替代实现筛选。 |
| 3. [Escaping the Self-Repair Trap: Improving Test Oracle Generation via Dual-Context Awareness](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/91/Escaping-the-Self-Repair-Trap-Improving-Test-Oracle-Generation-via-Dual-Context-Awar) | ASE 2026 · 会议页 | 5 / 4 | DCAware 指出迭代修复可能弱化判据，结合静态上下文和动态状态。 | 单轮高质量上下文是强对照。我们的修订准入条件是保留每一项既有区分。 |
| 4. [ConUT: Condition-Aware Test Generation for Complex Java Code](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/169/ConUT-Condition-Aware-Test-Generation-for-Complex-Java-Code) | ISSTA 2026 · 会议页 | 4 / 4 | ConUT 由分支反向追踪字段与调用，给出构造配置。 | 将可达性拆出来。即使到达分支，还要检验需求生效时断言会响应。当前实现由模型找配置，未移植静态分析。 |
| 5. [Generating Project-Specific Test Cases with Requirement Validation Intention](https://doi.org/10.1145/3832181) | ISSTA 2026 · 会议题名及作者预印本 | 5 / 4 | IntentionTest 将验证意图拆成场景和期望，再结合项目事实。 | 结构化意图已有先例。应比较仅意图提示，与冻结意图后可执行反事实回放的差值。 |
| 6. [PropCov: Effective Coverage Reporting for Property-Based Testing](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/37/PropCov-Effective-Coverage-Reporting-for-Property-Based-Testing) | ISSTA 2026 · 会议页 | 4 / 4 | PropCov 用静态分析与性质测试估计可达覆盖上限并反馈缺口。 | 借鉴缺口驱动搜索。这里记录有判别证据的需求条件，尚无可达上限证明。 |
| 7. [Beyond Coverage: Automatic Test Suite Augmentation for Enhanced Effectiveness using Large Language Models](https://doi.org/10.1145/3798251) | OOPSLA 2026 · DBLP 与作者机构记录 | 4 / 4 | 基于变异测试扩充测试套件，表明控制流覆盖有盲点。 | 需和同预算程序变异引导比较。我们的干预在运行后观测值上，不能等同真实变异杀死。 |
| 8. [How Many Code and Test Cases Are Enough? Evaluating Test Cases Generation from a Binary-Matrix Perspective](https://proceedings.iclr.cc/paper_files/paper/2026/hash/4050d012bcba07685bd177ef3a381054-Abstract-Conference.html) | ICLR 2026 · 正式论文集 | 5 / 4 | 用错误代码与用例的执行矩阵研究冗余和区分能力。 | 把行改成同一输入的合法及违规观测，列改为断言。精确小规模支撑集优于单计通过数，仍须冻结验证。 |
| 9. [Beyond Superficial Tests: Adversarial Refinement for Reliable Property-Based Testing](https://aclanthology.org/2026.findings-acl.683/) | Findings of ACL 2026 · ACL Anthology，非主会 | 5 / 4 | PROBE 主动合成能通过性质的错误实现并迭代补强。 | 最接近第一项。需补充合法变化与真实观测一侧，尤其检验加强判据后的误拒。 |
| 10. [DPIAgent: Divide, Protocol, Isolate for Agentic Reproduction Test Generation](https://arxiv.org/abs/2608.23341) | NeurIPS 2026 · 会议题录及作者预印本 | 4 / 4 | DPIAgent 将复现测试拆为缺陷探索和测试生成，显式交接并隔离工具。 | 按证据职责拆上下文，避免盲审看到最初判定。隔离会话本身无法构成贡献。 |
| 11. [TestExplora: Benchmarking LLMs for Proactive Bug Discovery via Repository-Level Test Generation](https://proceedings.mlr.press/v306/liu26ct.html) | ICML 2026 · 正式论文集 | NA / 4 | TestExplora 关注仓库级主动缺陷发现，区分从现有代码回归和主动寻找错误。 | 可做外部迁移，需先核查自然语言边界、修复版本和可用接口，不能直接混算分数。 |
| 12. [Rethinking Mutation Testing When the Natural Language Specification Is the Program](https://arxiv.org/abs/2612.16085) | ICSE 2027 线索 · 作者 arXiv 注记 ICSE 2027 | 5 / 4 | SpecMut 扰动自然语言条款，再生成代码并建立条款与测试矩阵。 | 直接竞争项。主任务保持需求不动，比较基于程序或观测的干预与条款扰动的代价和误拒。 |
| 13. [ECLoop: An Evidence-Conditioned Execution Layer for Coding Agents](https://arxiv.org/abs/2607.28815) | AAAI 2027 线索 · 作者 arXiv 注记主会接收 | 4 / 3 | ECLoop 让代码编辑或提交依赖前置证据。 | 借鉴提交条件。本文用逐行判定保持来准入测试变更，非通用证据数量门槛。 |
| 14. [Teaching Agents to Code Reliably](https://arxiv.org/abs/2610.03984) | ICLR 2027 线索 · 项目页列 ICLR 2027，arXiv 称投稿 | 4 / 4 | 通过回退补丁比较行为，研究自身测试选择错误补丁的问题。 | 同一批观测比较两个测试版本，固定源码。反向回放可以证伪单次通过的结论。 |
| 15. [SpecGuardBench: Can Coding Agents Construct Reliable Validation Harnesses from Natural Language Specifications?](https://arxiv.org/abs/2610.16870) | ICLR 2027 线索 · 作者主页列 ICLR 2027，arXiv 仍标在审 | NA / 5 | SpecGuardBench 将测试冻结，联合评估对当前规格违规和其他规格变化的判断。 | 与本地代码和复现结果对接。只作终局评测，变异、witness 和官方判定不进入生成。 |

## 交叉核验

IntentionTest 的[作者预印本](https://arxiv.org/abs/2507.20619)与会议题名不同。OOPSLA 论文另有[机构记录](https://eprints.gla.ac.uk/397763/)。[Teaching Agents 项目页](https://ahmd-mohsin.github.io/teaching-agents/)与 [SpecGuardBench 作者页面](https://haoyetiancoder.github.io/publications.html)列出 ICLR 2027。2027 年条目不据此批量认定已经正式出版。

## 补充对照

- [AssertFlip: Reproducing Bugs via Inversion of LLM-Generated Passing Tests](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/85/AssertFlip-Reproducing-Bugs-via-Inversion-of-LLM-Generated-Passing-Tests)。先构造可通过的错误行为测试再翻转。可比较无约束翻转是否增加误拒。
- [Generalizing Test Cases for Comprehensive Test Scenario Coverage](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/209/Generalizing-Test-Cases-for-Comprehensive-Test-Scenario-Coverage)。从测试泛化到场景覆盖。应评估场景覆盖增加是否真正改变判断。
- [Documentation vs. Code Patterns: What Drives LLM-Based Exception Oracle Generation?](https://arxiv.org/abs/2608.00884)。异常判据可能依赖代码模式。考虑按返回值、异常和状态读写分层。
- [Themis: Automated Constraint-Aware Test Synthesis Framework for Code Reinforcement Learning](https://ojs.aaai.org/index.php/AAAI/article/download/40741/44702)。提取约束并据此过滤输入。合法输入是反事实有效的前提。
- [VerifyMAS: Hypothesis Verification for Failure Attribution in LLM Multi-Agent Systems](https://arxiv.org/abs/2605.17467)。用假设验证做失败归因。本文直接观察违规被放过或合法变化被误拒的位置。
- [Auditing and Decomposing Feedback-Driven Evolution in LLM Test Generation under the Oracle Problem](https://arxiv.org/abs/2608.19626)。独立实现面板与语义审计揭示单一参照的偏差。多模型一致性不能取代人工核验。
- [TestPrism: Rethinking Test Evaluation Beyond a Single Reference](https://arxiv.org/abs/2610.12289)。同时接受多个合法候选和拒绝违规候选，激励在固定证据上比较修订。
