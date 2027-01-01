# 离线核验与隔离复跑

在本目录用 Python 3.11 以上运行 `python -B verify.py`。脚本会重算矩阵、核验与选择，检查给模型的材料、对照输入、终稿和指标。最后几项断言专用于本次归档，不要求新的随机运行得到同样结论。归档文件完整性可用 `sha256sum -c SHA256SUMS` 检查。

正式复跑依赖原 Lite5 的已安装 worker、离线镜像与 SpecGuardBench 环境，原生 Codex CLI 0.167.2、gpt-6-luna、medium。使用 Lite5 的站点连接配置，按 scripts/fleet.py 设置 DG_PYTHON、DG_WORKER、DG_WORKDIR 三类环境变量，分别加 _QMX、_4X3090、_LOCAL 后缀。每次指定全新远端工作目录，事先连通服务。此次使用站点私有路径与代理适配器，未发布私有配置。各机传输模块哈希与独立连通性检查见 logs/*.health。

从归档目录复制到同级新目录，保留历史结果。

```bash
set -eu
dest="../$(date +%Y%m%d-%H%M%S)-G036-rerun"
mkdir "$dest"
cp -r scripts fixtures "$dest"
cd "$dest"
mkdir logs
python -B scripts/patch_runner.py
python -B scripts/prepare.py "../20270101-正向控制实验-G036" "../20270101-145101-判据分歧实验-Lite12"
python -B scripts/fleet.py
python -B scripts/schedule.py preflight
python -B scripts/schedule.py formal
```

preflight 在 qmx 执行冻结 A 和选择器测试。formal 只调度一个 G036，在 qmx 生成和冻结，再并行启动 qmx 官方评分与 4x3090 配对回放。local 完成健康检查，未重复生成同一任务。日志中 SSH 默认端口转发警告不影响本次运行，实际服务调用和阶段返回均有记录。模型请求和回复见 cases/G036，运行器返回的阶段日志见同目录。评分只保留指标、各控制的状态与汇总日志，不上传隐藏实现或见证。
