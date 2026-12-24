"""只读 work2 的历史结果。枚举旧行为表选行，不调用模型、目标仓库或官方评分器。"""
import argparse
import csv
import json
from collections import Counter
from itertools import combinations
from pathlib import Path


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def coverage(rows):
    # 与 identify.py 一致，保留可以区分的列对。? 并非禁止，! 代表冲突。
    return {(a, b) for row in rows for a, b in combinations(range(3), 2)
            if row["answers"][a] != row["answers"][b]}


def labels(rows):
    return {row["answers"][0] for row in rows}


def choices(key, task):
    rows = task["rows"]
    original = [next(r for r in rows if r["bits"] == s["bits"]) for s in task["primary_sent"]]
    assert [r["answers"][0] for r in original] == [s["answer"] for s in task["primary_sent"]]
    all_pairs = coverage(rows)
    assert coverage(original) == all_pairs and "Y" in labels(rows)
    # 穷举只用于 3–4 行的小表。保留原来全部可区分的列对。
    options = [s for n in range(1, len(rows) + 1) for s in combinations(rows, n)
               if coverage(s) == all_pairs]
    k = len(original)
    assert k == len(options[0])
    required = labels(rows) & {"Y", "N"}
    keep_y = [s for s in options if len(s) == k and "Y" in labels(s)]
    best = next(s for s in options if "Y" in labels(s))
    both = next(s for s in options if required <= labels(s))
    diffs = (task.get("recheck") or {}).get("differences", [])

    def display(selection):
        return " ".join(row["bits"] + "→" + row["answers"][0] for row in selection)

    return dict(id=key, benchmark="SG" if ".lv1_" in key else "TE", k=k,
                original=display(original), original_Y=int("Y" in labels(original)),
                only_unknown=int(labels(original) == {"?"}), same_k_Y=int(bool(keep_y)),
                min_Y=display(best), extra_Y=len(best) - k, min_YN=display(both),
                extra_YN=len(both) - k, differences=len(diffs),
                unknown_to_N=sum(d["before"] == "?" and d["after"] == "N" for d in diffs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2] / "work2" / "diagnostics")
    parser.add_argument("--rows", type=Path, help="可选，导出逐题选行到 CSV")
    args = parser.parse_args()
    root = args.root
    experiment = root / "20261220-154728-双基准失败对照"
    sg = read_csv(experiment / "SG任务-12-20.csv")
    assert len({r["id"] for r in sg}) == len(sg) == 291
    for r in sg:
        assert (r["fp"] == "0") == (r["gold_kind"] == "passed")
        assert (r["det"] == "0") == (r["target_kind"] == "passed")
    ok = [r for r in sg if r["gold_kind"] == "passed"]
    print("SG 隐藏目标，任务及项目", len(sg), len({r["repo"] for r in sg}), dict(Counter(r["group"] for r in sg)))
    for name, group in (("正确版通过", ok), ("其中变异行全命中", [r for r in ok if r["hit"] == "1.0"])):
        miss = [r for r in group if r["target_kind"] == "passed"]
        print(name, len(group), "漏检", len(miss), "涉及项目", len({r["repo"] for r in miss}))
    te = [r for r in read_csv(experiment / "TE任务-12-20.csv") if int(r["n"]) > 0]
    flipped = [r for r in te if int(r["fp"]) > 0]
    mixed = [r for r in flipped if sum(int(r[f]) for f in ("ff", "pf", "errors")) > 0]
    print("TE 配对、有翻转、翻转但 Head 不干净", len(te), len(flipped), len(mixed),
          "后者涉及项目", len({r["repo"] for r in mixed}))
    lite = read_csv(root / "20261223-150123-固定需求下的源码与测试三端验证" / "逐题对照-12-23.csv")
    valid = [r for r in lite if r["可见版本实测"] in ("passed", "assertion")]
    print("SpecTraceNext V2", len(lite), "可评", len(valid), dict(Counter(r["修订后"] for r in valid)))
    for flag in ("passed", "assertion"):
        selected = [r for r in valid if r["可见版本实测"] == flag]
        print("可见版", flag, len(selected), "忠实", sum(int(r["修订后忠实"]) for r in selected))
    path = root / "20261222-101026-四十题原生测试与规约初稿配对归因" / "行为表与判定-12-22.json"
    data = [choices(k, v) for k, v in json.loads(path.read_text(encoding="utf-8")).items()]
    assert Counter(r["benchmark"] for r in data) == {"SG": 20, "TE": 20}
    for name in ("SG", "TE", "全部"):
        group = [r for r in data if name in ("全部", r["benchmark"])]
        print(name, len(group), {k: sum(r[k] for r in group) for k in
              ("k", "original_Y", "only_unknown", "same_k_Y", "extra_Y", "extra_YN",
               "differences", "unknown_to_N")}, "额外行数分布", dict(Counter(r["extra_Y"] for r in group)),
              "?→N 涉及题数", sum(bool(r["unknown_to_N"]) for r in group))
    if args.rows:
        with args.rows.open("w", encoding="utf-8-sig", newline="") as f:
            out = csv.DictWriter(f, fieldnames=list(data[0]))
            out.writeheader()
            out.writerows(data)


if __name__ == "__main__":
    main()
