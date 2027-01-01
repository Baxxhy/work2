import sys
from unittest.mock import patch

sys.path.insert(0, "/testbed")
from seaborn._core.plot import ThemeConfig

target = ThemeConfig._repr_html_


def build_cases():
    yield {"args": (ThemeConfig(),), "kwargs": {}}


def check_case(case):
    args = case["args"]
    kwargs = case["kwargs"]
    obj = args[0] if args else kwargs.get("self")
    if obj is None:
        raise AssertionError("case must provide the instance")

    original_helper = obj._html_table
    with patch.object(obj, "_html_table", wraps=original_helper) as helper:
        result = target(*args, **kwargs)

    if not helper.called or helper.call_args.args != (obj,):
        raise AssertionError("_html_table must be called with the instance")
    rows = helper.return_value
    if not isinstance(result, str):
        raise AssertionError("HTML representation must be a string")
    if "<div style='height: 300px'>" not in result:
        raise AssertionError("height styling is missing")
    if "<div style='border-style: inset; border-width: 2px'>" not in result:
        raise AssertionError("border styling is missing")
    for row in rows:
        if row not in result:
            raise AssertionError("helper-generated table content is missing")
    if result.count("<div") != result.count("</div>"):
        raise AssertionError("div wrappers must be balanced")
