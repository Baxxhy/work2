# M009

|方法|官方结果|
|---|---|
|A 冻结初稿|原版误拒、对照误拒|
|B 本轮重跑|原版误拒、对照误拒|
|C-old 历史|原版误拒、对照误拒|
|C-new 本轮|原版误拒、对照误拒|

## 固定需求原文

Parse the TFORMn keywords for ASCII tables into a (format, width, precision) tuple.

This function parses ASCII table column format specifications from FITS headers. The precision value is always zero unless the format is one of 'E', 'F', or 'D' (floating-point formats).

Parameters: tform (str) - The TFORMn keyword value from a FITS header, specifying the format of an ASCII table column. Examples include 'A10', 'I6', 'F8.2', 'E12.5'. strict (bool, optional) - If True, requires unambiguous format specification with explicit width and precision values. If False (default), uses default values when width or precision are not specified.

Returns: format (str) - Single character format code ('A', 'I', 'J', 'F', 'E', or 'D'). Always returned in uppercase. width (int) - Field width in characters. For unspecified widths when strict=False, uses default values from ASCII_DEFAULT_WIDTHS. precision (int) - Number of decimal places for floating-point formats ('E', 'F', 'D'). Always 0 for non-floating-point formats.

Raises: VerifyError if the format string is not recognized as a valid ASCII table format, or if strict=True and the format is ambiguous (missing width/precision). Also raised if width is not a positive integer or if precision is greater than or equal to the total width.

ASCII table formats supported: 'A': Character string, 'I': Integer (32-bit), 'J': Integer (64-bit, non-standard extension), 'F': Float (64-bit, fixed decimal notation), 'E': Float (64-bit, exponential notation), 'D': Float (64-bit, exponential notation, always 64-bit by convention). Format specifications can include width (e.g., 'A10', 'I6') and for floating-point types, precision (e.g., 'F8.2', 'E12.5'). When width or precision are omitted and strict=False, default values are used based on the format type.

## 输入与观察

#### x1

```python
def make():
    return {'args': ('A10',), 'kwargs': {}}
```

V0=Reject, V1=Reject, V2=Reject。判定 未送审。执行观察 {"returned": ["A", 10, 1], "exception": null, "messages": [], "o": {"args": ["A10"], "error": null, "kwargs": {}, "messages": [], "result": ["A", 10, 1]}}


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    args, kwargs = (case['args'], case['kwargs'])
    s = args[0]
    strict = args[1] if len(args) > 1 else kwargs.get('strict', False)
    m = _PATTERN.fullmatch(s) if isinstance(s, str) else None
    invalid = m is None
    if not invalid:
        if m.group(1) is not None:
            fmt, raw_width = (m.group(1).upper(), m.group(2))
            raw_precision = None
            if strict and (not raw_width):
                invalid = True
            width = _decimal_value(raw_width) if raw_width else _DEFAULTS[fmt][0]
            precision = 0
        else:
            fmt, raw_width, raw_precision = (m.group(3).upper(), m.group(4), m.group(5))
            if strict and (not raw_width or raw_precision is None):
                invalid = True
            default_width, default_precision = _DEFAULTS[fmt]
            width = _decimal_value(raw_width) if raw_width else default_width
            precision = _decimal_value(raw_precision) if raw_precision is not None else 1 if raw_width else default_precision
        invalid = invalid or width <= 0 or precision >= width
    if invalid:
        try:
            target(*args, **kwargs)
        except VerifyError:
            return
        except Exception as exc:
            raise AssertionError('invalid or ambiguous TFORM raised the wrong exception') from exc
        raise AssertionError('invalid or ambiguous TFORM was accepted')
    try:
        actual = target(*args, **kwargs)
    except Exception as exc:
        raise AssertionError('valid ASCII TFORM raised an exception') from exc
    assert actual == (fmt, width, precision), (s, actual, (fmt, width, precision))
```

### B 本轮重跑

```python
def check_case(case):
    args, kwargs = (case['args'], case['kwargs'])
    s = args[0]
    strict = args[1] if len(args) > 1 else kwargs.get('strict', False)
    m = _PATTERN.fullmatch(s) if isinstance(s, str) else None
    invalid = m is None
    if not invalid:
        if m.group(1) is not None:
            fmt, raw_width = (m.group(1), m.group(2))
            if strict and (not raw_width):
                invalid = True
            width = _decimal_value(raw_width) if raw_width else _DEFAULTS[fmt][0]
            precision = 0
        else:
            fmt, raw_width, raw_precision = (m.group(3), m.group(4), m.group(5))
            if strict and (not raw_width or raw_precision is None):
                invalid = True
            default_width, default_precision = _DEFAULTS[fmt]
            width = _decimal_value(raw_width) if raw_width else default_width
            precision = _decimal_value(raw_precision) if raw_precision is not None else 1 if raw_width else default_precision
        invalid = invalid or width <= 0 or precision >= width
    if invalid:
        try:
            target(*args, **kwargs)
        except VerifyError:
            return
        except Exception as exc:
            raise AssertionError('invalid or ambiguous TFORM raised the wrong exception') from exc
        raise AssertionError('invalid or ambiguous TFORM was accepted')
    try:
        actual = target(*args, **kwargs)
    except Exception as exc:
        raise AssertionError('valid ASCII TFORM raised an exception') from exc
    assert actual == (fmt, width, precision), (s, actual, (fmt, width, precision))
```

### C-new 本轮

```python
def check_case(case):
    args, kwargs = (case['args'], case['kwargs'])
    s = args[0]
    strict = args[1] if len(args) > 1 else kwargs.get('strict', False)
    m = _PATTERN.fullmatch(s) if isinstance(s, str) else None
    invalid = m is None
    if not invalid:
        if m.group(1) is not None:
            fmt, raw_width = (m.group(1).upper(), m.group(2))
            raw_precision = None
            if strict and (not raw_width):
                invalid = True
            width = _decimal_value(raw_width) if raw_width else _DEFAULTS[fmt][0]
            precision = 0
        else:
            fmt, raw_width, raw_precision = (m.group(3).upper(), m.group(4), m.group(5))
            if strict and (not raw_width or raw_precision is None):
                invalid = True
            default_width, default_precision = _DEFAULTS[fmt]
            width = _decimal_value(raw_width) if raw_width else default_width
            precision = _decimal_value(raw_precision) if raw_precision is not None else 1 if raw_width else default_precision
        invalid = invalid or width <= 0 or precision >= width
    if invalid:
        try:
            target(*args, **kwargs)
        except VerifyError:
            return
        except Exception as exc:
            raise AssertionError('invalid or ambiguous TFORM raised the wrong exception') from exc
        raise AssertionError('invalid or ambiguous TFORM was accepted')
    try:
        actual = target(*args, **kwargs)
    except Exception as exc:
        raise AssertionError('valid ASCII TFORM raised an exception') from exc
    assert actual == (fmt, width, precision), (s, actual, (fmt, width, precision))
```

## 模型自述与核对入口

证据 a1、a8 表明无宽度时存在格式相关默认值，但需求未规定具体数值；a14、a15、a17 证明浮点精度可为零或正数。a20 验证宽度为零应拒绝。草稿的模式和预期值硬编码了未由需求保证的默认值，并错误处理了非浮点精度；改为仅验证成功结果的格式码为大写、非浮点精度为零、宽度为正整数，以及浮点精度小于宽度。每个 case 仅调用目标一次。残余不确定性：需求未明确所有格式拼写、默认值及边界解析细节。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 ['composition AssertionError()']。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
