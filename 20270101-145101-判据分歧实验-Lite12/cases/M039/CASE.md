# M039

|方法|官方结果|
|---|---|
|A 冻结初稿|通过|
|B 本轮重跑|通过|
|C-old 历史|通过|
|C-new 本轮|通过|

## 固定需求原文

Returns: Plot - Returns a copy of the Plot object with updated sharing specifications. Use method chaining to continue building the plot.

## 输入与观察

#### x1

```python
def make():
 return {'args':(Plot(),),'kwargs':{'x':False}}
```

V0=Reject, V1=Reject, V2=Pass。判定 未送审。执行观察 {"returned": {"cls": "Plot", "fields": {"_data": {"cls": "PlotData", "fields": "{'frame': Empty DataFrame\nColumns: []\nIndex: [], 'names': {}, 'ids': {}, 'frames': {}, 'source_data': None, 'source_vars': {}}"}, "_layers": [], "_scales": {}, "_shares": {"x": false}, "_limits": {}, "_labels": {}, "_theme": {}, "_facet_spec": {}, "_pair_spec": {}, "_figure_spec": {}, "_subplot_spec": {}, "_layout_spec": {}}}, "exception": null, "messages": [], "o": {"args": ["<seaborn._core.plot.Plot object at *>"], "error": null, "kwargs": {"x": false}, "receiver_is_plot": true, "receiver_shares": {"x": false}, "result_is_plot": true, "result_shares": {"x": fa


#### x2

```python
def make():
 return {'args':(Plot(),),'kwargs':{'x':'row'}}
```

V0=Reject, V1=Reject, V2=Pass。判定 Forbidden。执行观察 {"returned": {"cls": "Plot", "fields": {"_data": {"cls": "PlotData", "fields": "{'frame': Empty DataFrame\nColumns: []\nIndex: [], 'names': {}, 'ids': {}, 'frames': {}, 'source_data': None, 'source_vars': {}}"}, "_layers": [], "_scales": {}, "_shares": {"x": "row"}, "_limits": {}, "_labels": {}, "_theme": {}, "_facet_spec": {}, "_pair_spec": {}, "_figure_spec": {}, "_subplot_spec": {}, "_layout_spec": {}}}, "exception": null, "messages": [], "o": {"args": ["<seaborn._core.plot.Plot object at *>"], "error": null, "kwargs": {"x": "row"}, "receiver_is_plot": true, "receiver_shares": {"x": "row"}, "result_is_plot": true, "result_shares": {"x": "r


#### x3

```python
def make():
 return {'args':(Plot(),),'kwargs':{'x':True,'y':False}}
```

V0=Reject, V1=Reject, V2=Pass。判定 未送审。执行观察 {"returned": {"cls": "Plot", "fields": {"_data": {"cls": "PlotData", "fields": "{'frame': Empty DataFrame\nColumns: []\nIndex: [], 'names': {}, 'ids': {}, 'frames': {}, 'source_data': None, 'source_vars': {}}"}, "_layers": [], "_scales": {}, "_shares": {"x": true, "y": false}, "_limits": {}, "_labels": {}, "_theme": {}, "_facet_spec": {}, "_pair_spec": {}, "_figure_spec": {}, "_subplot_spec": {}, "_layout_spec": {}}}, "exception": null, "messages": [], "o": {"args": ["<seaborn._core.plot.Plot object at *>"], "error": null, "kwargs": {"x": true, "y": false}, "receiver_is_plot": true, "receiver_shares": {"x": true, "y": false}, "result_is_plot"


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    receiver = case['args'][0] if case['args'] else None
    prior = dict(receiver._shares) if isinstance(receiver, Plot) else None
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('share must return a Plot copy for valid sharing specifications') from exc
    assert isinstance(result, Plot)
    assert result is not receiver
    if prior is not None:
        assert receiver._shares == prior
        if hasattr(receiver, '_data') and hasattr(result, '_data'):
            assert result._data is receiver._data
        if hasattr(receiver, '_facet_spec') and hasattr(result, '_facet_spec'):
            assert result._facet_spec == receiver._facet_spec
        expected = dict(prior)
        expected.update(case['kwargs'])
        assert result._shares == expected
```

### B 本轮重跑

```python
def check_case(case):
    receiver = case['args'][0]
    prior = dict(receiver._shares)
    result = target(*case['args'], **case['kwargs'])
    if not isinstance(result, Plot):
        raise AssertionError('share must return a Plot')
    if result is receiver:
        raise AssertionError('share must return a copy')
    if receiver._shares != prior:
        raise AssertionError('share must not mutate the receiver')
    expected = dict(prior)
    expected.update(case['kwargs'])
    if result._shares != expected:
        raise AssertionError('returned copy has incorrect sharing specifications')
```

### C-new 本轮

```python
def check_case(case):
    from seaborn._core.plot import Plot
    receiver = case['args'][0] if case.get('args') else None
    assert isinstance(receiver, Plot)
    prior = dict(receiver._shares)
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, Plot)
    assert result is not receiver
    assert receiver._shares == prior
    expected = dict(prior)
    expected.update(case['kwargs'])
    assert result._shares == expected
```

## 模型自述与核对入口

证据 x2、a0–a4 均显示 result 与 receiver 是同一对象；尽管 _shares 合并结果符合参数，仍违反“返回副本”且会影响接收者。修订为仅对有效 Plot 调用一次，并断言类型、对象身份、接收者状态未变及结果 shares 合并正确。保留旧输入；非坐标变量行为未定义，因此不增加对其语义的检查。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
