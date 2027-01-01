from hatch.project.config import ProjectConfig

target = ProjectConfig.matrices.fget

def build_cases():
    for matrix_data in ({}, {"build": {"config": {}, "envs": {}}}, {"test": {"config": {"python": "3.12"}, "envs": {"py312": {"python": "3.12"}}}}):
        project = ProjectConfig(".", {})
        project._matrices = matrix_data
        yield {"args": (project, matrix_data), "kwargs": {}}

def check_case(case):
    project, matrix_data = case["args"]
    result = target(project)
    if not isinstance(result, dict) or result is not matrix_data:
        raise AssertionError("matrices must return the exact assigned dictionary of matrix configuration data")