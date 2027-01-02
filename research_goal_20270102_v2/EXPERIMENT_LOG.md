# 2027-01-02 本地时间 UTC+8
工作区 d129122930a866bd1c0b58f48de4c1ce90ded8bd，复用分支 e14a67dc7e84027518a3d5e84e5f661447fee9b5，新增实验文件按清单定位。原数据集版本由 Lite dispatch 与逐槽评分 stamp 绑定。抽样种子 20270102v2，统计种子 20270102，模型无可控采样种子。机器日志按 UTC。完整配置见 results/prompt.json。
1. 三台预检刷新了本地忽略的 fleet.info.json。打印器误用 tuple.items，已单独保存当前机器清单到 results/fleet.json，并从历史 full/fleet.json 恢复原分支库存。修正 model.py 中缺失 Path 导入后开始生成。三台 CLI 均认证并实际返回，见 ping.log，存在端口转发警告。
2. 同一历史初稿，同一白名单模板、输出权限和一次调用。模型运行遇到五个 SSH 建连失败，仅重试未进入生成的任务，见 model.log、retry.log。两组各缺一份原稿，零调用。无额外 API 支出记录，ChatGPT 订阅的边际金额未知。
3. 13:56 起按 freeze1 使用原 grade.score_chunk。相同槽位且逐字相同代码使用原评分锁。干预组按 freeze2 和 freeze3 分别冻结再评分。三批可交叠，不回传评分给生成模型。
4. 公开侧回放在部分评分可见后独立执行，选择器只读运行状态和编辑清单。第二轮及签名敏感性属于事后探索。详见 EXPERIMENT_PLAN.md。
