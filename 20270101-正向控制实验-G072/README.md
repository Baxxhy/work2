# G072 正向控制实验

**状态：方案与正例预检脚本已准备；尚未执行模型调用和官方评分。**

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

当前只完成实验准备，尚未运行模型、服务器或官方评分。
