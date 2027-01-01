# G036

|方法|官方结果|
|---|---|
|A 冻结初稿|漏检、对照误拒|
|B 本轮重跑|通过|
|C-old 历史|漏检、对照误拒|
|C-new 本轮|漏检|

## 固定需求原文

The method uses the internal _html_table helper to generate the table rows and applies consistent styling across the display.

## 输入与观察

#### x1

```python
def make():
    return {'args': (ThemeConfig(),), 'kwargs': {}}
```

V0=Pass, V1=Reject, V2=Pass。判定 未送审。执行观察 {"returned": "<div style='height: 300px'>\n<div style='border-style: inset; border-width: 2px'>\n<table>\n<tr><td>axes.autolimit_mode:</td><td style='text-align:left'>'data'</td></tr>\n<tr><td>axes.axisbelow:</td><td style='text-align:left'>True</td></tr>\n<tr><td>axes.edgecolor:</td><td style='text-align:left'>'white'</td></tr>\n<tr><td>", "exception": null, "messages": [], "o": {"args": [{"axes.autolimit_mode": "data", "axes.axisbelow": true, "axes.edgecolor": "white", "axes.facecolor": "#EAEAF2", "axes.formatter.limits": [-5, 6], "axes.formatter.min_exponent": 0, "axes.formatter.offset_threshold": 4, "axes.formatter.use_locale": false, "ax


#### x2

```python
def make():
    obj = ThemeConfig()
    obj.clear()
    return {'args': (obj,), 'kwargs': {}}
```

V0=Pass, V1=Reject, V2=Pass。判定 未送审。执行观察 {"returned": "<div style='height: 300px'>\n<div style='border-style: inset; border-width: 2px'>\n<table>\n<tr><td>axes.autolimit_mode:</td><td style='text-align:left'>'data'</td></tr>\n<tr><td>axes.axisbelow:</td><td style='text-align:left'>True</td></tr>\n<tr><td>axes.edgecolor:</td><td style='text-align:left'>'white'</td></tr>\n<tr><td>", "exception": null, "messages": [], "o": {"args": [{"axes.autolimit_mode": "data", "axes.axisbelow": true, "axes.edgecolor": "white", "axes.facecolor": "#EAEAF2", "axes.formatter.limits": [-5, 6], "axes.formatter.min_exponent": 0, "axes.formatter.offset_threshold": 4, "axes.formatter.use_locale": false, "ax


#### x3

```python
def make():
    obj = ThemeConfig()
    obj['axes.facecolor'] = 'navy'
    return {'args': (obj,), 'kwargs': {}}
```

V0=Pass, V1=Reject, V2=Pass。判定 Unknown。执行观察 {"returned": "<div style='height: 300px'>\n<div style='border-style: inset; border-width: 2px'>\n<table>\n<tr><td>axes.autolimit_mode:</td><td style='text-align:left'>'data'</td></tr>\n<tr><td>axes.axisbelow:</td><td style='text-align:left'>True</td></tr>\n<tr><td>axes.edgecolor:</td><td style='text-align:left'>'white'</td></tr>\n<tr><td>", "exception": null, "messages": [], "o": {"args": [{"axes.autolimit_mode": "data", "axes.axisbelow": true, "axes.edgecolor": "white", "axes.facecolor": "navy", "axes.formatter.limits": [-5, 6], "axes.formatter.min_exponent": 0, "axes.formatter.offset_threshold": 4, "axes.formatter.use_locale": false, "axes.


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    obj = case['args'][0] if case['args'] else case['kwargs'].get('self')
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('HTML representation must be produced') from exc
    assert isinstance(result, str)
    assert "<div style='height: 300px'>" in result
    assert "<div style='border-style: inset; border-width: 2px'>" in result
    assert result.startswith("<div style='height: 300px'>")
    assert result.rstrip().endswith('</div>')
    assert '<table>' in result and '</table>' in result
    assert obj is not None
    for k, v in obj.items():
        row = f"<tr><td>{k}:</td><td style='text-align:left'>{v!r}</td></tr>"
        assert row in result
```

### B 本轮重跑

```python
def check_case(case):
    args = case['args']
    kwargs = case['kwargs']
    obj = args[0] if args else kwargs.get('self')
    if obj is None:
        raise AssertionError('case must provide the instance')
    original_helper = obj._html_table
    with patch.object(obj, '_html_table', wraps=original_helper) as helper:
        result = target(*args, **kwargs)
    if not helper.called or helper.call_args.args != (obj,):
        raise AssertionError('_html_table must be called with the instance')
    rows = helper.return_value
    if not isinstance(result, str):
        raise AssertionError('HTML representation must be a string')
    if "<div style='height: 300px'>" not in result:
        raise AssertionError('height styling is missing')
    if "<div style='border-style: inset; border-width: 2px'>" not in result:
        raise AssertionError('border styling is missing')
    for row in rows:
        if row not in result:
            raise AssertionError('helper-generated table content is missing')
    if result.count('<div') != result.count('</div>'):
        raise AssertionError('div wrappers must be balanced')
```

### C-new 本轮

```python
def check_case(case):
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, str)
    assert result.startswith("<div style='height: 300px'>")
    assert "<div style='border-style: inset; border-width: 2px'>" in result
    assert result.rstrip().endswith('</div>')
```

## 模型自述与核对入口

证据 id：execution[0] 表明原样例调用成功并返回带 300px 外层高度及 inset 边框的 HTML；criteria 中两项要求分别涉及 helper 调用与一致样式。修订为保留单次 target 调用并检查返回值类型和已知包装样式，移除对未证实行格式、完整 table 标签和所有映射项逐一呈现的假设。仅凭输出无法验证是否实际调用 _html_table；在不依赖实现内省的约束下，此项仍不确定。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
