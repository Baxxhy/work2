"""Host-side deterministic check of the G072 evidence-selection precondition."""
import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
METHOD = Path(__file__).with_name("method.py")
if not METHOD.exists():
    METHOD = REPO / "20270101-192012-修复反例选择实验-Lite5" / "scripts" / "method.py"
tree = ast.parse(METHOD.read_text())
wanted = {"select", "verify"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
assert {n.name for n in nodes} == wanted
ns = {}
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(METHOD), "exec"), ns)

requirement = (
    "Initialize a BuildTargetConfig instance for a specific build target. "
    "global_config: BuildConfig — The global build configuration instance "
    "that provides default values and shared settings across all build targets."
)
quote = (
    "global_config: BuildConfig — The global build configuration instance "
    "that provides default values and shared settings across all build targets."
)
raw = (
    "Forbidden|" + quote +
    "|The supplied global configuration sets the default directory to "
    "pc-global-default, but the initialized object exposes a different directory."
)
row_for_audit = {
    "comparable": True,
    "facts": {"exception": None, "o": {"directory": "dist"}},
}
label = ns["verify"](requirement, row_for_audit, raw)
assert label == "Forbidden", label

candidate = {
    "id": "x1",
    "new": True,
    "comparable": True,
    "label": label,
    "wrong": True,             # Forbidden implies Reject; frozen V0 is Pass.
    "V0": "Pass",
    "V1": "Reject",
    "V2": "Pass",
    "pairs": ["V0-V1"],
    "cost": 2,
}
selected = ns["select"]([candidate])
assert selected == ["x1"], selected
print("PASS: G072 Forbidden + V0 Pass is audited and selected")
