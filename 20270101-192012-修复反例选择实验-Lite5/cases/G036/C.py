import sys
sys.path.insert(0, '/testbed')
from seaborn._core.plot import ThemeConfig
target = ThemeConfig._repr_html_

def build_cases():
    yield {'args': (ThemeConfig(),), 'kwargs': {}}

def check_case(case):
    obj = case['args'][0] if case['args'] else case['kwargs'].get('self')
    calls = []
    original = obj._html_table

    def wrapped(*args, **kwargs):
        calls.append((args, kwargs))
        return original(*args, **kwargs)
    obj._html_table = wrapped
    try:
        result = target(*case['args'], **case['kwargs'])
    finally:
        obj._html_table = original
    assert len(calls) == 1
    assert calls[0][0] and calls[0][0][0] is obj
    assert isinstance(result, str)
    assert "<div style='height: 300px'>" in result
    assert "<div style='border-style: inset; border-width: 2px'>" in result
