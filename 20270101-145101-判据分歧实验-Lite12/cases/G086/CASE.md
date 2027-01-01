# G086

|方法|官方结果|
|---|---|
|A 冻结初稿|漏检|
|B 本轮重跑|漏检|
|C-old 历史|漏检|
|C-new 本轮|漏检|

## 固定需求原文

Args:
    s (str): The escaped regular expression string to unescape.

Returns:
    str: The unescaped string with backslash escapes removed from metacharacters.

## 输入与观察

#### x1

```python
def make(): return {'args': (r'\a',), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Reject。判定 Unknown。执行观察 {"returned": "\\a", "exception": null, "messages": [], "o": {"args": ["\\a"], "error": null, "kwargs": {}, "messages": [], "result": "\\a"}}


#### x2

```python
def make(): return {'args': (r'\.',), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 Allowed。执行观察 {"returned": ".", "exception": null, "messages": [], "o": {"args": ["\\."], "error": null, "kwargs": {}, "messages": [], "result": "."}}


#### x3

```python
def make(): return {'args': (r'\q',), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Reject。判定 Unknown。执行观察 {"returned": "\\q", "exception": null, "messages": [], "o": {"args": ["\\q"], "error": null, "kwargs": {}, "messages": [], "result": "\\q"}}


#### x4

```python
def make(): return {'args': ('x\\',), 'kwargs': {}}
```

V0=Pass, V1=Pass, V2=Pass。判定 Unknown。执行观察 {"returned": "x\\", "exception": null, "messages": [], "o": {"args": ["x\\"], "error": null, "kwargs": {}, "messages": [], "result": "x\\"}}


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as e:
        raise AssertionError('unescape must return a string for a string argument') from e
    s = case['args'][0] if case['args'] else case['kwargs'].get('s')
    import re
    expected = re.sub('\\\\([{}()+-.*?^$\\[\\]\\s\\\\])', '\\1', s)
    assert result == expected
```

### B 本轮重跑

```python
def check_case(case):
    s, expected = case['args']
    result = target(s)
    if not isinstance(result, str) or result != expected:
        raise AssertionError(f'unescape({s!r}) returned {result!r}; expected {expected!r}')
```

### C-new 本轮

```python
def check_case(case):
    result = target(*case['args'], **case['kwargs'])
    s = case['args'][0] if case['args'] else case['kwargs']['s']
    if s == 'plain text' or s == '':
        assert result == s
    if s == 'a\\.b':
        assert result == 'a.b'
```

## 模型自述与核对入口

证据 a0、a1 支持无转义字符串保持不变，a7 支持移除转义句点前的反斜杠。草稿按实现正则进行精确比较，超出“文档化元字符转义”的契约且绑定可见实现；因此保留原输入调用一次，仅检查明确行为：普通字符不变，转义句点反斜杠被移除。其他转义形式与连续反斜杠语义仍不确定。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
