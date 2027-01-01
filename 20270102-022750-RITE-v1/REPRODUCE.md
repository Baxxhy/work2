# 执行与审计

本归档的首轮代码是 fab75c0，修复版位于本分支当前实现。两批使用相同顺序的固定样本 066、076、031、068、053 及其 G/M 两个状态。每状态 B、C 各跑一条独立 OpenHands 轨迹。A 从基线 cases.csv 的 T2 读取。完整 Lite100 是另外一批，包含全部 100 对开发需求。

进入 specduel_lite/oh_contrast_lite200。设置 RITE_LAB 指向有原 Lite 部署缓存的 specduel_lite 目录，需有相邻的 specduel_v34/lite100_run、原 benchmark、可登录的三机和 runtime_lock.json。不得用其他模型替代。RITE_DIR 为仓库根下全新的归档名。完整运行应沿用同一次验证通过的 RITE_DIR。不要在已归档的实验目录中重新发起模型任务。

```bash
set -eu
export RITE_DIR="$(date +%Y%m%d-%H%M%S)-RITE-replication"
export PYTHONDONTWRITEBYTECODE=1
python -m unittest test_protocol test_rite test_rite_integration
python -Bu rite_run.py smoke
python -B rite_verify.py "../../$RITE_DIR/smoke"
```

审查 smoke/summary.csv、issues.csv、revisions.csv 和 journals。确认三机运行锁一致、有效的隔离核验和回放确实发生、门控单元测试通过，全部官方状态已返回。正式版本还需使用已归档的 2611689 冒烟记录运行 rite_filter_check.py 验证过滤。以下命令用于在同一代码版本上自行复跑并冻结。

```bash
python -B -c 'import os; from rite_run import lock, ROOT, save; save(ROOT.parents[1]/os.environ["RITE_DIR"]/"freeze.json",lock(),True)'
nohup python -Bu rite_run.py full >"../../$RITE_DIR/full.log" 2>&1 </dev/null &
```

完整阶段以任务队列分配，按镜像可用性取任务。并发上限沿用原部署，4x3090、qmx、local 生成分别为 30、9、12，评分分别为 12、12、6。对 SSH 断线仅重连同一工作目录，不抽取新的模型轨迹。全部测试冻结并检查哈希后，使用 grade.score_chunk 运行原版 score.grade。同一槽位相同代码只评一次，各阶段按哈希关联。

## 文件范围

- smoke 为第一批，repaired/smoke 为修复版，repaired/full 为完整实验。每批的 batch.json 固定任务哈希、脚本、评分器和并发，frozen.json 固定所有 T 和 U 候选。
- journals/组别与槽位/trace.jsonl 在原运行机本地保留对话、调用参数、工具输出、初稿、候选、执行、原始见证、裁决与决策。end.json 保存证据库、源码、最终回放与成本。scores 保留本地官方证明。原始日志可能包含工作路径和仓库片段，不公开上传。公开 audit.json 含轨迹摘要及哈希，未包含模型凭据或隐藏答案。
- results.csv 逐题，summary.csv 汇总，revisions.csv 逐次决策。witnesses.csv 与 issues.csv 含自由文本，仅保留在运行目录。原始复核需使用对应版本代码和本地日志。完整批次成功后自动生成上述结果。
