# M076

|方法|官方结果|
|---|---|
|A 冻结初稿|漏检|
|B 本轮重跑|漏检|
|C-old 历史|漏检|
|C-new 本轮|漏检|

## 固定需求原文

matrices: Dictionary containing matrix configuration data for environment generation

## 输入与观察

#### x1

```python
def make():
    from hatch.project.config import ProjectConfig
    p=ProjectConfig('.', {})
    d={'x': {'config': {}, 'envs': {}}}
    p._matrices=d
    return {'args': (p,), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 Unknown。执行观察 {"returned": {"x": {"config": {}, "envs": {}}}, "exception": null, "messages": [], "o": {"args": ["<hatch.project.config.ProjectConfig object at *>"], "error": null, "kwargs": {}, "matrices": {"x": {"config": {}, "envs": {}}}, "result": {"x": {"config": {}, "envs": {}}}, "same_object": true, "warnings": []}}


#### x2

```python
def make():
    from hatch.project.config import ProjectConfig
    p=ProjectConfig('.', {})
    d={'build': {'config': {}, 'envs': {}}}
    p._matrices=d
    return {'args': (p,), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 未送审。执行观察 {"returned": {"build": {"config": {}, "envs": {}}}, "exception": null, "messages": [], "o": {"args": ["<hatch.project.config.ProjectConfig object at *>"], "error": null, "kwargs": {}, "matrices": {"build": {"config": {}, "envs": {}}}, "result": {"build": {"config": {}, "envs": {}}}, "same_object": true, "warnings": []}}


#### x3

```python
def make():
    from hatch.project.config import ProjectConfig
    p=ProjectConfig('.', {})
    d={'test': {'config': {'python': '3.12'}, 'envs': {'py312': {'python': '3.12'}}}}
    p._matrices=d
    return {'args': (p,), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 未送审。执行观察 {"returned": {"test": {"config": {"python": "3.12"}, "envs": {"py312": "{'python': '3.12'}"}}}, "exception": null, "messages": [], "o": {"args": ["<hatch.project.config.ProjectConfig object at *>"], "error": null, "kwargs": {}, "matrices": {"test": {"config": {"python": "3.12"}, "envs": {"py312": {"python": "3.12"}}}}, "result": {"test": {"config": {"python": "3.12"}, "envs": {"py312": {"python": "3.12"}}}}, "same_object": true, "warnings": []}}


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('matrices must provide matrix configuration data as a dictionary') from exc
    assert isinstance(result, dict), 'matrices must be a dictionary of matrix configuration data'
```

### B 本轮重跑

```python
def check_case(case):
    project, matrix_data = case['args']
    result = target(project)
    if not isinstance(result, dict) or result is not matrix_data:
        raise AssertionError('matrices must return the exact assigned dictionary of matrix configuration data')
```

### C-new 本轮

```python
def check_case(case):
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, dict), 'matrices must be a dictionary of matrix configuration data'
```

## 模型自述与核对入口

证据 a0、a1 表明空及含 build 配置的字典均原样返回；要求只规定字典形状，未要求身份或校验嵌套结构。原检查符合该要求，保留；残余不确定性是未给出其他输入约束。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
