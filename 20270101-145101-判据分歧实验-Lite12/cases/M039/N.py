from seaborn._core.plot import Plot
target = Plot.share

def _old_factory():
    yield {'args': (Plot(),), 'kwargs': {}}
    yield {'args': (Plot(),), 'kwargs': {'x': False}}
    yield {'args': (Plot(),), 'kwargs': {'x': True, 'y': False}}
    yield {'args': (Plot(),), 'kwargs': {'x': 'row', 'y': 'col'}}
    p = Plot({'x': [1, 2], 'g': ['a', 'b']}, x='x').facet(col='g')
    p._shares['x'] = False
    yield {'args': (p,), 'kwargs': {'x': 'col', 'y': True}}

def check_case(case):
    from seaborn._core.plot import Plot
    receiver = case['args'][0] if case.get('args') else None
    assert isinstance(receiver, Plot)
    prior = dict(receiver._shares)
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, Plot)
    assert result is not receiver
    assert receiver._shares == prior
    expected = dict(prior)
    expected.update(case['kwargs'])
    assert result._shares == expected

def _new_input_0():
    return {'args': (Plot(),), 'kwargs': {'x': 'row'}}

def build_cases():
    yield from _old_factory()
    yield _new_input_0()
