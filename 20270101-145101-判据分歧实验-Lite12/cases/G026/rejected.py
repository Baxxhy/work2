from mlflow.metrics.genai.genai_metric import _format_args_string
target = _format_args_string

def build_cases():
    yield {'args': ([], {}, 0), 'kwargs': {}}
    yield {'args': (None, {}, 0), 'kwargs': {}}
    yield {'args': ('', {}, 0), 'kwargs': {}}
    yield {'args': (['ctx'], {'ctx': ['hello']}, 0), 'kwargs': {}}
    yield {'args': (['ctx'], {'ctx': 'xy'}, 1), 'kwargs': {}}
    yield {'args': (['absent'], {}, 0), 'kwargs': {}}

def check_case(case):
    result = target(*case['args'], **case['kwargs'])
    columns = case['args'][0] if case['args'] else case['kwargs'].get('grading_context_columns')
    if columns is None or len(columns) == 0:
        if result != '':
            raise AssertionError('empty or None grading_context_columns must return an empty string')
