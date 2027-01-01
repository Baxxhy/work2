from hatch.project.config import BuildConfig, BuildTargetConfig
target = BuildTargetConfig.__init__

def build_cases():
    g = BuildConfig({})
    yield {'args': (object.__new__(BuildTargetConfig), 'wheel', {'x': 1}, g), 'kwargs': {}}
    g = BuildConfig({'directory': 'out', 'dependencies': ['a']})
    yield {'args': (object.__new__(BuildTargetConfig), 'custom', {}, g), 'kwargs': {}}

def check_case(case):
    target = BuildTargetConfig.__init__
    args = case['args']
    kwargs = case['kwargs']
    instance = args[0] if args else kwargs.get('self')
    name = args[1] if len(args) > 1 else kwargs.get('name')
    config = args[2] if len(args) > 2 else kwargs.get('config')
    global_config = args[3] if len(args) > 3 else kwargs.get('global_config')
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('constructor must initialize successfully for valid arguments') from exc
    assert result is None
    assert instance._BuildTargetConfig__name == name
    assert instance._BuildTargetConfig__config is config
    assert instance._BuildTargetConfig__global_config is global_config
