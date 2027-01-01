# 论文调研总账

## 1. 调研原则

论文按“Benchmark / Agent 系统 / 具体方法 / 实证研究 / 相关技术”分类。它们的指标和输入条件不同，不能直接比较原论文分数。

当前仓库已有较完整的会议检索与近邻分析，优先复用：
- [15 篇直接相关工作及证据等级](../triad/literature/papers.md)
- [方法差异与可证伪点](../triad/literature/idea-grounding.md)
- [检索范围和状态边界](../triad/literature/search-notes.md)
- [ICSE/FSE 2026 论文清单](../文献-ICSE-FSE-2026.md)
- [ASE/ISSTA 2026 论文清单](../文献-ASE-ISSTA-2026.md)
- [2027 线索](../文献-2027.md)

以下是当前必须保留的核心文献地图。会议状态以仓库已有检索记录为起点，正式投稿前逐篇复核 DOI、主会轨道、版本和代码。

## 2. Benchmark 与任务定义

| 工作 | 类型 | 输入/输出和评价重点 | 与本研究关系 |
|---|---|---|---|
| [SpecGuardBench](https://arxiv.org/abs/2610.16870) | Benchmark | 自然语言规格 + 仓库/正确性未知实现 → validation harness；检查违规检出与合法实现接受 | 当前主基准，不是 Agent，也不是待对比的一个 Agent |
| [Req2Test-Bench](https://arxiv.org/abs/2610.36584) | Benchmark | 目标实现隐藏条件下的项目级需求测试生成 | 补充评价源码不可见/受限条件下的场景生成能力 |
| [TestExplora](https://proceedings.mlr.press/v306/liu26ct.html) | Benchmark/研究框架 | 仓库级主动 Bug 发现与测试生成 | 可作为外部迁移评价，需先核对任务与数据契约 |

## 3. 最直接的方法与 Agent 参考

| 工作 | 类型/会议 | 核心方法 | 迁移点与边界 |
|---|---|---|---|
| [SeGa](https://arxiv.org/abs/2604.23509) | Agent 系统，ISSTA 2026 | 完整 PRD 建语义知识库；Semantic Reasoning Agent 检索目标功能并推导业务场景；Test Generation Agent 结合源码生成单元测试 | 是真正的双 Agent 系统。PRD 是长文档级输入，重点在工业业务逻辑缺陷发现；不能直接等同于单条需求 + 正确性未知实现 + Faithfulness 评价 |
| [CASCADE](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/131/CASCADE-Detecting-Inconsistencies-between-Code-and-Documentation-with-Automatic-Test) | 方法，FSE 2026 | 利用文档生成测试，对代码与文档不一致进行检测 | 直接近邻；必须比较其文档/代码交叉检查和本研究的独立需求裁决 |
| [DCAware](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/91/Escaping-the-Self-Repair-Trap-Improving-Test-Oracle-Generation-via-Dual-Context-Awar) | 方法，ASE 2026 | 双上下文测试 Oracle 生成，避免反馈修复弱化判据 | 与本研究的修订退化问题高度相关；应作为强方法对照 |
| [Measuring the Influence of Incorrect Code on Test Generation](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/15/Measuring-the-Influence-of-Incorrect-Code-on-Test-Generation) | 实证研究，ICSE 2026 | 控制代码正确性，测量错误源码对测试生成的影响 | 支撑源码误导动机；区分相关性和可执行反例 |
| [IntentionTest](https://arxiv.org/abs/2507.20619) | 方法/Agent 工作流，ISSTA 2026 | 结构化验证意图 + 项目测试检索 + Retrieval-and-Edit | 测试意图、仓库知识复用基线；预期结果是否独立于源码需要单独评价 |
| [ConUT](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/169/ConUT-Condition-Aware-Test-Generation-for-Complex-Java-Code) | 方法，ISSTA 2026 | 条件感知测试生成，分支反向追踪字段与调用以构造输入 | 可迁移输入构造和可达性分析；不能替代需求判据验证 |
| [PropCov](https://conf.researchr.org/details/issta-2026/issta-2026-research-papers/37/PropCov-Effective-Coverage-Reporting-for-Property-Based-Testing) | 方法，ISSTA 2026 | 结合静态分析与性质测试估计覆盖缺口 | 输入搜索/覆盖缺口基线 |
| [PROBE](https://aclanthology.org/2026.findings-acl.683/) | 方法，Findings of ACL 2026 | 主动合成仍满足当前性质但能暴露性质不足的反例程序 | 与反例挑战接近；需额外检查合法变化误拒 |
| [WebTestPilot](https://arxiv.org/abs/2602.11724) | Agent 系统，FSE 2026 | 需求驱动 GUI 状态建模、前后置条件和端到端测试 | Oracle 推导与跨步骤状态技术参考；测试对象是 GUI，不是仓库级函数 |
| [Misguidance Effect](https://arxiv.org/abs/2607.22883) | 方法/实证，ISSTA 2026 | 研究 Buggy Code 误导测试 Oracle，并用 Docstring 作为替代上下文 | 错误源码误导和 Buggy/Fixed 对照参考；生成 Docstring 本身仍可能继承源码错误 |

## 4. 其他关键相关工作

- [Rethinking the Influence of Source Code on Test Case Generation](https://arxiv.org/abs/2409.09464)：正确/错误源码对 LLM 测试生成影响的实证研究。
- [AugmenTest](https://arxiv.org/abs/2501.17461)：文档和注释驱动的测试断言生成。
- [Do LLMs Generate Useful Test Oracles?](https://conf.researchr.org/details/ase-2025/ase-2025-papers/10/Do-LLMs-Generate-Useful-Test-Oracles-An-Empirical-Study-with-an-Unbiased-Dataset)：测试 Oracle 的大规模实证评价。
- [How Many Code and Test Cases Are Enough?](https://proceedings.iclr.cc/paper_files/paper/2026/hash/4050d012bcba07685bd177ef3a381054-Abstract-Conference.html)：错误代码与测试用例的矩阵视角。
- [Beyond Coverage: Automatic Test Suite Augmentation](https://doi.org/10.1145/3798251)：变异测试驱动的测试套件扩充。
- [SpecBridge](https://arxiv.org/abs/2612.01482)：自然语言形式化计划和 Lean 规约。
- [C-GRiD](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/49/Neuro-symbolic-Requirements-Elicitation-Utilizing-Formal-Verification-Counterexample)：反例驱动的需求澄清。
- [Specification Grounding Drives Test Effectiveness for LLM Code](https://arxiv.org/abs/2607.06636)：需求约束对测试有效性的影响。
- [TestPrism](https://arxiv.org/abs/2610.12289)：超越单一参考实现的测试评价。

## 5. 不能混淆的研究类型

- SpecGuardBench、Req2Test-Bench 是 Benchmark，不是 Agent。
- SeGa、WebTestPilot 是 Agent 系统。
- Misguidance Effect、DCAware、CASCADE 等是方法/实证研究，不能仅凭“用了 LLM”就全部叫 Agent。
- SeGa 的完整 PRD 知识库输入，与当前 SpecGuardBench 的逐条需求任务设定不同；SeGa 的缺陷检出指标不能直接与 SpecGuardBench Faithfulness 比较。
- 不同工作对源码可见性、目标实现是否隐藏、合法替代实现数量、测试运行环境和指标定义不同，必须先对齐任务再谈分数。

## 6. 当前研究定位的文献要求

后续方法设计至少要回答：
1. 相对 SeGa/CASCADE：新增的独立需求裁决到底是什么？
2. 相对 DCAware：测试修订如何避免削弱已有判据？
3. 相对 PROBE/变异测试：如何同时检验违规检出和合法变化接受？
4. 相对 ConUT/PropCov：输入搜索是否增加了真正的行为区分，而非只增加覆盖？
5. 相对 Misguidance：如何避免从错误源码恢复出错误规格？
6. 相对 SpecGuardBench：在相同官方数据和评分口径上，Faithfulness 是否真实提升？

没有回答这些问题之前，不宣称新颖性。
