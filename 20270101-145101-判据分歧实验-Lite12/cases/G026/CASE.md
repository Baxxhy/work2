# G026

|方法|官方结果|
|---|---|
|A 冻结初稿|原版误拒、对照误拒|
|B 本轮重跑|原版误拒、对照误拒|
|C-old 历史|原版误拒、对照误拒|
|C-new 本轮|原版误拒、对照误拒|

## 固定需求原文

Returns an empty string if grading_context_columns is None or empty. Empty or None grading_context_columns will result in an empty string return

## 输入与观察

#### x1

```python
def make():
    return {'args': (None, {}, 0), 'kwargs': {}}
```

V0=Reject, V1=Reject, V2=NA。判定 未送审。执行观察 {"returned": null, "exception": ["TypeError", "'NoneType' object is not iterable"], "messages": [], "o": {"args": [null, {}, 0], "columns_is_none": true, "columns_len": null, "error_text": "'NoneType' object is not iterable", "error_type": "TypeError", "kwargs": {}, "result": null, "warnings": []}}


#### x2

```python
def make():
    return {'args': ([], {}, 0), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 未送审。执行观察 {"returned": "", "exception": null, "messages": [], "o": {"args": [[], {}, 0], "columns_is_none": false, "columns_len": 0, "error_text": null, "error_type": null, "kwargs": {}, "result": "", "warnings": []}}


#### x3

```python
def make():
    return {'args': (['absent'], {}, 0), 'kwargs': {}}
```

V0=Pass, V1=NA, V2=NA。判定 未送审。执行观察 {"returned": null, "exception": ["MlflowException", "absent does not exist in the eval function []."], "messages": [], "o": {"args": [["absent"], {}, 0], "columns_is_none": false, "columns_len": 1, "error_text": "absent does not exist in the eval function [].", "error_type": "MlflowException", "kwargs": {}, "result": null, "warnings": []}}


#### x4

```python
def make():
    return {'args': ('', {}, 0), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 未送审。执行观察 {"returned": "", "exception": null, "messages": [], "o": {"args": ["", {}, 0], "columns_is_none": false, "columns_len": 0, "error_text": null, "error_type": null, "kwargs": {}, "result": "", "warnings": []}}


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    columns = case['args'][0] if case['args'] else case['kwargs'].get('grading_context_columns')
    if columns is None or len(columns) == 0:
        try:
            result = target(*case['args'], **case['kwargs'])
        except Exception as exc:
            raise AssertionError('empty or None grading_context_columns must return an empty string') from exc
        assert result == ''
    else:
        try:
            target(*case['args'], **case['kwargs'])
        except Exception:
            pass
```

### B 本轮重跑

```python
def check_case(case):
    columns = case['args'][0] if case['args'] else case['kwargs'].get('grading_context_columns')
    if columns is None or len(columns) == 0:
        try:
            result = target(*case['args'], **case['kwargs'])
        except Exception as exc:
            raise AssertionError('empty or None grading_context_columns must return an empty string') from exc
        assert result == ''
    else:
        try:
            target(*case['args'], **case['kwargs'])
        except Exception:
            pass
```

### C-new 本轮

```python
def check_case(case):
    columns = case['args'][0] if case['args'] else case['kwargs'].get('grading_context_columns')
    if columns is None or len(columns) == 0:
        try:
            result = target(*case['args'], **case['kwargs'])
        except Exception as exc:
            raise AssertionError('empty or None grading_context_columns must return an empty string') from exc
        assert result == ''
    else:
        try:
            target(*case['args'], **case['kwargs'])
        except Exception:
            pass
```

## 模型自述与核对入口

证据 a0 确认空列表返回空字符串；执行记录显示 None 实际抛出 TypeError，与固定要求冲突。修订为仅调用目标一次并断言 None 与空序列均返回空字符串；非空列行为不作判断。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 ['factory or invocation contract']。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
