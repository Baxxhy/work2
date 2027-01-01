# G036 正向控制实验

**状态：实验方案、正例预检和运行器补丁均已准备；尚未执行模型调用和官方评分。**

本实验用 G036 验证修复后的证据选择链路能否处理一条明确的需求违规：最终 HTML 完全正确，但实现绕过了需求明确要求调用的内部辅助方法。

## 为什么选 G036

固定需求明确写明：方法使用内部 _html_table helper 生成表格行，并在显示中应用一致样式。

Lite12 官方结果：
- A：漏检目标变异，同时误拒一个对照实现；
- B：通过，成功检出目标变异且没有误拒对照；
- C-new：未检出目标变异。

原始 A 主要检查最终 HTML 的字符串、行内容和样式。它无法证明 _html_table 确实被调用。正向控制将运行时目标替换为一个直接拼接相同 HTML 的实现：输出保持一致，但绕过 _html_table。这样 A 应通过，基于 helper 调用次数的判据应拒绝。

## 正向控制场景

使用一个新的 ThemeConfig 输入，将 axes.facecolor 设置为有效颜色值 #123456。运行时变异直接从对象内容拼接与原格式一致的 HTML，不调用 _html_table。探测器在调用前包装该 helper，记录真实调用次数，并把 helper_calls 作为客观观察字段交给 N1/N2。

## 实验边界

- 不修改 Lite5、Lite12 的历史归档。
- select() 选择算法保持不变。
- 新实验只在 online 探测容器中注入合成变异；官方评分不注入。
- 合成变异结果与官方 benchmark mutant 结果分开报告。
- Lite12 的 B 已经通过，因此本实验不能预设 C 会超过 B。核心检查是有效证据能否被发现、核验、选中并用于修订；若 B/C 同样通过，不能声称证据选择带来额外增益。
- 单题正向控制不能估计总体效果或统计显著性。

## 文件

- PROTOCOL.md：实验假设、变异定义、阶段成功标准和指标。
- fixtures/positive_control.py：在精确 Seaborn 测试环境中验证原始 A 对正确实现和合成变异均通过，而 helper 调用次数不同。
- scripts/check_selector.py：检查 Forbidden + V0=Pass 的证据能否被当前选择器选中。
- scripts/patch_runner.py：复制 Lite5 运行器，并为 G036 增加 online-only 变异和 helper 调用观测。
- verify.py：运行后检查冻结哈希、选择记录及官方评分。

## 运行

~~~bash
python -B scripts/patch_runner.py
python -B scripts/check_selector.py
python -B scripts/test_select.py
export OLD_LITE12_RUN=/path/to/Lite12-local-run
export LITE12_ARCHIVE=/path/to/work2/20270101-145101-判据分歧实验-Lite12
python -B scripts/prepare.py "$OLD_LITE12_RUN" "$LITE12_ARCHIVE"
python -B scripts/schedule.py
python -B verify.py
~~~

服务器路径变量沿用 scripts/fleet.py 的 DG_PYTHON_*、DG_WORKER_*、DG_WORKDIR_* 配置。OLD_LITE12_RUN 指向原 Lite12 本地运行目录，LITE12_ARCHIVE 指向仓库中的 Lite12 归档目录。

**注意：** 盲生成没有提出新场景、独立核验返回 Unknown、或证据没有被选中，都必须按对应阶段记为失败。预注册输入只能用于独立的 oracle-seeded 上界实验，不能冒充盲发现。
