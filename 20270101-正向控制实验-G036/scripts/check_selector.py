"""Host-side deterministic check of the G036 evidence-selection precondition."""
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
    "The method uses the internal _html_table helper to generate the table rows "
    "and applies consistent styling across the display."
)
quote = "The method uses the internal _html_table helper to generate the table rows"
raw = (
    "Forbidden|" + quote +
    "|The final HTML is preserved, but the instrumented execution records zero calls "
    "to the explicitly required _html_table helper."
)
row_for_audit = {
    "comparable": True,
    "facts": {"exception": None, "o": {"helper_calls": 0}},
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
print("PASS: G036 helper-call violation is audited and selected")
