"""Focused regression tests for counterexample selection.

Run: python -B scripts/test_select.py
This extracts select() from method.py, so no Codex/model credentials are needed.
"""
import ast
from pathlib import Path

source = Path(__file__).with_name("method.py").read_text()
tree = ast.parse(source)
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "select")
ns = {}
exec(compile(ast.Module(body=[node], type_ignores=[]), "method.py", "exec"), ns)
select = ns["select"]


def row(id, *, new=True, comparable=True, label="Forbidden", wrong=True,
        pairs=None, cost=2):
    return {
        "id": id, "new": new, "comparable": comparable, "label": label,
        "wrong": wrong, "pairs": pairs or ["V0-V1"], "cost": cost,
    }


# A useful counterexample must be selected.
assert select([row("x1")]) == ["x1"]

# A disagreement that V0 already handles correctly must NOT be selected.
assert select([row("x2", wrong=False)]) == []

# Unknown / non-comparable evidence must NOT be selected.
assert select([row("x3", label="Unknown")]) == []
assert select([row("x4", comparable=False)]) == []

# Both error directions are eligible: Forbidden accepted by V0, or
# Allowed rejected by V0. The direction is encoded by expected-vs-actual
# in wrong, so selection treats them symmetrically.
assert select([row("x5", label="Allowed", wrong=True)]) == ["x5"]

# Greedy selection must not spend multiple slots on already-covered pairs.
rows = [
    row("x6", pairs=["V0-V1"], cost=1),
    row("x7", pairs=["V0-V1"], cost=1),
    row("x8", pairs=["V0-V2"], cost=1),
]
assert select(rows) == ["x6", "x8"]

print("PASS: counterexample selection regression tests")
