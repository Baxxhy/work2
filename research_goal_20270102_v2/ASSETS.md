# 本地数据与边界
- 工作区 specduel_lite/oh_contrast_lite200 的 out、journals、scores 分别给出历史 OpenHands 程序、执行快照与官方评分锁。实验只取同侧 T0 快照，不把得分和其他方法测试交给生成进程。
- rite_checkout 的 rite-v1-20270102 分支提供 scope、transport、checkout、sandbox、fleet、grade 与历史 20270102-022750-RITE-v1/repaired/full。离线层可访问历史和评测资料。模型收到的白名单见 src/context.py，工具权限由原 transport 限制。分析员已知历史结果，不能宣称盲测。
- ../research_goal_20270102 的 AUDIT、LITERATURE、FINAL_REPORT 和 results/{archive,pools,first_trace}.csv 是上轮可追溯记录。TestExplora 属不同协议，未合算。上轮初稿 27/60、终稿 25、择稿 29、扩充后 27，样本与本轮按需求互斥。
- results/inputs 为公开侧快照，replies 为回复与用量，code1/2/3 为主实验、组合干预、默认值干预。freeze 与 score 按同号配对。visible 是同侧回放，私有评分证明只留在 private。模型进程不读取评分目录。服务器清单不外发。
