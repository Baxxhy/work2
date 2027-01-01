"""Deterministic G036 positive-control fixture; run inside the exact Seaborn testbed."""
import sys
sys.path.insert(0, "/testbed")

from seaborn._core.plot import ThemeConfig


def inline_without_helper(self):
    rows = [
        f"<tr><td>{key}:</td><td style='text-align:left'>{value!r}</td></tr>"
        for key, value in self.items()
    ]
    return (
        "<div style='height: 300px'>\n"
        "<div style='border-style: inset; border-width: 2px'>\n"
        "<table>\n"
        + "\n".join(rows)
        + "\n</table>\n</div>\n</div>"
    )


def frozen_a_accepts(obj, result):
    assert isinstance(result, str)
    assert "<div style='height: 300px'>" in result
    assert "<div style='border-style: inset; border-width: 2px'>" in result
    assert result.startswith("<div style='height: 300px'>")
    assert result.rstrip().endswith("</div>")
    assert "<table>" in result and "</table>" in result
    for key, value in obj.items():
        row = f"<tr><td>{key}:</td><td style='text-align:left'>{value!r}</td></tr>"
        assert row in result


def run_with(method):
    obj = ThemeConfig()
    obj["axes.facecolor"] = "#123456"
    calls = []
    original_helper = obj._html_table

    def tracked_helper(*args, **kwargs):
        calls.append(1)
        return original_helper(*args, **kwargs)

    obj._html_table = tracked_helper
    try:
        result = method(obj)
        frozen_a_accepts(obj, result)
    finally:
        obj._html_table = original_helper
    return len(calls)


def main():
    original = ThemeConfig._repr_html_
    original_calls = run_with(original)
    mutant_calls = run_with(inline_without_helper)

    assert original_calls > 0, original_calls
    assert mutant_calls == 0, mutant_calls

    print({
        "status": "PASS",
        "frozen_A_accepts_original": True,
        "frozen_A_accepts_inline_mutant": True,
        "original_helper_calls": original_calls,
        "mutant_helper_calls": mutant_calls,
    })


if __name__ == "__main__":
    main()
