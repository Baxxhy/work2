from hatch.project.config import BuildConfig, BuildTargetConfig

target = BuildTargetConfig.__init__

def build_cases():
    g = BuildConfig({})
    obj = object.__new__(BuildTargetConfig)
    config = {'x': 1}
    yield {'args': (obj, 'wheel', config, g), 'kwargs': {}}
    g = BuildConfig({'directory': 'out', 'dependencies': ['a']})
    obj = object.__new__(BuildTargetConfig)
    config = {}
    yield {'args': (obj, 'custom', config, g), 'kwargs': {}}

def check_case(case):
    args = case['args']
    name, config, global_config = args[1:]
    result = target(*args, **case['kwargs'])
    if result is not None:
        raise AssertionError('constructor must return None')
    obj = args[0]
    if obj._BuildTargetConfig__name != name:
        raise AssertionError('name was not initialized correctly')
    if obj._BuildTargetConfig__config is not config:
        raise AssertionError('config was not initialized correctly')
    if obj._BuildTargetConfig__global_config is not global_config:
        raise AssertionError('global_config was not initialized correctly')