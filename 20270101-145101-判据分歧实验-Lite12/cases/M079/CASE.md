# M079

|方法|官方结果|
|---|---|
|A 冻结初稿|漏检、原版误拒、对照误拒|
|B 本轮重跑|漏检、原版误拒、对照误拒|
|C-old 历史|漏检、原版误拒、对照误拒|
|C-new 本轮|漏检、原版误拒、对照误拒|

## 固定需求原文

The method automatically determines the appropriate data directories based on whether the project location is a file or if the environment is isolated

## 输入与观察

#### x1

```python
def make():
 with TemporaryDirectory() as td:
  r=Path(td); (r/'p').mkdir(); d=r/'d'; e=r/'e'; d.mkdir(); e.mkdir(); c=get_internal_env_config()['hatch-static-analysis'].copy(); c['type']='capture'; p=_project(r/'p','hatch-static-analysis',c,_App(d,e)); return {'args':(p,'hatch-static-analysis'),'kwargs':{}}
```

V0=Pass, V1=Error, V2=Error。判定 Unknown。执行观察 {"returned": {"cls": "_CaptureEnvironment", "fields": {"location": {"cls": "Path", "fields": "{}"}, "metadata": "<object object at *>", "name": "hatch-static-analysis", "config": {"skip-install": true, "installer": "uv", "dependencies": "['ruff==0.13.2']", "scripts": "{'format-check': 'ruff format{env:HATCH_FMT_ARGS:} --check --diff {args:.}', 'format-fix': 'ruff format{env:HATCH_FMT_ARGS:} {args:.}', 'lint-check': 'ruff check{env:HATCH_FMT_ARGS:} {args:.}', 'lint-fix': 'ruff check{env:HATCH_FMT_ARGS:} -", "template": "hatch-static-analysis", "type": "capture"}, "data_directory": {"cls": "Path", "fields": "{}"}, "isolated_data_directory": {"c


#### x2

```python
def make():
 with TemporaryDirectory() as td:
  r=Path(td); f=r/'p.toml'; f.write_text(''); d=r/'d'; e=r/'e'; d.mkdir(); e.mkdir(); c=get_internal_env_config()['hatch-static-analysis'].copy(); c['type']='capture'; p=_project(f,'hatch-static-analysis',c,_App(d,e)); return {'args':(p,'hatch-static-analysis'),'kwargs':{}}
```

V0=Pass, V1=Error, V2=Error。判定 Unknown。执行观察 {"returned": {"cls": "_CaptureEnvironment", "fields": {"location": {"cls": "Path", "fields": "{}"}, "metadata": "<object object at *>", "name": "hatch-static-analysis", "config": {"skip-install": true, "installer": "uv", "dependencies": "['ruff==0.13.2']", "scripts": "{'format-check': 'ruff format{env:HATCH_FMT_ARGS:} --check --diff {args:.}', 'format-fix': 'ruff format{env:HATCH_FMT_ARGS:} {args:.}', 'lint-check': 'ruff check{env:HATCH_FMT_ARGS:} {args:.}', 'lint-fix': 'ruff check{env:HATCH_FMT_ARGS:} -", "template": "hatch-static-analysis", "type": "capture"}, "data_directory": {"cls": "Path", "fields": "{}"}, "isolated_data_directory": {"c


#### x3

```python
def make():
 with TemporaryDirectory() as td:
  r=Path(td); (r/'p').mkdir(); d=r/'d'; e=r/'e'; d.mkdir(); e.mkdir(); c={'type':'capture','dependencies':['x']}; p=_project(r/'p','custom',c,_App(d,e)); return {'args':(p,'custom'),'kwargs':{}}
```

V0=Pass, V1=Error, V2=Error。判定 Unknown。执行观察 {"returned": {"cls": "_CaptureEnvironment", "fields": {"location": {"cls": "Path", "fields": "{}"}, "metadata": "<object object at *>", "name": "custom", "config": {"type": "capture", "dependencies": "['x']"}, "data_directory": {"cls": "Path", "fields": "{}"}, "isolated_data_directory": {"cls": "Path", "fields": "{}"}}}, "exception": null, "messages": [], "o": {"args": ["<hatch.project.core.Project object at *>", "custom"], "data_directory": "*/e/capture", "data_isolated_same": false, "error": null, "isolated_data_directory": "*/d/env/capture", "kwargs": {}, "location_is_file": false, "messages": [], "name": "custom"}}


## 原判据与修订后的执行代码

### A 冻结初稿

```python
def check_case(case):
    project = case['args'][0] if case['args'] else case['kwargs'].get('self')
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('get_environment must determine and return an environment with data directories') from exc
    cfg = project.config.internal_envs.get(result.name, project.config.envs.get(result.name))
    kind = cfg['type']
    if project.location.is_file():
        expected_data = expected_isolated = project.app.data_dir / 'env' / kind
    elif is_isolated_environment(result.name, cfg):
        expected_data = expected_isolated = project.app.data_dir / 'env' / '.internal' / result.name
    else:
        expected_data = project.app.get_env_directory(kind)
        expected_isolated = project.app.data_dir / 'env' / kind
    assert result.data_directory == expected_data
    assert result.isolated_data_directory == expected_isolated
```

### B 本轮重跑

```python
def check_case(case):
    project = case['args'][0] if case['args'] else case['kwargs'].get('self')
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('get_environment must determine and return an environment with data directories') from exc
    cfg = project.config.internal_envs.get(result.name, project.config.envs.get(result.name))
    kind = cfg['type']
    if project.location.is_file():
        expected_data = expected_isolated = project.app.data_dir / 'env' / kind
    elif result.name == 'hatch-static-analysis' and 'builder' not in cfg and ('skip-install' in cfg):
        expected_data = expected_isolated = project.app.data_dir / 'env' / '.internal' / result.name
    elif result.name == 'hatch-static-analysis':
        expected_data = project.app.get_env_directory(kind)
        expected_isolated = project.app.data_dir / 'env' / kind
    else:
        expected_data = project.app.get_env_directory(kind)
        expected_isolated = project.app.data_dir / 'env' / kind
    if result.data_directory != expected_data or result.isolated_data_directory != expected_isolated:
        raise AssertionError('environment data directories do not match the expected location')
```

### C-new 本轮

```python
def check_case(case):
    project = case['args'][0] if case['args'] else case['kwargs'].get('self')
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('get_environment must determine and return an environment with data directories') from exc
    cfg = project.config.internal_envs.get(result.name, project.config.envs.get(result.name))
    kind = cfg['type']
    if project.location.is_file():
        expected_data = expected_isolated = project.app.data_dir / 'env' / kind
    elif is_isolated_environment(result.name, cfg):
        expected_data = expected_isolated = project.app.data_dir / 'env' / '.internal' / result.name
    else:
        expected_data = project.app.get_env_directory(kind)
        expected_isolated = project.app.data_dir / 'env' / kind
    assert result.data_directory == expected_data
    assert result.isolated_data_directory == expected_isolated
```

## 模型自述与核对入口

证据 i0–i4 仅表明既有样例均执行通过，未提供目录路径的独立预期值。原草稿按可见实现复刻具体分支与路径；固定要求只说明应自动选择合适目录，未定义路径布局、目录属性接口或组合条件的优先级，因此这些断言无法由规范支持。没有足够依据编写可靠的新检查；保留空代码，残余不确定性是“合适目录”的可验证含义未定义。

上述为模型理由，最终以落盘代码和回放为准。技术问题记录为 []。

[原始候选、依据和分歧预测](N1.json) · [可执行判据](validated.json) · [实际分歧矩阵](matrix.json) · [重复执行](repeat.json) · [盲审](N2.json) · [回放](replay.json) · [评分](scores.json) · [初稿](A.py) · [普通修订](B.py) · [历史修订](Cold.py) · [新修订](N.py)
