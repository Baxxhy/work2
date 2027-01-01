from seaborn._core.plot import Plot


target = Plot.layout


def build_cases():
    extents = [
        (0.1, 0.2, 0.9, 0.8),
        (0.0, 0.0, 1.0, 1.0),
        (0.15, 0.25, 0.75, 0.85),
    ]
    for engine in (None, "none", "constrained", "tight"):
        for extent in extents:
            yield {"args": (Plot(),), "kwargs": {"engine": engine, "extent": extent}}
    yield {"args": (Plot(),), "kwargs": {"size": (8, 5), "engine": "constrained", "extent": extents[0]}}
    yield {"args": (Plot(),), "kwargs": {"extent": extents[0]}}
    yield {"args": (Plot(),), "kwargs": {}}
    for engine in ("tight", "none"):
        yield {"args": (Plot(),), "kwargs": {"engine": engine}}


def check_case(case):
    source = case["args"][0]
    before = {
        "figure": dict(source._figure_spec),
        "layout": dict(source._layout_spec),
    }
    kwargs = case["kwargs"]
    result = target(*case["args"], **kwargs)
    if result is source:
        raise AssertionError("layout must return a clone")
    if source._figure_spec != before["figure"] or source._layout_spec != before["layout"]:
        raise AssertionError("layout must not mutate the source plot")
    if "size" in kwargs and result._figure_spec.get("figsize") != kwargs["size"]:
        raise AssertionError("size must update the figure specification")
    if "engine" in kwargs and result._layout_spec.get("engine") != kwargs["engine"]:
        raise AssertionError("engine must update the layout specification")
    if "extent" in kwargs:
        extent = kwargs["extent"]
        expected = (extent[0], extent[3], extent[2], extent[1]) if kwargs.get("engine") == "tight" else extent
        if result._layout_spec.get("extent") != expected:
            raise AssertionError("extent must be stored with the engine-specific ordering")
