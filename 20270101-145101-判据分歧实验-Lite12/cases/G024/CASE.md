# G024

|方法|官方结果|
|---|---|
|A 冻结初稿|对照误拒|
|B 本轮重跑|对照误拒|
|C-old 历史|对照误拒|
|C-new 本轮|通过|

## 固定需求原文

retry_timeout_seconds (int | None): Maximum time in seconds to spend on all retry attempts combined. If None, no retry timeout validation is performed.

## 输入与观察

#### x1

```python
def make(): return {'args': (2, 0), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 Unknown。执行观察 {"returned": null, "exception": null, "messages": ["MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT (0s) is set lower than MLFLOW_DEPLOYMENT_PREDICT_TIMEOUT (2s). This means the total retry timeout could expire before a single request completes, causing premature failures. For long-running predictions, ensure MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT >= MLFLOW"], "o": {"args": [2, 0], "error": null, "kwargs": {}, "result_is_none": true, "warnings": ["MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT (0s) is set lower than MLFLOW_DEPLOYMENT_PREDICT_TIMEOUT (2s). This means the total retry timeout could expire before a single request completes, causing premature f


#### x2

```python
def make(): return {'args': (0, -1), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Reject。判定 Unknown。执行观察 {"returned": null, "exception": null, "messages": ["MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT (-1s) is set lower than MLFLOW_DEPLOYMENT_PREDICT_TIMEOUT (0s). This means the total retry timeout could expire before a single request completes, causing premature failures. For long-running predictions, ensure MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT >= MLFLO"], "o": {"args": [0, -1], "error": null, "kwargs": {}, "result_is_none": true, "warnings": ["MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT (-1s) is set lower than MLFLOW_DEPLOYMENT_PREDICT_TIMEOUT (0s). This means the total retry timeout could expire before a single request completes, causing premature


#### x3

```python
def make(): return {'args': (-1, -2), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Reject。判定 Unknown。执行观察 {"returned": null, "exception": null, "messages": ["MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT (-2s) is set lower than MLFLOW_DEPLOYMENT_PREDICT_TIMEOUT (-1s). This means the total retry timeout could expire before a single request completes, causing premature failures. For long-running predictions, ensure MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT >= MLFL"], "o": {"args": [-1, -2], "error": null, "kwargs": {}, "result_is_none": true, "warnings": ["MLFLOW_DEPLOYMENT_PREDICT_TOTAL_TIMEOUT (-2s) is set lower than MLFLOW_DEPLOYMENT_PREDICT_TIMEOUT (-1s). This means the total retry timeout could expire before a single request completes, causing prematu


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    timeout, retry = case['args']
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        try:
            target(*case['args'], **case['kwargs'])
        except Exception as exc:
            raise AssertionError('validation must not raise for the specified timeout values') from exc
    expected = timeout is not None and retry is not None and (retry < timeout)
    assert bool(caught) == expected
```

### B 本轮重跑

```python
def check_case(case):
    timeout, retry = case['args']
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        try:
            target(*case['args'], **case['kwargs'])
        except Exception as exc:
            raise AssertionError('validation must not raise for the specified timeout values') from exc
    expected = timeout is not None and retry is not None and (retry < timeout)
    if expected:
        if len(caught) != 1:
            raise AssertionError('expected exactly one warning')
        warning = caught[0]
        if not issubclass(warning.category, UserWarning):
            raise AssertionError('expected a UserWarning')
        message = str(warning.message)
        if f'({retry}s)' not in message or f'({timeout}s)' not in message:
            raise AssertionError('warning must include both timeout values')
    elif caught:
        raise AssertionError('did not expect a warning')
```

### C-new 本轮

```python
def check_case(case):
    import warnings
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        target(*case['args'], **case['kwargs'])
    if len(case['args']) > 1 and case['args'][1] is None:
        assert not caught, 'retry_timeout_seconds=None must skip retry timeout validation'
```

## 模型自述与核对入口

依据证据 a0、a1：retry_timeout_seconds 为 None 时调用正常返回且没有警告。原检查对非 None 数值推断了未由固定要求保证的警告规则；现仅在 retry_timeout_seconds 为 None 时检查没有警告，其余输入只验证调用可完成。对非 None 值的具体验证行为，固定要求未说明，仍有不确定性。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
