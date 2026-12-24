"""Recompute aggregate labels from archived runs. No test generation or execution."""
import csv
import sys
from pathlib import Path

DEFAULT = (Path(__file__).resolve().parents[2] / "work2" / "diagnostics" /
           "20261214-103831-隐藏实现直接生成失败归因" / "逐题核验.csv")


def flag(row, field):
    assert row[field] in {"True", "False"}, (row['id'], field)
    return row[field] == "True"


def compare(rows, strict):
    def hit(row, k):
        return flag(row, k + "_det") and (not strict or row[k + "_mk"] == "assertion")

    def control(row, k):
        return flag(row, k + "_gold") or flag(row, k + "_cross")

    def select(condition):
        return {r["id"] for r in rows if condition(r)}

    target, other, passed = {}, {}, {}
    for k in ("h", "v"):
        target[k] = select(lambda r: hit(r, k))
        other[k] = select(lambda r: control(r, k))
        passed[k] = target[k] - other[k]
        if not strict:
            assert passed[k] == select(lambda r: flag(r, k + "_sound"))
    target["or"] = target["h"] | target["v"]
    other["or"] = other["h"] | other["v"]
    passed["or"] = target["or"] - other["or"]
    print("\n目标仅计断言触发" if strict else "\n历史 Sound 口径")
    print("条件\t目标触发\t正确版或跨规格触发\t达标")
    for k, name in zip(("h", "v", "or"), ("遮蔽", "开放", "合并")):
        print(name, len(target[k]), len(other[k]), len(passed[k]), sep="\t")
    h, v, combined = passed["h"], passed["v"], passed["or"]
    print(f"仅遮蔽 {len(h-v)}，仅开放 {len(v-h)}，均达标 {len(h&v)}，均未达标 {len(rows)-len(h|v)}")
    print(f"模拟合并相对开放新增 {len(combined-v)}，损失 {len(v-combined)}")
    print(f"已知标签、逐题二选一的事后上限 {len(h|v)}")
    if not strict:
        print("仅开放达标中，遮蔽失败被历史标作入口", len((v-h) & select(lambda r: r["group"] == "入口")))
        print("仅遮蔽达标中，两组入口字符串相同", len((h-v) & select(lambda r: r["hidden_target"] == r["visible_target"])))


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    with source.open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.DictReader(stream))
    assert len({r["id"] for r in data}) == len(data)
    print(f"同题记录 {len(data)}，涉及项目 {len({r['repo'] for r in data})} 个")
    print("遮蔽时仍能访问仓库与运行程序。合并只对已有触发标记取或，未拼接或重跑测试。")
    for mode in (False, True):
        compare(data, mode)
