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


import sys
from contextlib import contextmanager
sys.path.insert(0, "/testbed")
from seaborn._core.plot import ThemeConfig

HELPER = ThemeConfig._html_table.__code__

@contextmanager
def measured():
    previous = sys.getprofile()
    hits = []
    def track(frame, event, arg):
        if event == "call" and frame.f_code is HELPER:
            hits.append(1)
    try:
        sys.setprofile(track)
        yield hits
    finally:
        sys.setprofile(previous)

@contextmanager
def implementation(inline):
    original = ThemeConfig._repr_html_
    try:
        if inline:
            ThemeConfig._repr_html_ = inline_without_helper
        yield
    finally:
        ThemeConfig._repr_html_ = original
