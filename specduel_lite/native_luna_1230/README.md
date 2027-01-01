# SpecGuardBench Lite 原生 Codex 重跑

本轮只跑原生 SDK，沿用 spec_agent_v8_lite100 的 Lite 分片及 native_sdk_lite100 的单组评分逻辑。与官方 data/lite_set.tsv 核对了 100 个实例和规格标识组合，正确源码 G 和错误源码 M 分别独立生成。无需函数级数据。三台的 node.py check 已确认 gpt-6-luna、medium、Codex 0.167.2 和本地镜像。SDK 使用原生会话，执行工具连接到对应的禁网仓库容器，生成超时计时器为 1200 秒。评分使用冻结代码、官方 proof 执行和 3 个控制实现，未计算覆盖率。

| 机器 | 需求数 | 槽位数 | 并发上限 |
|---|---:|---:|---:|
| 本机 | 34 | 68 | 9 |
| 4x3090 | 33 | 66 | 11 |
| qmx | 33 | 66 | 11 |

[进度](progress.json) 在生成和评分完成后更新。generated 是已返回槽位数，graded 是已评分槽位数，faith 是通过数，detect 是检出数，gold 和 cross 分别记录误拒，broken 和 missing 记录损坏与缺交。完成前不要把计数当成最终分数。[日志](run.log) 中的 GENERATED 和 GRADED 记录生成和评分完成，FAILED 是重试耗尽的任务。

控制器在本目录，分片计划为 out/plan.json。独立工作目录为本机 worker 和两台远端的 ~/Baxxhy/work2/specguard-native-luna-1230。回收记录在 out/槽位/sdk 和 out/槽位/eval。没有复用历史提交。仅在进程已结束且需要补齐时使用 python3 -u launch.py --launch，会按本轮锁文件续跑。
