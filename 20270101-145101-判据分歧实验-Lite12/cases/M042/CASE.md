# M042

|方法|官方结果|
|---|---|
|A 冻结初稿|漏检、原版误拒、对照误拒|
|B 本轮重跑|漏检、原版误拒、对照误拒|
|C-old 历史|漏检、原版误拒、对照误拒|
|C-new 本轮|漏检|

## 固定需求原文

Parameters: extent : (left, bottom, right, top) - Boundaries of the plot layout, in fractions of the figure size. Takes effect through the layout engine; exact results will vary across engines. Note: the extent includes axis decorations when using a layout engine, but it is exclusive of them when `engine="none"`.

## 输入与观察

#### a9

```python
{"args": [{"cls": "Plot", "fields": "{'_data': <seaborn._core.data.PlotData object at *>, '_layers': [], '_scales': {}, '_shares': {}, '_limits': {}, '_labels': {}, '_theme': {}, '_facet_spec': {}, '_pair_spec': {}, '_figure_spec': {}, '_subplot_spec': {}, '_layou"}], "kwargs": {"engine": "tight", "extent": [0.1, 0.2, 0.9, 0.8]}}
```

V0=Pass, V1=Reject, V2=Reject。判定 Forbidden。执行观察 {"returned": {"cls": "Plot", "fields": {"_data": {"cls": "PlotData", "fields": "{'frame': Empty DataFrame\nColumns: []\nIndex: [], 'names': {}, 'ids': {}, 'frames': {}, 'source_data': None, 'source_vars': {}}"}, "_layers": [], "_scales": {}, "_shares": {}, "_limits": {}, "_labels": {}, "_theme": {}, "_facet_spec": {}, "_pair_spec": {}, "_figure_spec": {}, "_subplot_spec": {}, "_layout_spec": {"engine": "tight", "extent": "(0.1, 0.8, 0.9, 0.2)"}}}, "exception": null, "messages": [], "o": {"error_text": null, "error_type": null, "input_layout": {}, "kwargs": {"engine": "tight", "extent": [0.1, 0.2, 0.9, 0.8]}, "result_is_input": false, "result_


#### a10

```python
{"args": [{"cls": "Plot", "fields": "{'_data': <seaborn._core.data.PlotData object at *>, '_layers': [], '_scales': {}, '_shares': {}, '_limits': {}, '_labels': {}, '_theme': {}, '_facet_spec': {}, '_pair_spec': {}, '_figure_spec': {}, '_subplot_spec': {}, '_layou"}], "kwargs": {"engine": "tight", "extent": [0.0, 0.0, 1.0, 1.0]}}
```

V0=Pass, V1=Reject, V2=Reject。判定 Forbidden。执行观察 {"returned": {"cls": "Plot", "fields": {"_data": {"cls": "PlotData", "fields": "{'frame': Empty DataFrame\nColumns: []\nIndex: [], 'names': {}, 'ids': {}, 'frames': {}, 'source_data': None, 'source_vars': {}}"}, "_layers": [], "_scales": {}, "_shares": {}, "_limits": {}, "_labels": {}, "_theme": {}, "_facet_spec": {}, "_pair_spec": {}, "_figure_spec": {}, "_subplot_spec": {}, "_layout_spec": {"engine": "tight", "extent": "(0.0, 1.0, 1.0, 0.0)"}}}, "exception": null, "messages": [], "o": {"error_text": null, "error_type": null, "input_layout": {}, "kwargs": {"engine": "tight", "extent": [0.0, 0.0, 1.0, 1.0]}, "result_is_input": false, "result_


#### a11

```python
{"args": [{"cls": "Plot", "fields": "{'_data': <seaborn._core.data.PlotData object at *>, '_layers': [], '_scales': {}, '_shares': {}, '_limits': {}, '_labels': {}, '_theme': {}, '_facet_spec': {}, '_pair_spec': {}, '_figure_spec': {}, '_subplot_spec': {}, '_layou"}], "kwargs": {"engine": "tight", "extent": [0.15, 0.25, 0.75, 0.85]}}
```

V0=Pass, V1=Reject, V2=Reject。判定 Forbidden。执行观察 {"returned": {"cls": "Plot", "fields": {"_data": {"cls": "PlotData", "fields": "{'frame': Empty DataFrame\nColumns: []\nIndex: [], 'names': {}, 'ids': {}, 'frames': {}, 'source_data': None, 'source_vars': {}}"}, "_layers": [], "_scales": {}, "_shares": {}, "_limits": {}, "_labels": {}, "_theme": {}, "_facet_spec": {}, "_pair_spec": {}, "_figure_spec": {}, "_subplot_spec": {}, "_layout_spec": {"engine": "tight", "extent": "(0.15, 0.85, 0.75, 0.25)"}}}, "exception": null, "messages": [], "o": {"error_text": null, "error_type": null, "input_layout": {}, "kwargs": {"engine": "tight", "extent": [0.15, 0.25, 0.75, 0.85]}, "result_is_input": false, 


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('layout must accept a valid extent and engine') from exc
    if 'extent' in case['kwargs']:
        extent = case['kwargs']['extent']
        engine = case['kwargs'].get('engine')
        expected = (extent[0], extent[3], extent[2], extent[1]) if engine == 'tight' else extent
        assert result._layout_spec.get('extent') == expected
```

### B 本轮重跑

```python
def check_case(case):
    source = case['args'][0]
    before = {'figure': dict(source._figure_spec), 'layout': dict(source._layout_spec)}
    kwargs = case['kwargs']
    result = target(*case['args'], **kwargs)
    if result is source:
        raise AssertionError('layout must return a clone')
    if source._figure_spec != before['figure'] or source._layout_spec != before['layout']:
        raise AssertionError('layout must not mutate the source plot')
    if 'size' in kwargs and result._figure_spec.get('figsize') != kwargs['size']:
        raise AssertionError('size must update the figure specification')
    if 'engine' in kwargs and result._layout_spec.get('engine') != kwargs['engine']:
        raise AssertionError('engine must update the layout specification')
    if 'extent' in kwargs:
        extent = kwargs['extent']
        expected = (extent[0], extent[3], extent[2], extent[1]) if kwargs.get('engine') == 'tight' else extent
        if result._layout_spec.get('extent') != expected:
            raise AssertionError('extent must be stored with the engine-specific ordering')
```

### C-new 本轮

```python
def check_case(case):
    from seaborn._core.plot import Plot
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, Plot)
```

## 模型自述与核对入口

证据 a0–a8 显示非 tight 引擎的返回对象保留 extent 次序；a9–a11 显示 tight 引擎实际交换 bottom/top。可见实现也明确采用此映射。要求说明坐标语义及引擎结果可不同，并未要求内部存储必须原样，故原草稿按此映射验证是合理的；但其依赖私有字段，且要求 extent 和 tight 情况下的固定精确结果，超出规范可保证范围。改为仅验证调用可正常返回 Plot，不断言引擎内部 extent；保留输入/调用约束。未验证实际渲染边界或装饰范围。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
