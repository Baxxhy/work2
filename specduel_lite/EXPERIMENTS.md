# SpecDuel 两组实验的代码入口

## OpenHands 精简版

[oh_contrast_lite200](oh_contrast_lite200/PLAN.md) 在 Lite 100 道需求上分别展示正确与变异源码。初稿 T0 的 Faith 分别为 55/100 和 45/100，按原规则选出的终稿分别为 53/100 和 44/100。详见[结果](oh_contrast_lite200/RESULTS.md)和[逐阶段记录](oh_contrast_lite200/stage_scores.csv)。

- oh_engine.py 运行 OpenHands 会话，bridge.py 连接工具与模型。protocol.py、review.py 和 roles/ 定义主流程、独立检查及各角色提示。
- 在原实验环境进入 oh_contrast_lite200，使用 SpecGuardBench 的虚拟环境运行 test_protocol.py 和 test_openhands.py。按 verify.py 设置 PYTHONPATH，后者用模拟模型测试真实 SDK 工具调度。
- 运行依赖 SpecGuardBench、FeatureBench、OpenHands SDK、Codex 及已有的实验基线和工作节点环境。代码中的本机路径与主机别名沿用实验配置。

## Full 238 题与场景生成代理

1. native_full_exact/extract.py 筛选目标文件与函数映射一致的样本。prepare.py 准备原生输入和仅增加定位信息的 B1 对照。history/ 保存历史测试快照提取与复核脚本。
2. native_history_238/retrieve.py 检索旧测试，prepare.py 构造 B2 至 B5 的输入。研究目录 [agent_study](../research_26_27/agent_study/) 中的 snippets.py、repair.py 负责定位和恢复完整测试块，后者产出 full_blocks.json。policy/ 用于离线分析。
3. [scenario_agent238](scenario_agent238/README.md) 中的 scenario.py 是 A1 控制器。它使用 Codex 文本动作，借鉴 OpenHands 实验中的角色分工。prepare.py 将源码打包，provision.py 基于原有 native_luna_1230 节点生成 worker。results.py 从已冻结结果进行配对比较。

本次只归档代码、提示、必要的元数据及部分汇总。全量数据、历史仓库语料、SDK 安装包、镜像、节点运行包、会话、模型认证与评测输出需在原实验环境准备。请在各实验目录运行相应脚本。部署脚本会连接原实验主机，启动前需检查主机、路径、运行目录与并发参数。
