# BoundaryTest

在固定需求和一份可能有错的实现上生成原生仓库测试。提交包含直接绑定的 target、输入工厂 build_cases 和判据 check_case。新方法不依赖 Codex CLI、SDK 或额外的 Agent 服务。

[方法与依据](METHOD.md) · [实验协议](EXPERIMENTS.md) · [实验结果](RESULTS.md) · [失败分析](FAILURE_ANALYSIS.md) · [样本清单](split.tsv)

## 程序入口

| 文件 | 用途 |
|---|---|
| [api.py](api.py)、[agent.py](agent.py) | 直接 HTTP 模型接口、工具循环、保存初稿和原生执行 |
| [observe.py](observe.py) | 逐例隔离、断言位置、真实执行和受限的固定行为诊断 |
| [search.py](search.py)、[policy.py](policy.py) | 搜索、局部判定、竞争修正与反例复用 |
| [run.py](run.py) | 调用官方任务准备和原版评分器，统一调度与缓存 |
| [reuse.py](reuse.py) | 开发后按生成日志复用未受修正影响的阶段 |
| [report.py](report.py)、[evidence.py](evidence.py)、[audit.py](audit.py) | 计分核对、配对统计、成本和实际回放索引 |

## 本机验证

在本项目根目录运行。需要 Python 3.10 以上、requests、Linux fork。本机的 `dataset/SpecGuardBench` 用于核验清单。单元测试不请求模型。

```bash
python3 -B -m unittest discover -s boundary_test
python3 -B boundary_test/sample.py
python3 -B boundary_test/report.py pilot
python3 -B boundary_test/report.py dev
python3 -B boundary_test/report.py dev --root boundary_test/runs/fix
python3 -B boundary_test/audit.py main pilot
python3 -B boundary_test/audit.py main dev
python3 -B boundary_test/audit.py fix dev
```

`runs/` 为本地私有记录，未纳入版本控制。报告复算需要已有的生成与评测文件。没有原始记录时可以直接阅读 [results](results/) 下的 CSV 与 Markdown。文件名中的 G/M 仅代表展示的实现，官方回放对每份提交均测试多种实现。

## 实验机复跑

本次实验在 `4x3090` 的 `/root/Baxxhy/work2/benchmarks/SpecGuardBench/boundarytest-1224-r1` 运行。需要原服务器的基准目录、预置镜像、离线 coverage 轮包、专用 Docker daemon、配置文件、FeatureBench 缓存和虚拟环境。将本目录的程序和 split.tsv 放到该基准目录的独立子目录，使用新目录或新 tag，避免混用已有结果。示例在基准目录执行。环境配置见 [example.env](example.env)。

```bash
export BT_PROFILE=login
dir=boundary_test
.venv/bin/python -u "$dir/run.py" generate G pilot ABCD --jobs 4 --tag trial
.venv/bin/python -u "$dir/run.py" generate M pilot ABCD --jobs 4 --tag trial
.venv/bin/python -u "$dir/run.py" score G pilot ABCD --jobs 4 --tag trial
.venv/bin/python -u "$dir/run.py" score M pilot ABCD --jobs 4 --tag trial
.venv/bin/python "$dir/evidence.py" "$dir/runs/trial" pilot
.venv/bin/python "$dir/report.py" pilot --root "$dir/runs/trial"
```

同一配置重复执行会读取已结束阶段。将 pilot 改为 dev 可运行 20 题，rest 是 74 题，lite 是全部 100 题。先完成该批两个条件的 generate，再运行 score。只运行 A 可验证原生链路。AD 跳过 C，只适用于预算受限时的生成和评分，完整四配置的统计脚本使用 ABCD。建议先用 smoke 单题检查。进度可用 `find "$dir/runs/trial" -name done.json | wc -l` 查看阶段完成数，结合日志的 finished 和 scored 确认题数及正式评分。长作业通过 tmux 后台运行并记录日志与退出状态。

本目录代码为 bt3。现在的评分包装器能把测试输入构造失败和容器准备故障分开处理。若需重建前两版生成代码，保留这项修正，在独立副本内先运行 `patch -p0 < versions/bt3-to-bt2.patch`，再按需运行 `patch -p0 < versions/bt2-to-bt1.patch`。本次按 bt1 跑 pilot，按 bt2 跑 dev，保存在 main。恢复 bt3 后，在原有 bt2 开发记录旁执行 `python3 reuse.py` 构建 fix，然后以 `--tag fix` 继续 dev。仅用于复算这次限定修正。全新运行使用新 tag，不需要 reuse.py。归档的 scorer-retry-archive.patch 仅记录早期包装器的差异，不建议恢复其重试逻辑。

## 使用限制

API 请求只发往所选认证对应的固定服务。login 读取宿主现有认证，不负责更新会话，若响应拒绝访问会记录状态并退出。openai 需要持有有权访问该模型的官方 API 密钥，未用它跑正式实验。两者均验证返回的模型名。不要把认证目录映射进容器。运行日志可能包含仓库代码和测试文本，未经审查不应公开。
