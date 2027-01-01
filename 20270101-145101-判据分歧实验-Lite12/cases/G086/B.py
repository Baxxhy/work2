from _pytest.raises import unescape

target = unescape

def build_cases():
    samples = [
        ('', ''),
        ('plain text', 'plain text'),
        (r'\{\}\(\)\+\-\.\*\?\^\$\[\]\\', '{}()+-.*?^$[]\\'),
        (r'\a\q\_\/', r'\a\q\_\/'),
        (r'\\.', r'\.'),
        (r'\\\\x', r'\\x'),
        (r'\ \t\n', ' \\t\\n'),
        ('\\ ' + '\\' + '\t' + '\\' + '\n', ' \t\n'),
        (r'a\.b', 'a.b'),
        (r'\-\+', '-+'),
    ]
    for s, expected in samples:
        yield {'args': (s, expected), 'kwargs': {}}

def check_case(case):
    s, expected = case['args']
    result = target(s)
    if not isinstance(result, str) or result != expected:
        raise AssertionError(f'unescape({s!r}) returned {result!r}; expected {expected!r}')
