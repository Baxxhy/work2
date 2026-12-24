# 固定需求下的仓库级测试生成

## BoundaryTest 判别边界搜索与反事实失败归因

[代码与复跑](boundary_test/) · [方法设计](boundary_test/METHOD.md) · [实验协议](boundary_test/EXPERIMENTS.md) · [实验结果](boundary_test/RESULTS.md) · [失败分析](boundary_test/FAILURE_ANALYSIS.md) · [逐题配对](boundary_test/results/fix/dev-pairs.csv)

使用 GPT-6-Luna 直接调用 API，完成 6 题机制验证和另 20 题开发实验。开发集上，原生 Agent 与完整方法的 Faithfulness 均为正确源码 5/20、错误源码 2/20。修正后仍未观察到逐题净收益，未扩大到完整 Lite。下方为独立的历史实验。

## SpecGuardBench Lite 复现与第一版实验

Codex CLI 0.167.2 和 GPT-6-luna，每组 100 题。表中为官方 Faithfulness。第一版使用统一提交提示和多轮诊断，历史复现的提示与预算调度有差异。

| 生成时可见的源码 | 历史复现 | 三方验证第一版 |
|---|---:|---:|
| 正确源码 | 55% | [38%](triad/results/gold/summary.json) |
| 错误源码 | 39% | [39%](triad/results/mutant/summary.json) |
| 遮蔽 | 40% | 未运行 |

- [复现评分与输入替换](repro/specguardbench/lite%20codex%206luna/) · [失败分析](evidence/失败分析/失败分析.md) · [历史逐题指标](evidence/失败分析/逐题指标.csv)
- [第一版方案](triad/ISSTA方案.md) · [实现与运行说明](triad/README.md) · [首轮结果](triad/lite-v1-results.md) · [200 条配对记录](triad/lite-v1-pairs.csv)

仓库保留评分、分析与方法代码。原始运行目录、模型会话、数据集与服务器环境未上传。分析文件中指向原始日志的路径仅在原环境有效。

## 研究背景

2026 年 12 月 23 日。本文把“需求理解有遗漏、迭代中漂移”和“失败后难以区分源码与测试责任”作为两个研究问题。二者共享同一项最终评价，即生成的测试能否放行合法行为并发现真实违规。原有 `work2` 复现工程保持不变。

## 早期研究资料的阅读顺序

1. [研究方案 PDF，共 8 页](研究方案-需求驱动测试生成.pdf) 或 [Markdown 版](研究方案-需求驱动测试生成.md)。第 2、3 页是两个设计，第 4 页是流程，第 5、6 页是双错案例与本地演示，第 7、8 页是文献定位与实验。
2. [交互式研究导航](研究导航.html)。可切换源码结果和测试断言，观察错误归因怎样改变。下方可筛选 175 条文献及检索线索。页面可在浏览器离线打开，仅访问原文时需要联网。
3. [完整流程与实验协议](流程与实验协议.md)。含流程图、角色的可见信息、输入输出结构、场景选择、两个错误假设如何区分、验收规则、旧工程接入点和两周先导计划。
4. [选题取舍与补充文献](选题取舍与补充文献.md)。记录 12 个候选思路的取舍及最值得对比的简单方案。

## 检索范围与证据等级

| 资料 | 条目和范围 | 阅读建议 |
|---|---|---|
| [2027 年线索](文献-2027.md) | ICSE 17、ICLR 5、AAAI 5 项有会议或作者相关记录，另有 6 项预印本及 14 项未核实录用的投稿线索 | 先看 S1、S2、S3、L1、A1、A2、P1。S11–S17 涉及竞赛、研讨会和博士论坛等 |
| [ICSE 与 FSE 2026](文献-ICSE-FSE-2026.md) | 50 项，研究轨分别 19、15 项，其他轨道 16 项 | 先看 1、8、20、22、27，交互索引中用 C 前缀 |
| [ASE 与 ISSTA 2026](文献-ASE-ISSTA-2026.md) | 59 项，主研究轨分别 18、30 项，其余 11 项是其他轨道或共址活动 | 先看 1、2、4、30、45、49，交互索引中用 T 前缀 |
| [补充阅读](选题取舍与补充文献.md) | 19 项相关工作，涵盖独立验证、判据生成、误引导、交叉执行、故障评估 | 先看 1、4、10、11、14，交互索引中用 X 前缀 |

**175 是索引条目数。** 2026 年四会共 109 项，其中 82 项列于研究轨，包含议程中标注的经验与复现研究。另 27 项涉及其他分轨或共址活动。2027 年的会议页面、作者自报、预印本和投稿索引分列，不能把这些条目合计成主会录用论文数。[SpecGuardBench 作者主页](https://haoyetiancoder.github.io/publications.html)列 ICLR 2027，[预印本摘要页](https://arxiv.org/abs/2610.16870)仍写审稿中，按作者信息处理。

检索使用会议日程、论文单页、作者或实验室发布页、OpenReview 线索、arXiv 摘要与全文，以及 ACL Anthology 等来源。按会别交叉搜索 requirements ambiguity、traceability、distinguishing traces、test generation、oracle generation、assertion weakening、reference bias、failure attribution、selective repair、test adequacy、metamorphic testing、counterexample 等主题。补查与流程最接近的跨会工作。以能迁移的机制、能构成的对照或能动摇创新主张为纳入条件。主要基于摘要及重点论文的方法章节，未将这次定向广搜当作穷尽式系统综述。

## 如何理解本机结果

- [历史数据复算](evidence/离线统计.txt)和[逐题选行](evidence/逐题选行.csv)描述当前问题及抽象选例的可行性。
- [合成验收反例](evidence/修订验收对照.txt)说明按整套失败数确认修复可能认错用例。
- [S4 数值边界演示](evidence/整数与浮点边界.txt)用本机安装版及内存中构造的版本说明两项设计如何衔接。

复核脚本位于 [evidence](evidence/)，数据目录与运行方式见[协议末尾](流程与实验协议.md)。早期探索阶段未修改目标项目、未对新方法做全量模型推理或官方基准测评。目前能支持的是动机与机制可行性，泛化收益尚待独立实验。
