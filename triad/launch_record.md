# 正式运行启动回执

2026-12-24 02:31:11（北京时间）在 `4x3090` 启动，后台 tmux 会话为 `triad_luna_1224v1`。两组均进入 Stage 2 的需求拆分阶段，各载入 100 题，未匹配 0 题。只确认启动，不持续监控。以下是启动瞬间信息，不代表完成或提分。

远端根目录为 `/root/Baxxhy/work2/benchmarks/SpecGuardBench/triad-lite-luna-20261224-v1`。启动时校验 13 个原镜像 ID 无变化，程序及输入散列清单与本地相同。正式组与非 Lite 试跑分目录存放，旧结果未改动。

| 可见源码 | 组日志 | 运行目录（相对远端根目录） |
|---|---|---|
| Gold | `gold.log` | `triad-gold-100/output/runs/2026-12-24__02-31-11__triad-gold-100` |
| Mutant | `mutant.log` | `triad-mutant-100/output/runs/2026-12-24__02-31-11__triad-mutant-100` |

每组完成后由官方框架写入对应运行目录的 `eval_reports/summary.json`。逐题诊断和完整模型日志在各组 `audit/`。目前没有正式结果回传到本机。

## 原始启动摘录

```text
2026-12-23T18:31:11Z
gold 3196983
mutant 3196984
gold
02:31:12 [INFO] Stage 2: spec subset launches 100 of 291 specs (100 listed, 0 unmatched)
02:31:12 [INFO] [started 1/100] Netflix__metaflow.b390a8d4.test_stub_generator.7bf08c98.lv1/S6 with local_codex/gpt-6-luna
02:31:19 [INFO] Triad Netflix__metaflow.b390a8d4.test_stub_generator.7bf08c98.lv1_S10 01-rules budget 3
02:31:19 [INFO] Triad Netflix__metaflow.b390a8d4.test_stub_generator.7bf08c98.lv1_S24 01-rules budget 3
mutant
02:31:12 [INFO] Stage 2: spec subset launches 100 of 291 specs (100 listed, 0 unmatched)
02:31:12 [INFO] [started 1/100] Netflix__metaflow.b390a8d4.test_stub_generator.7bf08c98.lv1/S6 with local_codex/gpt-6-luna
02:31:20 [INFO] Triad Netflix__metaflow.b390a8d4.test_stub_generator.7bf08c98.lv1_S10 01-rules budget 3
02:31:20 [INFO] Triad Netflix__metaflow.b390a8d4.test_stub_generator.7bf08c98.lv1_S9 01-rules budget 3
```

[配置与文件说明](README.md) · [研究设计](ISSTA方案.md) · [独立试跑数据](pilot_evidence.json)
