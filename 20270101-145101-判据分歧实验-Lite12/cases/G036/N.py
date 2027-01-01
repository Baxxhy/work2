import sys
sys.path.insert(0, '/testbed')
from seaborn._core.plot import ThemeConfig
target = ThemeConfig._repr_html_

def build_cases():
    yield {'args': (ThemeConfig(),), 'kwargs': {}}

def check_case(case):
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, str)
    assert result.startswith("<div style='height: 300px'>")
    assert "<div style='border-style: inset; border-width: 2px'>" in result
    assert result.rstrip().endswith('</div>')
