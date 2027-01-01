# G001

|方法|官方结果|
|---|---|
|A 冻结初稿|通过|
|B 本轮重跑|通过|
|C-old 历史|通过|
|C-new 本轮|通过|

## 固定需求原文

The method resets: - Sub-module import tracking

## 输入与观察

#### x1

```python
def make():
    obj = StubGenerator('/tmp/s6-stub-output'); obj._sub_module_imports = set()
    return {'args': (obj,), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=NA。判定 未送审。执行观察 {"returned": null, "exception": null, "messages": [], "o": {"args": ["<metaflow.cmd.develop.stub_generator.StubGenerator object at *>"], "error": "None", "kwargs": {}, "messages": [], "result": "None", "same_empty_set": true, "value": "set()"}}


#### x2

```python
def make():
    obj = StubGenerator('/tmp/s6-stub-output'); obj._sub_module_imports = {('alpha', 'Beta')}
    return {'args': (obj,), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=NA。判定 未送审。执行观察 {"returned": null, "exception": null, "messages": [], "o": {"args": ["<metaflow.cmd.develop.stub_generator.StubGenerator object at *>"], "error": "None", "kwargs": {}, "messages": [], "result": "None", "same_empty_set": true, "value": "set()"}}


#### x3

```python
def make():
    obj = StubGenerator('/tmp/s6-stub-output'); obj._sub_module_imports = {('pkg.mod', 'Thing'), ('other', 'Sub')}
    return {'args': (obj,), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=NA。判定 未送审。执行观察 {"returned": null, "exception": null, "messages": [], "o": {"args": ["<metaflow.cmd.develop.stub_generator.StubGenerator object at *>"], "error": "None", "kwargs": {}, "messages": [], "result": "None", "same_empty_set": true, "value": "set()"}}


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    obj = case['args'][0] if case['args'] else case['kwargs'].get('self')
    try:
        target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('reset must complete normally') from exc
    assert len(obj._sub_module_imports) == 0
```

### B 本轮重跑

```python
def check_case(case):
    obj = case['args'][0] if case['args'] else case['kwargs'].get('self')
    target(*case['args'], **case['kwargs'])
    if obj._sub_module_imports != set():
        raise AssertionError('sub-module import tracking was not reset')
```

### C-new 本轮

```python
def check_case(case):
    obj = case['args'][0] if case['args'] else case['kwargs'].get('self')
    try:
        target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('reset must complete normally') from exc
    assert len(obj._sub_module_imports) == 0
```

## 模型自述与核对入口

依据可见实现证据 a0、a1、a2：对空集及两种非空追踪集调用后，观测到 _sub_module_imports 为空，且调用正常完成。草稿的核心断言符合“重置子模块导入追踪”。但不得读取私有字段；新增检查应通过对象可观察行为验证重置，当前证据不足以定义这种公共行为，因此不增添可能依赖未声明接口的检查。保留不变性：不对其他状态或返回值作要求。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
