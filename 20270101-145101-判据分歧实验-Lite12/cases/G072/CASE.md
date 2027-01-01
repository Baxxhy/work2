# G072

|方法|官方结果|
|---|---|
|A 冻结初稿|漏检|
|B 本轮重跑|漏检|
|C-old 历史|漏检|
|C-new 本轮|漏检|

## 固定需求原文

Initialize a BuildTargetConfig instance for a specific build target. Signature: `def __init__(self, name: str, config: dict[str, Any], global_config: BuildConfig) -> None`. name : str — The name of the build target (e.g., 'wheel', 'sdist', or custom target names). config : dict[str, Any] — The target-specific configuration dictionary. global_config : BuildConfig — The global build configuration instance that provides default values and shared settings across all build targets.

## 输入与观察

#### x1

```python
def make():
    g = BuildConfig({})
    return {'args': (object.__new__(BuildTargetConfig), 'wheel', {'x': 1}, g), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 未送审。执行观察 {"returned": null, "exception": null, "messages": [], "o": {"config_arg": {"x": 1}, "config_identity": true, "config_state": {"x": 1}, "error": null, "global_arg": "<hatch.project.config.BuildConfig object at *>", "global_identity": true, "global_state": "<hatch.project.config.BuildConfig object at *>", "messages": [], "name_arg": "wheel", "name_identity": true, "name_state": "wheel", "returned_none": true}}


#### x2

```python
def make():
    g = BuildConfig({'directory': 'out'})
    return {'args': (object.__new__(BuildTargetConfig), 'custom', {}, g), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 Unknown。执行观察 {"returned": null, "exception": null, "messages": [], "o": {"config_arg": {}, "config_identity": true, "config_state": {}, "error": null, "global_arg": "<hatch.project.config.BuildConfig object at *>", "global_identity": true, "global_state": "<hatch.project.config.BuildConfig object at *>", "messages": [], "name_arg": "custom", "name_identity": true, "name_state": "custom", "returned_none": true}}


#### x3

```python
def make():
    g = BuildConfig({})
    return {'args': (object.__new__(BuildTargetConfig), 'sdist', {'a': 1}, g), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 Unknown。执行观察 {"returned": null, "exception": null, "messages": [], "o": {"config_arg": {"a": 1}, "config_identity": true, "config_state": {"a": 1}, "error": null, "global_arg": "<hatch.project.config.BuildConfig object at *>", "global_identity": true, "global_state": "<hatch.project.config.BuildConfig object at *>", "messages": [], "name_arg": "sdist", "name_identity": true, "name_state": "sdist", "returned_none": true}}


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('constructor must initialize successfully for valid arguments') from exc
    assert result is None
```

### B 本轮重跑

```python
def check_case(case):
    args = case['args']
    name, config, global_config = args[1:]
    result = target(*args, **case['kwargs'])
    if result is not None:
        raise AssertionError('constructor must return None')
    obj = args[0]
    if obj._BuildTargetConfig__name != name:
        raise AssertionError('name was not initialized correctly')
    if obj._BuildTargetConfig__config is not config:
        raise AssertionError('config was not initialized correctly')
    if obj._BuildTargetConfig__global_config is not global_config:
        raise AssertionError('global_config was not initialized correctly')
```

### C-new 本轮

```python
def check_case(case):
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('constructor must initialize successfully for valid arguments') from exc
    assert result is None
```

## 模型自述与核对入口

依据 requirement 中“为特定 build target 初始化”及 global_config 提供共享设置的描述，并对照证据 execution[0]、execution[1]：当前实现对两组合法输入均成功返回 None，且记录显示 name、config、global_config 分别保留所传值。可见实现的三项赋值与这些观察一致。原 draft 只检查无异常和返回值，未验证明文要求可观察到的保存行为；因此补充对 name 与 global_config 对象身份的检查，并对 config 检查传入字典身份。保留调用恰好一次。没有新增用例工厂；两条现有用例不足以证明所有合法输入均覆盖，且 requirement 未规定额外验证或合并语义。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 ['factory or invocation contract']。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
