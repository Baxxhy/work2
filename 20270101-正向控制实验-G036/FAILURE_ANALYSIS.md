# G036 逐阶段归因

需求原文见 [requirement.txt](cases/G036/requirement.txt)。

> The method uses the internal _html_table helper to generate the table rows and applies consistent styling across the display.

## 真实执行轨迹

1. [预检](cases/G036/preflight.json)在默认配置和指定颜色上分别跑了冻结 A。原实现调用 1 次，合成变异 0 次。每对 HTML 的 UTF-8 字节完全相同，A 全通过。重复变异一致。预检 observe 故意返回 999，探测器以实测值覆盖。确定性核验使用预注册规则，未调用 N2，选择器选中 xcontrol。
2. [N1](cases/G036/N1.json) 提出的 V1 检查调用恰好一次和若干样式。需求只支持零次违规，不能推出多次必然违规。V2 用序列化后的值重建行。[配对执行](cases/G036/paired.json)中 V2 连原实现也拒绝。axes.prop_cycle 在 JSON 转换后变成字符串，再用 repr 会多出引号，故 V0 与 V2 的分歧含观测失真。helper 的零次事实独立于该分歧。
3. [矩阵](cases/G036/matrix.json)与[复跑](cases/G036/repeat.json)表明 x1 构造默认对象，与 a0 指纹相同。x2 给 ThemeConfig 传空字典，x3 给构造器传含 axes.formatter.limits 的字典，均因不接受额外位置参数两次抛出 TypeError，没有执行目标。Lite5 对首个缺少 key 的错误行也可能标 new=true，因此必须结合 comparable 统计。三个提案均未成为有效新输入。
4. a0 的 V0 通过，V1、V2 拒绝。它是唯一进入 [N2](cases/G036/N2.request.json) 的行为 e0。[回复](cases/G036/N2.json)引用原文前半句，明确据 helper_calls=0 判 Forbidden。核验命中了旧输入上的真实漏检。选择器要求新输入，故 a0 不能入选。即使有新场景，若都构造失败也无法满足可比性。这里没有证据表明 select 排序错误。
5. [B3](cases/G036/B3.json) 文字承认输出无法证明 helper 调用，但代码仅保留字符串类型、两处 div 样式，移除表格与逐行检查，没有增加调用观测。[C3](cases/G036/C3.json) 复用 B3，证据列表为空。两份测试对原实现通过，对合成变异也通过，漏检未修复。没有发生带证据修订，无法评价其因果收益。

## 下一轮可单独检验的变化

先固定选择器，只为 N1 提供真实构造签名与可用的状态修改接口，统计有效新输入率。另做一个独立消融，把“输入新颖”和“同一输入首次发现明确义务违规”分开，要求后者也有重复执行、原文核验与实际误判。修订后独立比较同输入两种实现，检查是否落实 helper 义务并保留样式能力。投影时保存原始 repr，避免 JSON 还原造成伪分歧。本轮没有采用这些调整。
