"""Read-only Python source retrieval. No execution or imports of repository code."""
import ast
import math
import os
import re
import tokenize
from collections import Counter, defaultdict, deque
from pathlib import Path

_SKIP = set("""
    test tests testing testsuite testdata doctests docs doc documentation examples
    example demos demo benchmarks benchmark bench asv_bench fixtures snapshots
    private secrets credentials artifacts
    dist venv node_modules site-packages __pycache__ vendor vendored
""".split())
_STOP = set("""
    a an the of in to for as and or with by is if from when are that on this
    be should must does do not it can would could using use will has have at
    into instead i me we you self cls return returns value values given function
    method class expected actual behavior code get set new call calls
""".split())


def _sources(root):
    for directory, dirs, names in os.walk(root):
        def allowed(name):
            return (not name.startswith(".") and name.lower().strip("_") not in _SKIP
                    and not (Path(directory) / name).is_symlink())
        dirs[:] = sorted(d for d in dirs if allowed(d) and not (Path(directory)==root and d in {'data','build','env'} and not (root/d/'__init__.py').is_file()))
        for name in sorted(names):
            stem = name[:-3].lower()
            if (not name.endswith(".py") or not allowed(name) or stem.strip("_") in _SKIP
                    or re.search(r"(^|_)(tests?|conftest|examples?|benchmarks?|fixtures?|secrets?|credentials?)(_|$)", stem)):
                continue
            path = Path(directory) / name
            if path.is_file():
                yield path


def _words(s):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    for w in re.findall(r"[a-z][a-z0-9]+", s.lower()):
        if w not in _STOP:
            yield w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w


def _short(s, limit):
    s = " ".join(s.split())
    return s if len(s) <= limit else s[:limit - 1] + "…"


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _dotted(node.value)
        return prefix + "." + node.attr if prefix else ""
    return ""


def _imports(body, package):
    aliases = {}
    for stmt in body:
        if isinstance(stmt, ast.Import):
            for a in stmt.names:
                aliases[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
        if isinstance(stmt, ast.ImportFrom):
            parts = package.split(".")[:len(package.split(".")) - stmt.level + 1] if stmt.level else []
            if stmt.module:
                parts.append(stmt.module)
            for a in stmt.names:
                if a.name != "*":
                    aliases[a.asname or a.name] = ".".join(parts + [a.name])
    return aliases


def _expand(name, module, aliases):
    first, _, suffix = name.partition(".")
    prefix = aliases.get(first, module + "." + first)
    return prefix + ("." + suffix if suffix else "")


def _scan(root, path, records, edges, bases, exports):
    rel = path.relative_to(root)
    parts = list(rel.with_suffix("").parts)
    if parts[0] == "src" and len(parts) > 1 and not (root / "src" / "__init__.py").is_file():
        parts.pop(0)
    if (root / "__init__.py").is_file():
        parts.insert(0, root.name)
    if parts[-1] == "__init__":
        parts.pop()
    module = ".".join(parts)
    if not module:
        return
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    with tokenize.open(path) as handle:
        source = handle.read()
    tree = ast.parse(source)
    lines = source.splitlines()
    imports = _imports(tree.body, package)
    exports.update({module + "." + key: value for key, value in imports.items()})

    def visit(body, owner=""):
        for node in body:
            is_class = isinstance(node, ast.ClassDef)
            if not is_class and not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            qual = owner + "." + node.name if owner else node.name
            key = module + "." + qual
            if key in records and any(_dotted(d).endswith(("setter", "deleter")) for d in node.decorator_list):
                continue
            doc = ast.get_docstring(node) or ""
            public = not any(p.startswith("_") for p in qual.split("."))
            calls = {}
            if is_class:
                bases[key] = [_expand(b, module, imports) for b in map(_dotted, node.bases) if b]
                init = next((f for f in node.body if isinstance(f, ast.FunctionDef) and f.name == "__init__"), None)
                signature = qual + ("(" + ast.unparse(init.args) + ")" if init else "")
                visit(node.body, qual)
            else:
                signature = qual + "(" + ast.unparse(node.args) + ")"
                scope = imports.copy()
                scope.update(_imports(node.body, package))
                if owner:
                    scope.update(self=module + "." + owner, cls=module + "." + owner)
                for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                    if _dotted(arg.annotation):
                        scope[arg.arg] = _expand(_dotted(arg.annotation), module, imports)
                # Keep only a compact spelling and the first call site for each target.
                todo = list(reversed(node.body))
                while todo:
                    item = todo.pop()
                    if isinstance(item, ast.ClassDef):
                        continue
                    todo.extend(reversed(list(ast.iter_child_nodes(item))))
                    if not isinstance(item, ast.Call):
                        continue
                    raw = _dotted(item.func)
                    if raw:
                        target = _expand(raw, module, scope)
                        calls.setdefault(target, (raw, item.lineno))
                    elif isinstance(item.func, ast.Attribute) and isinstance(item.func.value, ast.Call):
                        constructor = _dotted(item.func.value.func)
                        if constructor == "super" and owner:
                            for base in bases[module + "." + owner]:
                                calls.setdefault(base + "." + item.func.attr, ("super()." + item.func.attr, item.lineno))
                        elif constructor:
                            target = _expand(constructor, module, scope) + "." + item.func.attr
                            calls.setdefault(target, (constructor + "()." + item.func.attr, item.lineno))
            records[key] = dict(id=module + ":" + qual, file=rel.as_posix(), line=node.lineno,
                                signature=_short(signature, 190), doc=_short(doc, 400),
                                visibility="public" if public else "private", callers=[], callees=[])
            records[key]['name_tokens'] = list(_words(qual))
            records[key]['tokens'] = list(_words(signature+' '+doc[:900]+' '+ ' '.join(v[0] for v in calls.values())[:500]))
            edges[key] = [(target, raw, line, _short(lines[line - 1], 105))
                          for target, (raw, line) in calls.items()]
    visit(tree.body)


def retrieve(root, requirement, entry):
    """Extract Python definitions, call graph, and token views for parameter-free ranking."""
    root = Path(root)
    records, edges, bases, exports = {}, {}, {}, {}
    if not root.is_symlink():
        for path in _sources(root):
            try:
                _scan(root, path, records, edges, bases, exports)
            except (SyntaxError, UnicodeError, LookupError, OSError, ValueError, RecursionError):
                continue

    def resolve(key, depth=0):
        if key in records:
            return key
        if depth >= 6:
            return None
        prefix, _, attr = key.rpartition(".")
        for base in bases.get(prefix, ()):
            result = resolve(base + "." + attr, depth + 1)
            if result:
                return result
        part = key
        while part:
            alias = exports.get(part)
            if alias and part != alias:
                return resolve(alias + key[len(part):], depth + 1)
            part = part.rpartition(".")[0]
        return None

    incoming = defaultdict(dict)
    for caller, calls in edges.items():
        profile = records[caller]
        for target, raw, line, snippet in calls:
            resolved = resolve(target)
            if resolved and resolved != caller:
                incoming[resolved][caller] = f"{profile['file']}:{line} {snippet}"
                if resolved in bases and resolved + ".__init__" in records:
                    incoming[resolved + ".__init__"][caller] = incoming[resolved][caller]
            if len(profile["callees"]) < 8:
                profile["callees"].append(records[resolved]["id"] if resolved else raw)
    for target, callers in incoming.items():
        records[target]["callers"] = [records[x]["id"] for x in list(callers)[:8]]

    current = resolve((entry or "").replace(":", "."))
    return records, incoming, bases, current, edges
