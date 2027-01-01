import warnings
from mlflow.utils.rest_utils import validate_deployment_timeout_config
target = validate_deployment_timeout_config

def build_cases():
    for timeout, retry in [(None, None), (None, 0), (0, None), (0, 0), (1, 0), (1, 1), (1, 2), (0, 1)]:
        yield {'args': (timeout, retry), 'kwargs': {}}

def check_case(case):
    import warnings
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        target(*case['args'], **case['kwargs'])
    if len(case['args']) > 1 and case['args'][1] is None:
        assert not caught, 'retry_timeout_seconds=None must skip retry timeout validation'
