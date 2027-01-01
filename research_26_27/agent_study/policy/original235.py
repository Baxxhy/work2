def check_case(case):
    project = case["args"][0] if case["args"] else None
    supplied = getattr(project, "_raw_config", None) if project is not None else None
    try:
        result = target(*case["args"], **case["kwargs"])
    except Exception as exc:
        raise AssertionError("raw_config must return a configuration dictionary") from exc
    assert isinstance(result, dict), "raw configuration must be a dictionary"
    if supplied is not None:
        assert result == supplied, "raw configuration must preserve supplied data"
    elif project is not None and project.root is not None and project._project_file_path is not None:
        from hatch.utils.toml import load_toml_file
        expected = load_toml_file(str(project._project_file_path))
        if "project" not in expected:
            expected["project"] = {"name": project.location.name}
        assert result == expected, "raw configuration must preserve pyproject data and add fallback project metadata when absent"
    elif project is not None:
        assert result == {"project": {"name": project.location.parent.name}}, "missing pyproject must yield only the minimal directory-name configuration"
