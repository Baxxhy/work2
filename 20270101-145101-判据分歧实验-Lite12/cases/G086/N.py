from _pytest.raises import unescape
target = unescape

def build_cases():
    samples = ['', 'plain text', '\\{\\}\\(\\)\\+\\-\\.\\*\\?\\^\\$\\[\\]\\\\', '\\a\\q\\_\\/', '\\\\.', '\\\\\\\\x', '\\ \\t\\n', 'a\\.b', '\\-\\+']
    for s in samples:
        yield {'args': (s,), 'kwargs': {}}

def check_case(case):
    result = target(*case['args'], **case['kwargs'])
    s = case['args'][0] if case['args'] else case['kwargs']['s']
    if s == 'plain text' or s == '':
        assert result == s
    if s == 'a\\.b':
        assert result == 'a.b'
