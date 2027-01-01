from seaborn._core.plot import Plot
target = Plot.layout

def build_cases():
    extents = [(0.1, 0.2, 0.9, 0.8), (0.0, 0.0, 1.0, 1.0), (0.15, 0.25, 0.75, 0.85)]
    for engine in (None, 'none', 'constrained', 'tight'):
        for extent in extents:
            yield {'args': (Plot(),), 'kwargs': {'engine': engine, 'extent': extent}}
    yield {'args': (Plot(),), 'kwargs': {'extent': extents[0]}}
    yield {'args': (Plot(),), 'kwargs': {}}
    for engine in ('tight', 'none'):
        yield {'args': (Plot(),), 'kwargs': {'engine': engine}}

def check_case(case):
    from seaborn._core.plot import Plot
    result = target(*case['args'], **case['kwargs'])
    assert isinstance(result, Plot)
