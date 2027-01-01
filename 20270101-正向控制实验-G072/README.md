# G072 正向控制实验

**状态：候选已否决，不要运行本分支实验。** 复核 Lite12 的 G072 独立核验记录后发现，相关行为标签为 Unknown，global_config 的具体目录默认语义不足以形成可靠的独立真值。后续正向控制改用 G036，其需求明确要求调用 _html_table。

本实验只回答一个窄问题：当系统面对一条真实、可由需求裁决的反例时，修复后的证据选择机制能否选中它，并帮助 C 在普通 Self-Refine 之外改善测试？

## 为什么选 G072

G072 对应 pypa/hatch 的 BuildTargetConfig 初始化。固定需求明确说明，global_config 为 BuildTargetConfig 提供默认值和共享配置。原始 A 测试只检查构造函数无异常且返回 None，没有检查初始化后的对象是否真正使用传入的全局配置。

正向控制输入使用：
- 全局配置的 directory = pc-global-default
- target-specific config = 空字典
- 初始化后读取对象公开的 directory 属性

原实现应从传入的全局配置取得 directory。控制变异故意忽略传入的 global_config，改用一个新的默认 BuildConfig。原始 A 仍会通过，读取 directory 的判据则会失败。

## 实验边界

- 新分支从修复反例选择器的五题实验提交派生。
- 不修改 Lite5、Lite12 的归档，也不修改核心 select() 算法。
- 合成变异只用于在线机制验证；官方评分阶段不注入该变异。
- 合成变异结果与官方 benchmark mutant 结果分开报告，不能把前者冒充官方 Detection 提升。
- 本实验是单题正向控制，不构成总体效果估计。

## 文件

- PROTOCOL.md：假设、正例、对照、阶段性成功标准和运行约束。
- fixtures/positive_control.py：在 G072 对应的 Hatch 测试环境中验证原始 A 无法区分正确实现与合成变异。
- scripts/check_selector.py：验证独立核验标签能通过现有选择器的正向选择条件。
- scripts/patch_runner.py：从 Lite5 复制冻结运行器，并只对 G072 的在线探测安装合成变异。
- verify.py：运行后核验脚本哈希、选择结果和官方评分。

## 运行

~~~bash
python -B scripts/patch_runner.py
python -B scripts/check_selector.py
python -B scripts/test_select.py
python -B scripts/prepare.py <Lite12本地运行目录> <仓库路径>/20270101-145101-判据分歧实验-Lite12
python -B scripts/schedule.py
python -B verify.py
~~~

服务器路径变量沿用 scripts/fleet.py 的 DG_PYTHON_*、DG_WORKER_*、DG_WORKDIR_* 配置。

**注意：** 这是用于验证机制链路的单题正向控制。只有盲生成、独立核验、选择、修订和官方评分全部完成后，才能判断结果。若盲生成没有发现预注册行为，必须记为发现失败；oracle-seeded 上界只能另行报告。
