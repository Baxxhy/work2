"""用合成执行记录检查 SpecTraceNext 的修订判定。只读旧源码，不运行模型或基准。"""

from __future__ import annotations

import argparse
import ast
from pathlib import Path


def load_gate(root: Path):
    # 只加载两个纯函数，避免导入原仓库的容器、推理及运行环境依赖。
    namespace = {}
    for name, fn in (("sandbox", "summarize_run_outcomes"),
                     ("design2_verify", "evaluate_revision_gain")):
        path = root / f"{name}.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        node, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == fn]
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), namespace)
    return namespace["evaluate_revision_gain"]


def record(statuses: str) -> dict:
    return {"ok": True, "cert_cases": [
        {"idx": i, "status": "pass" if c == "P" else "assertion_fail"}
        for i, c in enumerate(statuses)
    ]}


def accept_per_case(before, after, required, target):
    # P/F 只表示本条款的断言结果。这里的语义标签由合成场景预先给定。
    if not (before.keys() == after.keys() == required.keys()) or target not in required:
        return False
    fixed = before[target] != required[target] and after[target] == required[target]
    preserved = all(after[i] == required[i] for i in required if before[i] == required[i])
    return fixed and preserved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path,
                        default=Path(__file__).resolve().parents[2] / "work2" / "SpecTraceNext")
    gate = load_gate(parser.parse_args().source)
    # 固定三个输入及顺序。合规实现三个都通过，候选 C 在第 0 和第 2 例违规。
    # 初稿只检出第 2 例。第 1 例行为合规，拒绝该例是假阳性。
    cx = [{"diagnosis": "WEAK_ORACLE", "item_id": "C_cert_0",
           "item": {"candidate_name": "C", "idx": 0, "cand_status": "pass"},
           "cand_behavior": "VIOLATING"}]
    print("合成单元对照，非基准成绩。P 为通过，F 为断言失败。合规实现始终 PPP。")
    print("情形\t候选实现\t旧版采纳\t旧版标为已修\t逐例达标")
    for name, after in (("修对第0例", "FPF"), ("只改第1例", "PFF"),
                        ("新增两处失败却漏掉第2例", "FFP")):
        accepted, info = gate(cx, {"C": {"polarity": "violating"}},
                              record("PPP"), record("PPP"), {"C": record("PPF")},
                              {"C": record(after)}, "appears_compliant")
        fixed = [d["id"] for d in info.get("details", []) if d["outcome"] == "fixed"]
        per_case = accept_per_case(dict(enumerate("PPF")), dict(enumerate(after)),
                                   dict(enumerate("FPF")), 0)
        print(name, f"PPF→{after}", accepted, ",".join(fixed) or "-", per_case, sep="\t")
        assert accepted and fixed == ["C_cert_0"]
        assert per_case == (after == "FPF")


if __name__ == "__main__":
    main()
