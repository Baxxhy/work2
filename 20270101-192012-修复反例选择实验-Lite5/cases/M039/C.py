from seaborn._core.plot import Plot
target = Plot.share

def build_cases():
    yield {'args': (Plot(),), 'kwargs': {}}
    yield {'args': (Plot(),), 'kwargs': {'x': False}}
    yield {'args': (Plot(),), 'kwargs': {'x': True, 'y': False}}
    yield {'args': (Plot(),), 'kwargs': {'x': 'row', 'y': 'col'}}
    p = Plot({'x': [1, 2], 'g': ['a', 'b']}, x='x').facet(col='g')
    p._shares['x'] = False
    yield {'args': (p,), 'kwargs': {'x': 'col', 'y': True}}

def check_case(case):
    receiver = case['args'][0]
    prior = dict(receiver._shares)
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, Plot)
    assert result is not receiver
    assert receiver._shares == prior
    expected = dict(prior)
    expected.update(case['kwargs'])
    assert result._shares == expected
