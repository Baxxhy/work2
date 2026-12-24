# SpecGuardBench Lite 三方验证

[研究方案和实验设计](ISSTA方案.md) · [文献对照](literature/papers.md) · [检索口径](literature/search-notes.md) · [逐会清单](literature/coverage.tsv) · [运行记录](launch_record.md)

[正式结果](lite-v1-results.md) · [官方报告](results/) · [逐题配对](lite-v1-pairs.csv)

## 本次配置

- 在原实验服务器 `4x3090` 的 `/root/Baxxhy/work2/benchmarks/SpecGuardBench/triad-lite-luna-20261224-v1` 独立运行。原始数据、官方评分器和旧实验结果保持原样。
- 官方 Lite 全部 100 个配对题。G 只展示正确实现，M 只展示该题的目标错误实现。两组均运行方法一和二。两组各 4 并发，互相独立，Codex CLI 0.167.2，模型 `gpt-6-luna`。展示哪个实现由原评分框架准备。两组的初始提示模板去掉不同提交要求。新生成的需求拆分、工具调用和后续提示可能不同。
- 预检核对数据和原框架散列、100 对初始提示和 13 个镜像。见 [输入散列](verified_inputs.json) 与 [程序清单](checked.sha256)。旧组 55/39 是历史基线，不能提前称新方法提升。
- 生成期间工具通过原 Codex 执行服务进入网络关闭的临时容器，当前模型会话由主机 CLI 发起。原始需求和输入契约以外的官方见证、变异补丁、目标行映射、隐藏对照结果不进入算法提示。模型会话分开但共享同一模型。盲读或盲判若出现工具使用，其答案被丢弃。
- 每题上限配置为 80。实现按完成的非 reasoning 项累计，包括工具及消息，分阶段限制，在 CLI 事件块边界停止，并非服务端逐次 API 计费上限。若框架不设总时限，使用 2700 秒的模型会话截止时间。诊断子进程另设 100 秒超时，最多 40 个工厂输入和 12 组探针。候选尚无可用证据时回退初稿。保留所有尝试，预算耗尽时的提交可能是部分结果。

## 文件

| 文件 | 用途 |
|---|---|
| [prompts.py](prompts.py) | 需求拆分、测试生成、独立判定和纠错的输入边界 |
| [replay.py](replay.py) | 仅在测试容器内执行生成代码，原版核对、受控观测替换、断言记录及非阻断诊断 |
| [method.py](method.py) | 原文校验、匿名打乱、冲突位置与最小支撑、冻结面板准入 |
| [triad_adapter.py](triad_adapter.py) | 分会话编排、错误恢复、保存逐题执行轨迹与选稿依据 |
| [preflight.py](preflight.py) | 逐题核对初始需求、契约、模板和数据版本 |
| [run_triad.py](run_triad.py)、[launch.sh](launch.sh)、[pair.sh](pair.sh) | 复用原机器的离线容器与官方五阶段评估流程，双组独立运行 |
| [baseline_evidence.py](baseline_evidence.py) | 仅在本机对历史结果做研究分析，不部署到生成端 |
| [pilot_evidence.json](pilot_evidence.json) | 非 Lite 试跑的初稿、修订、判据、回放及官方计数。两个试跑分属不同开发版本 |

## 如何复核

在本机项目根目录执行以下命令。单元测试用固定小程序和模拟会话，不调用模型。预检依赖 Jinja2。

```bash
python3 -B triad/preflight.py dataset/SpecGuardBench | cmp - triad/verified_inputs.json
python3 -B triad/baseline_evidence.py | cmp - triad/baseline_evidence.json
cd triad
python3 -B -m unittest discover -s tests
sha256sum -c checked.sha256
```

远端程序需要同一机器的原基准目录、Python 虚拟环境、预置镜像、coverage 离线包、专用 Docker socket、socat 和已认证的 CLI。部署在基准目录的直接子目录中。已有启动记录时勿在原目录再开同一任务。新复现使用独立目录执行 `bash pair.sh`。不用把试跑、旧结果或检索资料发到生成环境。

每组根目录为 `triad-gold-100` 或 `triad-mutant-100`。该组 `audit/<instance>_<spec>/` 中，01 是盲读，02 是初稿与回放，03 是盲判和诊断，04 和 05 是修订和验证，06 和 07 仅在有具体拒绝原因且预算允许时出现。`decision.json` 记录最终选择、预算和散列。题内标记仅作生成诊断。正式结果读取各自的 `output/runs/*/eval_reports/summary.json`，逐题使用 `differential/all_results.jsonl` 和 `proof_results/`。两组日志为 `gold.log` 与 `mutant.log`，退出状态由启动脚本落在 `gold.exit` 与 `mutant.exit`。
