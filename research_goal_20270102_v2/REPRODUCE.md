# 复核与重跑
在原服务器工作区内，进入本目录，使用现有历史锁和 SpecGuardBench 的虚拟环境。所有原始官方证明、完整环境、服务器访问权限需留在可信本地。本目录之外的依赖见 ASSETS.md。先核对历史环境与当前配置。下列命令仅复算，不调用模型。

```bash
set -e
export X="$(realpath ../specduel_lite/oh_contrast_lite200)"
export G="$(realpath ../rite_checkout)"
export D="$G/specduel_lite/oh_contrast_lite200"
export RITE_LAB="$(dirname "$X")"
export RITE_DIR=20270102-022750-RITE-v1
export Z="$G/$RITE_DIR"
export P=/root/Baxxhy/work2/benchmarks/SpecGuardBench/.venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$D"
sha256sum -c SHA256SUMS
"$P" src/verify.py --private
"$P" src/audit_counts.py
"$P" src/changes.py
"$P" src/sensitivity.py
```

若无私有证明，可去掉 --private，只能检查归档一致性。官方评测器内部临时字母与实验组无对应关系，按 frozen.json 源码 SHA256 与 metrics.json 联合核验。sensitivity 导入 replay_stats 和 report，依次复算主试验、组合、公开回放及事后诊断。输出文件按确定顺序重写。results/changes.txt 为所有 B/C 相对 A 改变 Faith 的匿名需求、模型解释及代码差异，模型理由不作因果证据。

重跑会消耗订阅额度。仅在独立兄弟目录中复制 src 并新建 results 和 private，使用相同环境变量，备好本机有效的 results/fleet.json。离线与在线进程按原 SDK 的分工隔离。先检查 CLI 锁与预算，再执行以下顺序。原数据与评测程序只读。没有缺交的情况下才会调用模型，SSH 建连中断且已确认没有生成时才可另用 retry.py。

```bash
"$P" src/sample.py
"$P" src/context.py
"$P" src/ping.py
"$P" src/model.py
"$P" src/freeze.py
"$P" src/grade_v2.py 1
"$P" src/decompose.py
"$P" src/grade_v2.py 2
"$P" src/replay.py
"$P" src/decision.py
```

默认值干预依赖这次的具体生成文本。用冻结的 code1/G007.json 在独立目录执行 default_diagnostic.py 和 grade_v2.py 3。不要对随机新稿强制套用。若要严格重评分，复制三套 code 与 freeze、sample 和机器清单到新目录，只执行 grade_v2.py 1、2、3，同槽原评分仍按哈希复用。verify 的 118 次调用断言对应本轮固定样本。
