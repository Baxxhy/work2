# SpecGuardBench Full 单函数配对实验

以官方 full_set.jsonl 的 1 基行号编号。mapping.json 保存全部 291 条的筛选结果，exact.jsonl 保留其中 238 条的完整官方记录。按文件和函数去重，忽略模块导入标注，排除多函数映射、跨文件修改、内嵌或其他函数修改。使用 gold_patch 还原代码片段，结合 mutant_patch 和语法树判定所属函数，手工复核了 6 条装饰器或函数末尾插入的边界情况。函数一致不要求标注行区间包含具体修改行。

两组各 238 个 G 和 238 个 M，分别展示官方正确和变异实现。native 使用原生输入，location 仅在 Case contract 前加入官方文件路径和函数名。两组沿用各自 G、M 的官方提示词差异。四个任务放在同一台机器的独立会话执行。沿用 gpt-6-luna medium、CLI 0.167.2、80 步和原评分器。未沿用 Lite 的历史输出。

locations.json 记录分配和提示词哈希，out/plan.json 记录并发和版本，progress.json 按组及版本统计，run.log 记录生成和评分。只在控制器退出后才可用 python3 -u launch.py --launch 续跑。
